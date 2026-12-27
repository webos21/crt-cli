// SDK store transactions on real tar.xz archives: install, identity, immutability, recovery, locking, no partial
// publication. The archives are built by the test (tar_fixture.h); nothing here touches the user's real store.
#include "tar_fixture.h"
#include <crtcli/sdk_store.h>
#include <cstdlib>
#include <functional>
#include <unistd.h>
using namespace crtcli;
using namespace tarfix;
namespace {
size_t checks = 0;
void check(bool condition, const std::string& message) { require(condition, "test failed: " + message); ++checks; }

std::vector<Entry> sdk_entries(const std::string& prefix = "", const std::string& stage = "02-cxx", Json target = native_target(), const std::string& marker = "a") {
    Json manifest{{"format", 1}, {"stage", stage}, {"target", target}};
    Json profile{{"format", 1}, {"profile", "dev"}, {"target", target}};
    std::vector<Entry> entries;
    if (!prefix.empty()) entries.push_back(make_dir(prefix));
    auto at = [&](const std::string& name) { return prefix.empty() ? name : prefix + "/" + name; };
    entries.push_back(make_file(at("VERSION"), "1.2.3\n"));
    entries.push_back(make_file(at("manifest.json"), manifest.dump()));
    entries.push_back(make_dir(at("share")));
    entries.push_back(make_dir(at("share/crt")));
    entries.push_back(make_dir(at("share/crt/contracts")));
    entries.push_back(make_file(at("share/crt/contracts/development.json"), profile.dump()));
    entries.push_back(make_dir(at("lib")));
    entries.push_back(make_file(at("lib/libx.a"), "archive " + marker));
    entries.push_back(make_file(at("bin-tool"), "#!/bin/sh\n", 0755));
    return entries;
}

std::string failure(SdkStore& store, const InstallRequest& request) {
    try { store.install(request); } catch (const Error& error) { return error.what(); }
    return {};
}

size_t directories_in(const fs::path& path) {
    size_t count = 0;
    if (fs::is_directory(path)) for (const auto& entry : fs::directory_iterator(path)) { (void)entry; ++count; }
    return count;
}

// A lock is an OS-held file that stays on disk (store_lock.h); only a directory is a leftover or held directory lock.
size_t lock_directories_in(const fs::path& path) {
    size_t count = 0;
    if (fs::is_directory(path)) for (const auto& entry : fs::directory_iterator(path)) if (entry.is_directory()) ++count;
    return count;
}
}  // namespace

