#include <crtcli/sdk_acquire.h>
#include <crtcli/sdk_store.h>
#include <chrono>
#include <cctype>
#include <set>
#include <unistd.h>

namespace crtcli {
namespace {
void keys(const Json& value, std::initializer_list<const char*> allowed) {
    require(value.is_object(), "SDK source fields must be objects");
    std::set<std::string> names;
    for (auto name : allowed) names.insert(name);
    for (const auto& field : value.items()) require(names.count(field.key()), "unknown SDK source field: " + field.key());
}
std::string text(const Json& value, const char* key) {
    require(value.contains(key) && value.at(key).is_string(), std::string("SDK source requires ") + key);
    auto result = value.at(key).get<std::string>();
    require(!result.empty() && result.find('\0') == std::string::npos, std::string("empty or invalid SDK source ") + key);
    return result;
}
std::string pin(const Json& value, const char* key) {
    auto result = text(value, key);
    require(result.size() == 64 && result.find_first_not_of("0123456789abcdef") == std::string::npos,
            std::string("SDK source ") + key + " must be 64 lowercase hex digits");
    return result;
}
uint64_t size(const Json& value, const char* key, uint64_t maximum) {
    require(value.contains(key) && value.at(key).is_number_unsigned(), std::string("SDK source requires an unsigned ") + key);
    const auto result = value.at(key).get<uint64_t>();
    require(result >= 1 && result <= maximum, std::string("SDK source ") + key + " exceeds its supported size limit");
    return result;
}
std::string url(const Json& value, const char* key) {
    auto result = text(value, key);
    require(result.rfind("https://", 0) == 0, "SDK source URLs require HTTPS");
    const auto host = result.substr(8, result.find('/', 8) - 8);
    require(result.rfind("https://", 0) == 0 && !host.empty() && host.find('@') == std::string::npos &&
            result.find_first_of("?#\r\n\t ") == std::string::npos,
            "SDK source URLs require HTTPS without credentials, query or fragment");
    return result;
}
void filename(const std::string& name) {
    require(!name.empty() && name.size() <= 200 && name[0] != '.' && name.find_first_of("/\\:") == std::string::npos,
            "SDK asset name must be a plain file name");
    for (unsigned char c : name) require(std::isalnum(c) || c == '.' || c == '-' || c == '_' || c == '+', "invalid SDK asset name");
    require(name != "txn.json" && name != "release-manifest.json" && name != "publisher-signature.bin", "SDK asset uses a reserved acquisition name");
}
Json asset(const Json& manifest, const std::string& name, uint64_t maximum) {
    require(manifest.contains("assets") && manifest.at("assets").is_array(), "release manifest requires assets");
    Json result;
    for (const auto& entry : manifest.at("assets")) {
        require(entry.is_object(), "invalid release manifest asset");
        if (entry.value("name", "") == name) { require(result.is_null(), "release manifest lists " + name + " twice"); result = entry; }
    }
    require(!result.is_null(), "release manifest has no asset named " + name);
    pin(result, "sha256"); size(result, "size", maximum);
    return result;
}
}

Json acquire_sdk(const fs::path& source, const fs::path& root, const std::string& version,
                 const std::string& requested_profile) {
    require(fs::is_regular_file(source) && fs::file_size(source) <= 65536, "SDK source must be a regular file of at most 64 KiB");
    const auto input = read_json(source);
    keys(input, {"schema", "format", "ca_file", "ca_sha256", "manifest", "archive", "contract_url", "sdk", "timeout_seconds", "redirect_policy", "redirect_hosts", "max_redirects", "publisher"});
    require(input.at("schema") == "crt-cli.sdk-source" && input.at("format") == 0, "unsupported SDK source schema/format");
    const auto& meta = input.at("manifest"); keys(meta, {"url", "sha256", "size"});
    const auto& archive = input.at("archive"); keys(archive, {"name", "url"});
    const auto& sdk = input.at("sdk"); keys(sdk, {"version", "content_sha256", "contract_sha256", "profile"});
    const auto profile = sdk.contains("profile") ? text(sdk, "profile") : "dev";
    require(profile == "dev" || profile == "full", "unsupported SDK source profile");
    require(requested_profile.empty() || requested_profile == profile, "project SDK profile differs from the pinned SDK source");
    const auto manifest_url = url(meta, "url"), manifest_pin = pin(meta, "sha256");
    const auto manifest_size = size(meta, "size", 1u << 20);
    const auto archive_url = url(archive, "url"), contract_url = url(input, "contract_url");
    const auto archive_name = text(archive, "name"); filename(archive_name);
    const auto content_pin = pin(sdk, "content_sha256"), contract_pin = pin(sdk, "contract_sha256");
    const auto sdk_version = text(sdk, "version");
    require(sdk_version.size() <= 64 && std::isalnum(static_cast<unsigned char>(sdk_version[0])), "invalid SDK source version");
    for (unsigned char c : sdk_version) require(std::isalnum(c) || c == '.' || c == '-' || c == '_' || c == '+', "invalid SDK source version");
    require(version == "*" || version == sdk_version, "project SDK version differs from the pinned SDK source");
    const fs::path ca = text(input, "ca_file");
    const auto ca_pin = pin(input, "ca_sha256");
    auto check_ca = [&] {
        require(ca.is_absolute() && fs::is_regular_file(ca) && fs::file_size(ca) <= (1u << 20) && file_sha256(ca) == ca_pin,
                "SDK source CA must be an absolute regular file matching ca_sha256 (at most 1 MiB)");
    };
    check_ca();
    // Optional, explicit redirect allow-list for hosting that serves assets through a redirect (GitHub releases). Absent: none.
    require(!(input.contains("redirect_policy") && input.contains("redirect_hosts")), "SDK source redirect_policy and redirect_hosts are mutually exclusive");
    std::vector<std::string> redirect_options;
    if (input.contains("redirect_policy")) {
        require(input.at("redirect_policy").is_string() && input.at("redirect_policy") == "github-release", "SDK source redirect_policy must be github-release");
        redirect_options = {"--redirect-policy", "github-release"};
    }
    if (input.contains("redirect_hosts")) {
        require(input.at("redirect_hosts").is_array() && !input.at("redirect_hosts").empty() && input.at("redirect_hosts").size() <= 8, "SDK source redirect_hosts must list 1 to 8 authorities");
        std::string joined;
        for (const auto& host : input.at("redirect_hosts")) {
            require(host.is_string() && host.get<std::string>().find(',') == std::string::npos, "SDK source redirect_hosts entries must be strings");
            joined += (joined.empty() ? "" : ",") + host.get<std::string>();
        }
        redirect_options = {"--redirect-hosts", joined};
    }
    if (input.contains("max_redirects")) {
        require(!redirect_options.empty(), "SDK source max_redirects needs redirect_policy or redirect_hosts");
        redirect_options.insert(redirect_options.end(), {"--max-redirects", std::to_string(size(input, "max_redirects", 5))});
    }
    // Optional, explicit publisher authentication of the SDK archive: a caller-pinned public key (by file and by SPKI SHA-256) and a
    // pinned detached RSA-PSS signature over the archive bytes. Absent: the acquisition stays "not_verified". Present: it fails closed.
    fs::path publisher_key;
    std::string publisher_pin, signature_url, signature_pin;
    uint64_t signature_size = 0;
    if (input.contains("publisher")) {
        const auto& publisher = input.at("publisher"); keys(publisher, {"key_file", "key_spki_sha256", "archive_signature"});
        const auto& signature = publisher.at("archive_signature"); keys(signature, {"url", "sha256", "size"});
        publisher_key = text(publisher, "key_file");
        publisher_pin = pin(publisher, "key_spki_sha256");
        signature_url = url(signature, "url"); signature_pin = pin(signature, "sha256"); signature_size = size(signature, "size", 1024);
        require(publisher_key.is_absolute() && fs::is_regular_file(publisher_key) && fs::file_size(publisher_key) <= 65536,
                "SDK source publisher key_file must be an absolute regular file of at most 64 KiB");
    }
    const auto timeout = input.contains("timeout_seconds") ? size(input, "timeout_seconds", 3600) : 60;
    require(root.is_absolute() && !fs::is_symlink(root) && !fs::is_symlink(root / ".staging"), "SDK acquisition store/staging must be absolute, non-symlink directories");
    const auto directory = sdk_version + "-" + content_pin.substr(0, 12);
    SdkStore store(root);
    Json provenance{{"source_sha256", file_sha256(source)}, {"manifest_sha256", manifest_pin}, {"ca_sha256", ca_pin},
                    {"integrity", "explicit-pinned-inputs"}, {"publisher_authentication", "not_verified"}, {"downloads", Json::array()}};
    if (!publisher_pin.empty()) provenance["publisher_key_spki_sha256"] = publisher_pin;
    if (fs::exists(fs::symlink_status(root / directory))) {
        require(!fs::is_symlink(root / directory) && fs::is_directory(root / directory), "installed SDK must be a real directory");
        store.verify(directory);
        const auto receipt = store.verified_receipt(directory);
        require(receipt.at("sdk").at("content_sha256") == content_pin && receipt.at("sdk").at("version") == sdk_version &&
                !receipt.at("contract").is_null() && receipt.at("contract").at("sha256") == contract_pin &&
                receipt.contains("full") == (profile == "full"),
                "installed SDK does not match the pinned SDK source identity/contract");
        require(sdk_problems(root / directory).empty(), "installed SDK source is not compatible with this native host");
        if (!publisher_pin.empty()) provenance["publisher_note"] = "installed SDK reused; no archive was downloaded, so the signature was not re-checked";
        return {{"identity", receipt.at("sdk")}, {"path", (root / directory).string()}, {"already_installed", true}, {"acquisition", provenance}};
    }

    fs::create_directories(root / ".staging");
    store.recover();
    const auto pending = root / ".staging" / ("fetch-" + std::to_string(getpid()) + "-" +
        std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    require(fs::create_directory(pending), "cannot create SDK acquisition staging");
    struct Cleanup { fs::path path; ~Cleanup() { std::error_code ignored; fs::remove_all(path, ignored); } } cleanup{pending};
    write_text(pending / "txn.json", Json{{"pid", getpid()}, {"state", "fetching"}, {"source_sha256", provenance.at("source_sha256")}}.dump() + "\n");
    auto download = [&](const std::string& address, const std::string& name, const std::string& digest, uint64_t bytes, bool signed_asset = false) {
        check_ca();
        std::vector<std::string> command{"fetch", "--url", address, "--ca-file", ca.string(), "--output", (pending / name).string(),
                                         "--sha256", digest, "--size", std::to_string(bytes), "--timeout", std::to_string(timeout)};
        command.insert(command.end(), redirect_options.begin(), redirect_options.end());
        if (signed_asset) command.insert(command.end(), {"--publisher-key", publisher_key.string(), "--signature", (pending / "publisher-signature.bin").string()});
        auto result = fetch(command);
        require(result.code == 0, "SDK acquisition fetch failed (" + result.data.value("code", "failure") + "): " + result.data.value("message", "transfer failed"));
        Json record{{"url", address}, {"sha256", digest}, {"size", bytes}};
        if (result.data.contains("trust") && result.data.at("trust").contains("redirects")) {
            record["redirect_chain"] = result.data.at("trust").at("redirects").at("chain");
        }
        if (signed_asset) {
            require(result.data.value("publisher_authentication", "") == "signature_verified" && result.data.contains("publisher") &&
                    result.data.at("publisher").value("public_key_spki_sha256", "") == publisher_pin,
                    "SDK archive was not verified by the pinned publisher key");
            record["publisher_authentication"] = "signature_verified";
            provenance["publisher_authentication"] = "signature_verified";
        }
        provenance["downloads"].push_back(record);
    };
    download(manifest_url, "release-manifest.json", manifest_pin, manifest_size);
    auto manifest = read_json(pending / "release-manifest.json");
    // CRT release envelopes have no top-level format; the archive's install
    // metadata owns format 1 and is validated below by InstallMetadata.
    require(manifest.is_object() && manifest.at("version") == sdk_version, "release manifest version differs from SDK source");
    auto package = asset(manifest, archive_name, 1ull << 31);
    const auto metadata = InstallMetadata::from_json(package.at("install"));
    require(metadata.content_sha256 == content_pin && metadata.version == sdk_version &&
            metadata.stage == (profile == "full" ? "06-web" : "02-cxx") &&
            metadata.profile == profile && metadata.target == native_target(),
            std::string("release manifest does not match the pinned native ") + (profile == "full" ? "Full SDK" : "Dev SDK"));
    const auto contract_name = text(package, "contract"); filename(contract_name);
    require(contract_name != archive_name, "archive and contract must be distinct assets");
    auto policy = asset(manifest, contract_name, 16u << 20);
    require(pin(policy, "sha256") == contract_pin, "release manifest contract differs from the pinned SDK source");
    download(contract_url, contract_name, contract_pin, size(policy, "size", 16u << 20));
    if (!publisher_pin.empty()) {
        // The signature is fetched first, by its own pin; a missing, changed or foreign signature stops before the archive is downloaded.
        download(signature_url, "publisher-signature.bin", signature_pin, signature_size);
        provenance["publisher_signature_sha256"] = signature_pin;
    }
    download(archive_url, archive_name, pin(package, "sha256"), size(package, "size", 1ull << 31), !publisher_pin.empty());
    // The ordinary installer remains the authoritative release/archive/contract
    // validator and transaction owner. This is a native call, never a subprocess.
    auto installed = sdk_command({"sdk", "install", "--archive", (pending / archive_name).string(),
        "--release-manifest", (pending / "release-manifest.json").string(), "--release-manifest-sha256", manifest_pin, "--store", root.string()});
    require(installed.code == 0, "SDK acquisition installation failed");
    installed.data["acquisition"] = provenance;
    return installed.data;
}
}
