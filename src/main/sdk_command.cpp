#include "crtcli/sdk_store.h"
#include "crtcli/sdk_acquire.h"
#include "crtcli/publisher.h"
#include <cctype>
#include <map>
#include <set>

namespace crtcli {
namespace {

const char* usage =
    "usage: sdk acquire --source <pinned-source.json> [--store <dir>]\n"
    "       sdk install --archive <file> --archive-sha256 <hex> [--content-sha256 <hex>] [--store <dir>] [--lock-wait <seconds>]\n"
    "       sdk install --archive <file> --release-manifest <file> --release-manifest-sha256 <hex> [--store <dir>] [--lock-wait <seconds>]\n"
    "       (install and repair) [--publisher-key <public.pem> --signature <file> [--publisher-key-spki-sha256 <hex>]]\n"
    "       sdk list [--store <dir>]\n"
    "       sdk verify <sdk-directory> [--store <dir>]\n"
    "       sdk recover [--store <dir>]\n"
    "       sdk repair <sdk-directory> --archive <file> --release-manifest <file> --release-manifest-sha256 <hex> [--store <dir>]";

bool lower_hex(const std::string& value, size_t length) {
    if (value.size() != length) return false;
    for (unsigned char c : value) if (!(std::isdigit(c) || (c >= 'a' && c <= 'f'))) return false;
    return true;
}

// "--name value" pairs after the subcommand (and after an optional single positional argument).
std::map<std::string, std::string> options(const std::vector<std::string>& args, size_t first, const std::set<std::string>& known) {
    std::map<std::string, std::string> result;
    for (size_t i = first; i < args.size(); i += 2) {
        if (i + 1 >= args.size() || !known.count(args[i])) throw Error(usage, 2);
        if (!result.emplace(args[i], args[i + 1]).second) throw Error("duplicate sdk option: " + args[i], 2);
    }
    return result;
}

fs::path store_path(const std::map<std::string, std::string>& given) {
    if (!given.count("--store")) return sdk_store_root();
    fs::path path(given.at("--store"));
    // A relative store would silently move with the working directory, and an installed SDK must have one address.
    require(path.is_absolute(), "--store must be an absolute path");
    require_native_utf8(given.at("--store"), "--store");
    return path;
}

}  // namespace

Reply sdk_command(const std::vector<std::string>& args) {
    if (args.size() < 2) throw Error(usage, 2);
    const std::string& action = args[1];

    if (action == "acquire") {
        auto given = options(args, 2, {"--source", "--store"});
        require(given.count("--source"), "sdk acquire requires --source <pinned-source.json>");
        auto result = acquire_sdk(given.at("--source"), store_path(given));
        return {0, "sdk", result, "SDK source verified: " + result.at("identity").at("directory").get<std::string>()};
    }

    if (action == "install" || action == "repair") {
        const bool repairing = action == "repair";
        if (repairing && args.size() < 3) throw Error(usage, 2);
        auto given = options(args, repairing ? 3 : 2, {"--archive", "--archive-sha256", "--content-sha256", "--release-manifest", "--release-manifest-sha256", "--store", "--lock-wait", "--publisher-key", "--signature", "--publisher-key-spki-sha256"});
        if (given.count("--publisher-key") != given.count("--signature")) throw Error("--publisher-key and --signature must be supplied together", 2);
        if (given.count("--publisher-key-spki-sha256") && !given.count("--publisher-key")) throw Error("--publisher-key-spki-sha256 needs --publisher-key and --signature", 2);
        if (given.count("--publisher-key-spki-sha256") && !lower_hex(given.at("--publisher-key-spki-sha256"), 64)) throw Error("--publisher-key-spki-sha256 must be 64 lowercase hex digits", 2);
        if (!given.count("--archive")) throw Error(usage, 2);
        const bool by_manifest = given.count("--release-manifest") || given.count("--release-manifest-sha256");
        InstallRequest request;
        request.archive = given.at("--archive");
        if (repairing) {
            require(by_manifest, "sdk repair requires --release-manifest and --release-manifest-sha256; current stored bytes are not a trust source");
            request.repair_directory = args[2];
        }
        if (by_manifest) {
            // The release manifest is the trusted input (its digest is pinned by the caller): it names the archive digest,
            // size and install metadata, so none of those may also be given separately.
            if (!given.count("--release-manifest") || !given.count("--release-manifest-sha256") || given.count("--archive-sha256") || given.count("--content-sha256")) throw Error(usage, 2);
            if (!lower_hex(given.at("--release-manifest-sha256"), 64)) throw Error("--release-manifest-sha256 must be 64 lowercase hex digits", 2);
            const fs::path manifest_path = given.at("--release-manifest");
            require(fs::is_regular_file(manifest_path), "release manifest not found: " + manifest_path.string());
            require(file_sha256(manifest_path) == given.at("--release-manifest-sha256"), "release manifest SHA-256 mismatch");
            auto manifest = read_json(manifest_path);
            const auto name = request.archive.filename().string();
            const Json* found = nullptr;
            const Json assets = manifest.value("assets", Json::array());
            for (const auto& asset : assets)
                if (asset.is_object() && asset.value("name", "") == name) { require(!found, "release manifest lists " + name + " twice"); found = &asset; }
            require(found != nullptr, "release manifest has no asset named " + name);
            require(found->contains("install"), "release manifest asset " + name + " has no install metadata (not an installable SDK archive)");
            require(found->contains("sha256") && found->at("sha256").is_string() && lower_hex(found->at("sha256").get<std::string>(), 64), "release manifest asset has no valid sha256");
            require(fs::is_regular_file(request.archive), "archive not found: " + request.archive.string());
            require(found->contains("size") && found->at("size").is_number_unsigned() && fs::file_size(request.archive) == found->at("size").get<uint64_t>(),
                    "archive size differs from the release manifest");
            request.archive_sha256 = found->at("sha256").get<std::string>();
            request.metadata = InstallMetadata::from_json(found->at("install"));
            if (request.metadata->profile == "full") {
                const auto& meta = *request.metadata;
                const auto suffix = "." + meta.archive_format;
                const auto stem = "crt-" + meta.version + "-" + meta.target.at("os").get<std::string>() +
                                  "-" + meta.target.at("arch").get<std::string>() + "-06-web";
                require(manifest.value("profile", "") == "full" && manifest.value("version", "") == meta.version &&
                        manifest.value("target", Json()) == meta.target && manifest.value("host", Json()) == meta.target &&
                        manifest.value("working_tree_dirty", true) == false &&
                        name == stem + suffix && found->value("kind", "") == "sdk" &&
                        found->value("stage", "") == meta.stage &&
                        found->value("os", "") == meta.target.at("os") && found->value("arch", "") == meta.target.at("arch"),
                        "release manifest does not describe the pinned native Full SDK");
                request.full_source_commit = manifest.value("source_commit", "");
                require(lower_hex(request.full_source_commit, 40) && manifest.value("commit", "") == request.full_source_commit,
                        "Full SDK release manifest producer commit mismatch");
                require(found->value("contract", "") == stem + "-toolchain.json", "Full SDK release manifest lacks its portable toolchain asset");
            }
            if (found->contains("contract")) {
                // The toolchain contract is another asset of the same release, named by the archive's entry and found
                // beside the archive. Its digest and size are the manifest's, not the file's own claim.
                require(found->at("contract").is_string(), "release manifest asset " + name + " has an invalid contract reference");
                const std::string contract_name = found->at("contract").get<std::string>();
                const Json* listed = nullptr;
                for (const auto& asset : assets)
                    if (asset.is_object() && asset.value("name", "") == contract_name) { require(!listed, "release manifest lists " + contract_name + " twice"); listed = &asset; }
                require(listed != nullptr && listed->contains("sha256") && listed->at("sha256").is_string() && lower_hex(listed->at("sha256").get<std::string>(), 64),
                        "release manifest has no valid asset named " + contract_name);
                if (request.metadata->profile == "full")
                    require(listed->value("kind", "") == "toolchain", "invalid Full SDK toolchain asset kind");
                require(contract_name == fs::path(contract_name).filename().string(), "release manifest contract name must be a plain file name");
                request.contract = request.archive.parent_path() / contract_name;
                require(fs::is_regular_file(request.contract), "toolchain contract not found beside the archive: " + request.contract.string());
                require(listed->contains("size") && listed->at("size").is_number_unsigned() && fs::file_size(request.contract) == listed->at("size").get<uint64_t>(),
                        "toolchain contract size differs from the release manifest");
                request.contract_sha256 = listed->at("sha256").get<std::string>();
            }
            request.expected_content_sha256 = request.metadata->content_sha256;
        } else {
            if (!given.count("--archive-sha256")) throw Error(usage, 2);
            if (!lower_hex(given.at("--archive-sha256"), 64)) throw Error("--archive-sha256 must be 64 lowercase hex digits", 2);
            if (given.count("--content-sha256") && !lower_hex(given.at("--content-sha256"), 64)) throw Error("--content-sha256 must be 64 lowercase hex digits", 2);
            request.archive_sha256 = given.at("--archive-sha256");
            if (given.count("--content-sha256")) request.expected_content_sha256 = given.at("--content-sha256");
        }
        // Optional publisher authentication: a caller-chosen key (never a downloaded one) verifies a detached RSA-PSS signature over the exact
        // archive bytes, whose digest must be the digest this command was pinned to. Nothing is installed unless it verifies.
        Json publisher;
        if (given.count("--publisher-key")) {
            require(fs::is_regular_file(request.archive), "archive not found: " + request.archive.string());
            PublisherSignature signature(given.at("--publisher-key"), given.at("--signature"));
            const auto digest = file_sha256(request.archive);
            require(digest == request.archive_sha256, "archive SHA-256 differs from the pinned digest");
            require(signature.verify(digest), "publisher signature verification failed");
            if (given.count("--publisher-key-spki-sha256"))
                require(signature.key_sha256() == given.at("--publisher-key-spki-sha256"), "publisher key does not match the pinned key fingerprint");
            publisher = {{"trust", "explicit-public-key"}, {"algorithm", "rsa-pss-sha256"}, {"salt_bytes", 32},
                         {"public_key_spki_sha256", signature.key_sha256()}, {"archive_sha256", digest}};
        }
        SdkStore store(store_path(given));
        if (given.count("--lock-wait")) {
            unsigned long long seconds = 0;
            for (unsigned char c : given.at("--lock-wait")) if (!std::isdigit(c)) throw Error("--lock-wait must be a number of seconds", 2);
            seconds = std::stoull(given.at("--lock-wait"));
            if (seconds > 3600) throw Error("--lock-wait must be at most 3600 seconds", 2);
            store.lock_wait_seconds = static_cast<unsigned>(seconds);
        }
        auto result = store.install(request);
        auto reply = result.to_json();
        if (!publisher.is_null()) { reply["publisher_authentication"] = "signature_verified"; reply["publisher"] = publisher; }
        return {0, "sdk", reply,
                (repairing ? "repaired installation metadata: " : result.already_installed ? "already installed: " : "installed: ") + result.identity.directory()};
    }

    if (action == "list") {
        auto given = options(args, 2, {"--store"});
        SdkStore store(store_path(given));
        Json items = Json::array();
        for (const auto& entry : store.list())
            items.push_back({{"directory", entry.directory}, {"version", entry.version}, {"content12", entry.content12},
                             {"path", entry.path.string()}, {"has_contract", entry.has_contract}, {"target", entry.target}, {"stage", entry.stage}, {"profile", entry.profile}});
        return {0, "sdk", {{"store", store.root().string()}, {"sdks", items}}, std::to_string(items.size()) + " SDK(s) installed"};
    }

    if (action == "verify") {
        if (args.size() < 3) throw Error(usage, 2);
        auto given = options(args, 3, {"--store"});
        SdkStore store(store_path(given));
        auto files = store.verify(args[2]);
        return {0, "sdk", {{"directory", args[2]}, {"files", files}, {"verified", true}}, "verified: " + args[2]};
    }

    if (action == "recover") {
        auto given = options(args, 2, {"--store"});
        SdkStore store(store_path(given));
        auto removed = store.recover();
        Json items = Json::array();
        for (const auto& item : removed) items.push_back(item);
        return {0, "sdk", {{"removed", items}}, std::to_string(removed.size()) + " leftover(s) removed"};
    }

    throw Error(usage, 2);
}

}  // namespace crtcli