int main() {
    const char* temporary = std::getenv("TMPDIR");
    fs::path base = fs::path(temporary ? temporary : "/tmp") / ("crt-cli-sdk-store-" + std::to_string(getpid()));
    fs::remove_all(base);
    fs::create_directories(base);
    Work work(base);
    try {
        auto bytes_of = [&](const std::vector<Entry>& entries) { return work.archive(xz_of(tar_of(entries))); };
        auto request_for = [&](const fs::path& archive) {
            InstallRequest request; request.archive = archive; request.archive_sha256 = file_sha256(archive); return request;
        };
        SdkStore store(base / "store");

        // First installation.
        auto flat = bytes_of(sdk_entries());
        auto first = store.install(request_for(flat));
        check(!first.already_installed, "first install reports a new SDK");
        check(first.identity.version == "1.2.3", "version from VERSION");
        check(first.identity.content_sha256.size() == 64, "full content identity");
        check(first.path == store.root() / first.identity.directory(), "published under its identity");
        check(fs::is_regular_file(first.path / "lib/libx.a"), "files present after publication");
        check(store.list().size() == 1 && store.list()[0].directory == first.identity.directory(), "list shows exactly the SDK");
        check(store.list()[0].profile == "dev" && store.list()[0].stage == "02-cxx", "list reads manifest and profile");
        check(store.verify(first.identity.directory()) >= 4, "verify counts files");
        auto plain_receipt = read_json(store.receipt_path(first.identity.directory()));
        check(plain_receipt.at("contract").is_null() && plain_receipt.at("sdk") == first.identity.to_json(), "plain install records explicit absence of a contract");
        check(first.receipt_stored, "first install reports the published receipt");
        check(directories_in(store.root() / ".staging") == 0, "staging is empty after success");
        check(lock_directories_in(store.root() / ".locks") == 0, "locks are released after success");

        // A Full SDK may coexist at the same version without rewriting a Dev receipt.
        {
            const auto target = native_target();
            const auto os = target.at("os");
            const std::string producer(40, 'a');
            const Json provenance{{"producer_working_tree_dirty", false}, {"base_source_commit", producer},
                                  {"compile_provenance", {{"source_commit", producer}, {"working_tree_dirty", false}}}};
            const Json manifest{{"format", 1}, {"stage", "06-web"}, {"target", target}, {"source_commit", producer}};
            Json profile = provenance;
            profile.update(Json{{"format", 1}, {"profile", "full"}, {"target", target}, {"version", "1.2.3"},
                                {"producer_source_commit", producer}, {"capabilities", {"crt-platform-queries-1", "json-sha2-1",
                                 "crt-narrow-encoding-1", "crtgfx-1", "crtmedia-1", "crtui-1", "crtweb-1"}}});
            auto full = sdk_entries("06-web", "06-web");
            for (auto& item : full) {
                if (item.name == "06-web/manifest.json") item = make_file(item.name, manifest.dump());
                if (item.name == "06-web/share/crt/contracts/development.json")
                    item = make_file("06-web/share/crt/contracts/full.json", profile.dump());
            }
            const auto archive = os == "windows" ? work.archive(zip_of(full)) : bytes_of(full);
            const auto scratch = work.fresh();
            const auto report = extract_archive(archive, scratch);
            const auto sdk = scratch / "06-web";
            const auto identity = read_identity(sdk);
            check(failure(store, request_for(archive)).find("pinned release manifest") != std::string::npos,
                  "archive-only install cannot bypass the Full release binding");
            Json promise{{"format", 1}, {"archive_format", report.format}, {"root", "06-web"}, {"version", identity.version},
                         {"stage", "06-web"}, {"profile", "full"}, {"target", target}, {"content_sha256", identity.content_sha256},
                         {"entries", report.entries}, {"files", report.files}, {"directories", report.directories},
                         {"symlinks", report.symlinks}, {"uncompressed_bytes", report.bytes}, {"max_file_bytes", 1000},
                         {"max_path_bytes", 128}, {"max_depth", 8},
                         {"profile_sidecar", {{"path", sdk_profile_path("full")}, {"sha256", file_sha256(sdk / sdk_profile_path("full"))}}}};
            Json modes = Json::object();
            for (const std::string mode : {"executable-static", "executable-shared", "static-library", "shared-library"})
                modes[mode] = {{"compile_c", {"-c"}}, {"compile_cxx", {"-c"}}, {"archive", {"rcs"}},
                               {"link_c", {"-o"}}, {"link_cxx", {"-o"}}};
            Json contract{{"schema", "crt.experimental.native-toolchain"}, {"format", 1},
                          {"policy", "native-targets-exceptions-rtti"},
                          {"sdk_content_sha256", identity.content_sha256}, {"sdk_inventory", inventory(sdk)},
                          {"target", target}, {"producer_source_commit", producer}, {"provenance", provenance},
                          {"modes", modes}, {"full", {{"profile", "full"}, {"stage", "06-web"},
                          {"profile_path", sdk_profile_path("full")}, {"components", {{"crtweb", Json::object()}}},
                          {"web_runtime", {{"process_directory", "libexec/crtweb"}}}}}};
            auto request = request_for(archive);
            request.metadata = InstallMetadata::from_json(promise);
            request.full_source_commit = producer;
            check(failure(store, request).find("portable toolchain contract") != std::string::npos, "Full without a contract is refused");
            request.contract = base / "full-toolchain.json";
            write_text(request.contract, contract.dump());
            request.contract_sha256 = file_sha256(request.contract);
            const auto valid = request.metadata->profile_sha256;
            request.metadata->profile_sha256 = std::string(64, '0');
            check(failure(store, request).find("Full profile SHA-256 mismatch") != std::string::npos, "wrong Full profile pin refused");
            request.metadata->profile_sha256 = valid;
            auto foreign = contract;
            foreign["target"] = Json{{"os", "foreign"}, {"arch", "unknown"}};
            write_text(request.contract, foreign.dump());
            check(failure(store, request).find("toolchain contract SHA-256 mismatch") != std::string::npos,
                  "changed contract refused before extraction");
            const auto contract_pin = request.contract_sha256;
            request.contract_sha256 = file_sha256(request.contract);
            check(failure(store, request).find("Full toolchain target") != std::string::npos,
                  "re-pinned foreign contract does not match the Full SDK");
            request.contract_sha256 = contract_pin;
            write_text(request.contract, contract.dump());
            const auto installed = store.install(request);
            check(installed.path != first.path && installed.identity.version == first.identity.version, "Full/Dev of the same version coexist");
            check(store.verified_receipt(installed.identity.directory()).at("full").at("profile_sha256") == valid,
                  "receipt binds the exact Full profile");
            check(read_json(store.receipt_path(first.identity.directory())) == plain_receipt, "Dev receipt unchanged by Full install");
            check(store.install(request).already_installed, "Full reinstall is idempotent");
            auto damaged = read_json(store.receipt_path(installed.identity.directory()));
            damaged.erase("full");
            write_text(store.receipt_path(installed.identity.directory()), damaged.dump());
            try { store.verify(installed.identity.directory()); check(false, "unbound Full receipt verified"); }
            catch (const Error& error) {
                check(std::string(error.what()).find("lacks its profile and contract binding") != std::string::npos,
                      "missing Full binding fails closed");
            }
            fs::remove_all(installed.path);
            fs::remove(store.contract_path(installed.identity.directory()));
            fs::remove(store.receipt_path(installed.identity.directory()));
        }

        // Same content again, including inside a wrapper directory: nothing changes.
        auto again = store.install(request_for(flat));
        check(again.already_installed && again.path == first.path, "identical archive is idempotent");
        auto wrapped = store.install(request_for(bytes_of(sdk_entries("crt-1.2.3-dev"))));
        check(wrapped.already_installed && wrapped.identity.content_sha256 == first.identity.content_sha256, "wrapper directory does not change identity");
        check(store.list().size() == 1, "still one SDK");

        // The same SDK as a zip is the same identity (format is not part of it).
        auto zipped = work.archive(zip_of(sdk_entries()));
        auto from_zip = store.install(request_for(zipped));
        check(from_zip.already_installed && from_zip.identity.content_sha256 == first.identity.content_sha256, "zip and tar.xz of one SDK share an identity");
        check(from_zip.extracted.format == "zip", "zip format reported");

        // Expected identities.
        auto request = request_for(flat);
        request.expected_content_sha256 = first.identity.content_sha256;
        check(failure(store, request).empty(), "matching content identity accepted");
        request.expected_content_sha256 = std::string(64, '0');
        check(failure(store, request).find("content identity mismatch") != std::string::npos, "wrong content identity refused");
        request = request_for(flat);
        request.archive_sha256 = std::string(64, '1');
        check(failure(store, request).find("archive SHA-256 mismatch") != std::string::npos, "wrong archive digest refused");

        // Unacceptable SDKs never reach the store.
        auto other = request_for(bytes_of(sdk_entries("", "02-cxx", Json{{"os", "nowhere"}, {"arch", "none"}}, "b")));
        check(failure(store, other).find("is not this host") != std::string::npos, "foreign target refused");
        auto stage = request_for(bytes_of(sdk_entries("", "01-c", native_target(), "c")));
        check(failure(store, stage).find("stage") != std::string::npos, "wrong stage refused");
        auto entries = sdk_entries("", "02-cxx", native_target(), "d");
        entries.erase(entries.begin());
        check(failure(store, request_for(bytes_of(entries))).find("missing VERSION") != std::string::npos, "missing VERSION refused");
        auto hostile = sdk_entries("", "02-cxx", native_target(), "e");
        hostile.push_back(make_file("../escape", "x"));
        check(failure(store, request_for(bytes_of(hostile))).find("..") != std::string::npos, "unsafe archive refused");
        check(failure(store, InstallRequest{work.root / "absent.tar.xz", std::string(64, '0'), "", {}}).find("not found") != std::string::npos, "missing archive refused");
        check(store.list().size() == 1, "failed installs published nothing");
        check(directories_in(store.root() / ".staging") == 0, "failed installs leave no staging");
        check(lock_directories_in(store.root() / ".locks") == 0, "failed installs leave no locks");

        // A second, different SDK coexists.
        auto changed = store.install(request_for(bytes_of(sdk_entries("", "02-cxx", native_target(), "z"))));
        check(!changed.already_installed && changed.path != first.path, "different content gets its own directory");
        check(store.list().size() == 2, "two SDKs listed");

        // Immutability: a damaged installation is reported and never silently replaced.
        write_text(first.path / "lib/libx.a", "tampered");
        std::string verify_error;
        try { store.verify(first.identity.directory()); } catch (const Error& error) { verify_error = error.what(); }
        check(verify_error.find("no longer matches") != std::string::npos, "verify detects a modified file");
        check(failure(store, request_for(flat)).find("immutable") != std::string::npos, "damaged install is not overwritten");

        // Install metadata: the producer's promise about the tree, enforced before and after extraction.
        {
            SdkStore meta_store(base / "meta-store");
            auto wrapped_sdk = bytes_of(sdk_entries("dev", "02-cxx", native_target(), "m"));
            auto probe_dir = work.fresh();
            auto probe_report = extract_archive(wrapped_sdk, probe_dir);
            auto probe_identity = read_identity(probe_dir / "dev");
            auto manifest_json = read_json(probe_dir / "dev/manifest.json");
            Json promise{{"format", 1}, {"archive_format", "tar.xz"}, {"root", "dev"}, {"version", "1.2.3"}, {"stage", "02-cxx"}, {"profile", "dev"},
                         {"target", native_target()}, {"content_sha256", probe_identity.content_sha256}, {"entries", probe_report.entries},
                         {"files", probe_report.files}, {"directories", probe_report.directories}, {"symlinks", probe_report.symlinks},
                         {"uncompressed_bytes", probe_report.bytes}, {"max_file_bytes", 400}, {"max_path_bytes", 64}, {"max_depth", 6}};
            auto with = [&](const std::function<void(Json&)>& change) {
                Json copy = promise; change(copy);
                InstallRequest r = request_for(wrapped_sdk);
                try { r.metadata = InstallMetadata::from_json(copy); } catch (const Error& error) { return std::string(error.what()); }
                r.expected_content_sha256 = r.metadata->content_sha256;
                return failure(meta_store, r);
            };
            auto expect = [&](const std::string& why, const std::function<void(Json&)>& change, const std::string& text) {
                auto message = with(change);
                check(message.find(text) != std::string::npos, why + " (got: " + message + ")");
                check(meta_store.list().empty(), why + ": nothing published");
            };
            expect("more files than promised", [](Json& j) { j["files"] = j["files"].get<uint64_t>() + 1; j["entries"] = j["entries"].get<uint64_t>() + 1; }, "differ from the release metadata");
            expect("fewer bytes than promised", [](Json& j) { j["uncompressed_bytes"] = j["uncompressed_bytes"].get<uint64_t>() - 1; }, "total size limit");
            expect("entry limit", [](Json& j) { j["entries"] = 3; j["files"] = 1; j["directories"] = 1; j["symlinks"] = 1; }, "more than 3 entries");
            expect("file limit", [](Json& j) { j["max_file_bytes"] = 4; }, "per-file limit");
            expect("path limit", [](Json& j) { j["max_path_bytes"] = 10; }, "path");
            expect("depth limit", [](Json& j) { j["max_depth"] = 1; }, "path");
            expect("wrong root", [](Json& j) { j["root"] = "other"; }, "promised root");
            expect("wrong format", [](Json& j) { j["archive_format"] = "zip"; }, "archive format");
            expect("wrong identity", [](Json& j) { j["content_sha256"] = std::string(64, 'a'); }, "content identity mismatch");
            expect("wrong version", [](Json& j) { j["version"] = "9.9.9"; }, "VERSION");
            expect("Full profile on a Dev stage", [](Json& j) { j["profile"] = "full"; }, "requires the native 06-web");
            expect("inconsistent counts", [](Json& j) { j["entries"] = 1; }, "inconsistent");
            expect("missing field", [](Json& j) { j.erase("max_depth"); }, "max_depth");
            expect("unsupported format", [](Json& j) { j["format"] = 2; }, "unsupported install metadata");
            check(with([](Json&) {}).empty(), "exact metadata installs");
            check(meta_store.list().size() == 1, "installed under metadata");
        }

        // Recovery and locking. Process ids: ours is alive; a number beyond any pid_max is not.
        const std::string dead = "999999999";
        auto fresh_archive = request_for(bytes_of(sdk_entries("", "02-cxx", native_target(), "y")));
        fs::create_directories(store.root() / ".staging" / "old");
        write_text(store.root() / ".staging" / "old" / "txn.json", Json{{"pid", 999999999L}}.dump());
        fs::create_directories(store.root() / ".staging" / "live");
        write_text(store.root() / ".staging" / "live" / "txn.json", Json{{"pid", static_cast<long>(getpid())}}.dump());
        auto removed = store.recover();
        check(removed.size() == 1 && removed[0] == ".staging/old", "recover removes only the dead transaction");
        check(fs::exists(store.root() / ".staging" / "live"), "a live transaction is kept");
        fs::remove_all(store.root() / ".staging" / "live");

        // The identity of the next archive, to place a lock where install will look for it.
        auto probe = work.fresh();
        extract_archive(fresh_archive.archive, probe);
        auto lock = store.root() / ".locks" / (read_identity(probe).content_sha256.substr(0, 12) + ".lock");
        fs::create_directories(lock);
        write_text(lock / "owner", std::to_string(getpid()) + "\n");
        check(failure(store, fresh_archive).find("in progress") != std::string::npos, "a live lock blocks installation");
        check(store.list().size() == 2, "a blocked install published nothing");
        fs::remove_all(lock);
        fs::create_directories(lock);
        write_text(lock / "owner", dead + "\n");
        auto stolen = store.install(fresh_archive);
        check(!stolen.already_installed && store.list().size() == 3, "a dead owner's lock is taken over");
        check(lock_directories_in(store.root() / ".locks") == 0, "the lock is released");

        // A release's toolchain contract is kept beside the SDK it belongs to and is as immutable as that SDK.
        {
            SdkStore contract_store(base / "contract-store");
            auto identity_of = [&](const fs::path& archive) { auto probe = work.fresh(); extract_archive(archive, probe); return read_identity(fs::exists(probe / "VERSION") ? probe : probe / "dev").content_sha256; };
            auto write_contract = [&](const std::string& name, const std::string& identity, const std::function<void(Json&)>& change) {
                Json document{{"schema", "crt.experimental.native-toolchain"}, {"format", 1}, {"sdk_content_sha256", identity}};
                change(document);
                auto file = base / name;
                write_text(file, document.dump(2) + "\n");
                return file;
            };
            auto install_with = [&](const fs::path& archive, const fs::path& contract) {
                auto request = request_for(archive);
                if (!contract.empty()) { request.contract = contract; request.contract_sha256 = file_sha256(contract); }
                return request;
            };
            auto leftovers = [&] { size_t count = 0; if (fs::is_directory(contract_store.root() / ".contracts")) for (const auto& e : fs::directory_iterator(contract_store.root() / ".contracts")) { (void)e; ++count; } return count; };

            auto k_archive = bytes_of(sdk_entries("", "02-cxx", native_target(), "k"));
            const auto k_identity = identity_of(k_archive);
            auto good = write_contract("good-contract.json", k_identity, [](Json&) {});
            auto stored = contract_store.install(install_with(k_archive, good));
            check(!stored.already_installed && stored.contract_stored, "a contract is stored with a new SDK");
            check(fs::is_regular_file(contract_store.contract_path(stored.identity.directory())) &&
                  file_sha256(contract_store.contract_path(stored.identity.directory())) == file_sha256(good), "the stored contract is the verified file");
            check(contract_store.list().size() == 1 && contract_store.list()[0].has_contract, "list reports the stored contract");
            check(stored.to_json().at("contract_stored") == true, "the result reports it");

            auto again_k = contract_store.install(install_with(k_archive, good));
            check(again_k.already_installed && !again_k.contract_stored, "the same contract again changes nothing");
            auto other_k = write_contract("other-contract.json", k_identity, [](Json& d) { d["policy"] = "different"; });
            check(failure(contract_store, install_with(k_archive, other_k)).find("immutable") != std::string::npos, "a different contract for an installed SDK is refused");
            check(contract_store.install(install_with(k_archive, fs::path())).already_installed, "installing without a contract is still fine");
            check(file_sha256(contract_store.contract_path(stored.identity.directory())) == file_sha256(good), "the stored contract is unchanged");

            // Refusals publish nothing and leave nothing in the contract store.
            auto m_archive = bytes_of(sdk_entries("", "02-cxx", native_target(), "m"));
            const auto m_identity = identity_of(m_archive);
            check(failure(contract_store, install_with(m_archive, good)).find("belongs to SDK") != std::string::npos, "a contract of another SDK is refused");
            auto machine = write_contract("machine-contract.json", m_identity, [](Json& d) { d["external_os_sdk"] = "/Applications/Xcode.app/SDK"; });
            check(failure(contract_store, install_with(m_archive, machine)).find("machine path") != std::string::npos, "a host-specific contract is refused");
            auto wrong_schema = write_contract("schema-contract.json", m_identity, [](Json& d) { d["format"] = 2; });
            check(failure(contract_store, install_with(m_archive, wrong_schema)).find("unsupported toolchain contract") != std::string::npos, "an unknown contract format is refused");
            auto bad_digest = install_with(m_archive, write_contract("digest-contract.json", m_identity, [](Json&) {}));
            bad_digest.contract_sha256 = std::string(64, '0');
            check(failure(contract_store, bad_digest).find("SHA-256 mismatch") != std::string::npos, "a wrong contract digest is refused");
            check(contract_store.list().size() == 1 && leftovers() == 1, "refused contracts left no SDK and no file");

            // The store lists by directory name, so where an SDK appears depends on its content hash (and hence on the target):
            // look it up by identity instead of assuming a position.
            auto listed_has_contract = [&](const std::string& content_sha256) {
                for (const auto& entry : contract_store.list()) if (entry.content12 == content_sha256.substr(0, 12)) return entry.has_contract;
                check(false, "the SDK is listed: " + content_sha256.substr(0, 12));
                return false;
            };
            // A contract may be added to an SDK installed without one.
            auto plain = contract_store.install(install_with(m_archive, fs::path()));
            check(!plain.already_installed && !plain.contract_stored && !listed_has_contract(m_identity), "an SDK without a contract installs");
            auto added = contract_store.install(install_with(m_archive, write_contract("m-contract.json", m_identity, [](Json&) {})));
            check(added.already_installed && added.contract_stored && listed_has_contract(m_identity), "a contract is added to an installed SDK");

            // `verify` also covers the stored contract: it must stay a portable contract of this very SDK.
            auto verify_text = [&](const std::string& directory) {
                try { contract_store.verify(directory); } catch (const Error& error) { return std::string(error.what()); }
                return std::string();
            };
            auto m_directory = added.identity.directory();
            auto m_stored = contract_store.contract_path(m_directory);
            check(verify_text(m_directory).empty() && verify_text(stored.identity.directory()).empty(), "verify accepts SDKs with intact contracts");
            auto m_original = read_text(m_stored);
            Json m_json = Json::parse(m_original);
            m_json["external_os_sdk"] = "/x"; write_text(m_stored, m_json.dump());
            check(verify_text(m_directory).find("digest mismatch") != std::string::npos, "verify refuses a stored contract that names a machine path");
            m_json.erase("external_os_sdk"); m_json["sdk_content_sha256"] = std::string(64, '1'); write_text(m_stored, m_json.dump());
            check(verify_text(m_directory).find("digest mismatch") != std::string::npos, "verify refuses a stored contract of another SDK");
            m_json["sdk_content_sha256"] = m_identity; m_json["format"] = 2; write_text(m_stored, m_json.dump());
            check(verify_text(m_directory).find("digest mismatch") != std::string::npos, "verify refuses an unsupported stored contract");
            write_text(m_stored, "not json");
            check(verify_text(m_directory).find("digest mismatch") != std::string::npos, "verify refuses an unreadable stored contract");
            write_text(m_stored, m_original);
            check(verify_text(m_directory).empty(), "verify accepts the restored contract");

            // A semantically valid edit must not become a new pin on verify or configure.
            m_json = Json::parse(m_original); m_json["policy"] = "changed but still portable";
            write_text(m_stored, m_json.dump());
            check(verify_text(m_directory).find("digest mismatch") != std::string::npos, "a valid-looking policy edit is not trusted");
            try { contract_store.verified_receipt(m_directory); check(false, "changed policy accepted"); }
            catch (const Error& error) { check(std::string(error.what()).find("digest mismatch") != std::string::npos, "fresh selection cannot re-pin changed stored bytes"); }
            fs::remove(m_stored);
            check(verify_text(m_directory).find("no stored toolchain contract") != std::string::npos, "a required contract cannot disappear");
            write_text(m_stored, m_original);

            // Explicit repair uses a pinned wrapped release archive, never the current stored file's digest.
            auto repair_archive = bytes_of(sdk_entries("dev", "02-cxx", native_target(), "m"));
            auto repair_probe = work.fresh(); auto report = extract_archive(repair_archive, repair_probe);
            auto repair = install_with(repair_archive, base / "m-contract.json");
            InstallMetadata metadata;
            metadata.archive_format = report.format; metadata.root = "dev"; metadata.version = "1.2.3";
            metadata.stage = "02-cxx"; metadata.profile = "dev"; metadata.target = native_target(); metadata.content_sha256 = m_identity;
            metadata.entries = report.entries; metadata.files = report.files; metadata.directories = report.directories;
            metadata.symlinks = report.symlinks; metadata.uncompressed_bytes = report.bytes;
            metadata.max_file_bytes = 1048576; metadata.max_path_bytes = 4096; metadata.max_depth = 64;
            repair.metadata = metadata; repair.repair_directory = m_directory;
            auto pinned_receipt = read_text(contract_store.receipt_path(m_directory));
            auto before_sdk = read_identity(added.path).content_sha256;
            write_text(m_stored, m_json.dump());
            auto repaired = contract_store.install(repair);
            check(repaired.already_installed && repaired.receipt_stored && repaired.contract_stored, "explicit repair restores trusted metadata");
            check(read_text(m_stored) == m_original && read_identity(added.path).content_sha256 == before_sdk, "repair preserves SDK bytes and restores original contract");
            check(read_text(contract_store.receipt_path(m_directory)) == pinned_receipt, "repair does not change the receipt pin");
            auto wrong_repair = repair; wrong_repair.contract = write_contract("new-policy.json", m_identity, [](Json& d) { d["policy"] = "not the original"; });
            wrong_repair.contract_sha256 = file_sha256(wrong_repair.contract);
            check(failure(contract_store, wrong_repair).find("immutable") != std::string::npos, "repair cannot update a known contract pin");
            auto downgrade = repair; downgrade.contract.clear(); downgrade.contract_sha256.clear();
            check(failure(contract_store, downgrade).find("immutable") != std::string::npos, "repair cannot remove the original required-contract state");
            auto wrong_directory = repair; wrong_directory.repair_directory = first.identity.directory();
            check(failure(contract_store, wrong_directory).find("requested SDK identity") != std::string::npos, "repair cannot target another installed SDK");
            auto no_release = repair; no_release.metadata.reset();
            check(failure(contract_store, no_release).find("release install metadata") != std::string::npos, "repair without trusted release metadata is refused");

            // A legacy/mid-publication SDK without its receipt is untrusted until an explicit repair.
            fs::remove(contract_store.receipt_path(m_directory));
            write_text(m_stored, m_json.dump());
            check(verify_text(m_directory).find("receipt") != std::string::npos, "missing legacy receipt is not inferred from present files");
            check(failure(contract_store, install_with(repair_archive, base / "m-contract.json")).find("receipt") != std::string::npos, "ordinary reinstall does not bless a legacy store");
            check(read_text(m_stored) == m_json.dump(), "failed migration leaves unknown contract bytes untouched");
            contract_store.install(repair);
            check(verify_text(m_directory).empty() && read_text(m_stored) == m_original, "pinned-release repair migrates the legacy store");
            check(read_identity(added.path).content_sha256 == before_sdk, "legacy repair preserves the SDK identity");
            fs::remove(m_stored);
            check(verify_text(m_directory).find("no stored toolchain contract") != std::string::npos, "required contract loss fails closed");
            contract_store.install(repair);
            check(verify_text(m_directory).empty(), "required contract loss can be explicitly repaired");
            auto receipt_file = contract_store.receipt_path(m_directory);
            auto receipt_json = read_json(receipt_file); receipt_json["format"] = 99; write_text(receipt_file, receipt_json.dump());
            check(verify_text(m_directory).find("unsupported") != std::string::npos, "unknown receipt format is refused");
            write_text(receipt_file, pinned_receipt);
            if (native_target().at("os") != "windows") {
                auto outside = base / "outside-receipt"; write_text(outside, pinned_receipt);
                fs::remove(receipt_file); fs::create_symlink(outside, receipt_file);
                check(verify_text(m_directory).find("receipt") != std::string::npos, "a symlinked receipt is untrusted");
                fs::remove(receipt_file); write_text(receipt_file, pinned_receipt);
            }
            // Metadata without a required contract is also pinned, so adding an unrecorded policy is rejected.
            auto plain_stored = store.contract_path(changed.identity.directory()); fs::create_directories(plain_stored.parent_path());
            write_text(plain_stored, m_original);
            try { store.verify(changed.identity.directory()); check(false, "unexpected policy accepted"); }
            catch (const Error& error) { check(std::string(error.what()).find("declares none") != std::string::npos, "an unrecorded contract cannot be silently adopted"); }
            fs::remove(plain_stored);

            // Interruption while adding the first contract leaves the old null receipt. Explicit release repair
            // completes this permitted transition, but an ordinary reinstall must not infer it from current files.
            auto j_archive = bytes_of(sdk_entries("dev", "02-cxx", native_target(), "j"));
            auto j_identity = identity_of(j_archive);
            auto j_plain = contract_store.install(install_with(j_archive, fs::path()));
            auto j_contract = write_contract("j-contract.json", j_identity, [](Json&) {});
            write_text(contract_store.contract_path(j_plain.identity.directory()), read_text(j_contract));
            auto j_repair = install_with(j_archive, j_contract); j_repair.repair_directory = j_plain.identity.directory();
            auto j_metadata = metadata; j_metadata.content_sha256 = j_identity; j_repair.metadata = j_metadata;
            check(failure(contract_store, install_with(j_archive, j_contract)).find("declares none") != std::string::npos,
                  "interrupted contract addition is not silently adopted");
            contract_store.install(j_repair);
            check(verify_text(j_plain.identity.directory()).empty(), "explicit release repair completes interrupted contract addition");

            // Interrupted writes: only the dead owner's temporary file is a leftover.
            auto pending = [&](const std::string& owner) { return contract_store.root() / ".contracts" / ("x.json.tmp-" + owner); };
            write_text(pending("999999999"), "{}"); write_text(pending(std::to_string(getpid())), "{}");
            auto swept = contract_store.recover();
            check(swept.size() == 1 && swept[0] == ".contracts/x.json.tmp-999999999", "recover removes only a dead owner's contract file");
            check(fs::exists(pending(std::to_string(getpid()))), "a live owner's contract file is kept");
            fs::remove(pending(std::to_string(getpid())));
            auto receipt_temp = fs::path(contract_store.receipt_path(m_directory).string() + ".tmp-999999999");
            write_text(receipt_temp, "{}");
            auto live_receipt = fs::path(contract_store.receipt_path(m_directory).string() + ".tmp-" + std::to_string(getpid()));
            write_text(live_receipt, "{}");
            auto receipt_swept = contract_store.recover();
            check(receipt_swept.size() == 1 && !fs::exists(receipt_temp) && fs::exists(live_receipt), "recover removes dead receipt writes but preserves live writers");
            fs::remove(live_receipt);
        }
    } catch (const Error& error) {
        std::fprintf(stderr, "%s\n", error.what());
        fs::remove_all(base);
        return 1;
    }
    fs::remove_all(base);
    std::printf("sdk store test: %zu checks passed\n", checks);
    return 0;
}
