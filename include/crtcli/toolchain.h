#pragma once
#include <crtcli/core.h>
#include <map>
namespace crtcli {
struct Toolchain {
    fs::path sdk, contract_path, cc, cxx, linker, archiver, resource;
    std::string os_sdk;   // this host's OS SDK location for @OS_SDK@ (empty when the contract needs none)
    Json contract, selection, local;
    // Maps the local, uncommitted `.sdk.json` (format 0) onto the `configure` option names.
    static std::map<std::string, std::string> read_sdk_config(const fs::path& file);
    // `--sdk <ref>` selects an SDK installed in the shared store by directory name (`<version>-<content12>`) or by a
    // content-identity prefix of at least 8 hex digits; `--sdk-root`/`--sdk-id` remain local handoff selections.
    static Toolchain configure(const std::map<std::string, std::string>& options);
    // Select the only installed SDK matching the requested profile, native target and version ("*" matches any).
    static std::string select_store_sdk(const std::string& version, const std::string& profile = "dev");
    static Toolchain load(const fs::path& root);
    // Pure SDK expansion shared by execution and editor export; includes compile depfile argv.
    std::vector<std::string> arguments(const std::string& operation, bool cpp,
                const std::vector<std::string>& inputs, const fs::path& output,
                const std::vector<std::string>& extra, const std::vector<std::string>& libraries,
                const std::string& mode = "executable-static", const std::vector<std::string>& system_link = {}) const;
    // Returns false when the up-to-date output of an identical earlier command was reused.
    bool invoke(const std::string& operation, bool cpp, const std::vector<std::string>& inputs,
                const fs::path& output, const std::vector<std::string>& extra, const std::vector<std::string>& libraries,
                Json& commands, const std::string& mode = "executable-static", const fs::path& directory = {},
                const std::vector<std::string>& system_link = {}) const;
};
}
