#include <crtcli/environment.h>
#include <crt/platform.h>
#include <cstdlib>
#include <cstring>
#include <strings.h>
#include <unistd.h>
namespace crtcli {
namespace {
void inherit(ChildEnvironment& environment, const char* name) {
    const char* value = std::getenv(name);
    if (!value && std::string(crt_get_platform_info()->os) == "windows") value = find_environment(environ, name, true);
    if (value) {
        environment.values.push_back(std::string(name) + "=" + value);
        environment.inherited_names.push_back(name);
    }
}
}

const char* find_environment(const char* const* entries, const char* name, bool ignore_case) {
    const std::size_t length = std::strlen(name);
    for (; entries && *entries; ++entries)
        if ((ignore_case ? strncasecmp(*entries, name, length) : std::strncmp(*entries, name, length)) == 0 &&
            (*entries)[length] == '=') return *entries + length + 1;
    return nullptr;
}

ChildEnvironment child_environment(bool host_tool, const std::vector<std::string>& runtime_path) {
    const bool windows = std::string(crt_get_platform_info()->os) == "windows";
    std::string search = "/nonexistent";
    if (windows && !runtime_path.empty()) {
        search.clear();
        for (const auto& directory : runtime_path) {
            require(fs::path(directory).is_absolute() && directory.find(';') == std::string::npos &&
                    directory.find('\0') == std::string::npos, "runtime search directory must be absolute and contain no PATH separator");
            require_native_utf8(directory, "runtime search directory");
            search += (search.empty() ? "" : ";") + directory;
        }
    }
    ChildEnvironment result{{}, {{"PATH", search}, {"LC_ALL", "C"}}, Json::array()};
    if (host_tool && windows) result.fixed["CRT_SPAWN_NATIVE_WINDOWS"] = "1";
    for (auto it = result.fixed.begin(); it != result.fixed.end(); ++it)
        result.values.push_back(it.key() + "=" + it.value().get<std::string>());
    for (const auto& key : {"HOME", "USERPROFILE", "TMPDIR", "SystemRoot"}) inherit(result, key);
    return result;
}

ChildEnvironment app_run_environment(const std::vector<std::string>& runtime_path) {
    auto result = child_environment(false, runtime_path);
    const std::string os = crt_get_platform_info()->os;
    if (os == "windows") {
        // Without these, Windows resolves the application's temporary directory to USERPROFILE, where a long
        // path leaves no room for CRT's AF_UNIX socket files.
        inherit(result, "TEMP");
        inherit(result, "TMP");
    }
    if (os == "linux") {
        inherit(result, "XDG_RUNTIME_DIR");
        inherit(result, "WAYLAND_DISPLAY");
    }
    return result;
}
}
