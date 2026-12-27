#include <crtcli/toolchain.h>
#include <crtcli/editor.h>
#include <crtcli/host_tools.h>
#include <crtcli/environment.h>
#include <crtcli/sdk_acquire.h>
#include <crtcli/sdk_store.h>
#include <crtcli/port_store.h>
#include <set>
#include <map>
#include <cctype>
#include <chrono>
#include <functional>
#include <unistd.h>

namespace crtcli {
namespace {
bool identifier(const std::string& name) {
    if (name.empty()) return false;
    for (unsigned char c : name) if (!std::isalnum(c) && c != '_' && c != '-' && c != '+') return false;
    return true;
}

Json project(const fs::path& root) {
    auto manifest = read_json(root / "crt.json");
    require(manifest.at("manifest_format") == 0 || manifest.at("manifest_format") == 1, "unsupported project manifest format");
    require(identifier(manifest.at("package").at("name")), "invalid package name");
    auto sdk = manifest.at("sdk");
    require((sdk.at("profile") == "dev" || sdk.at("profile") == "full") &&
            sdk.at("target") == "native" && sdk.at("storage") == "shared-immutable", "unsupported SDK request");
    require(manifest.contains("targets") != manifest.contains("application"), "declare targets or legacy application, not both");
    return manifest;
}

void match_request(const Json& manifest, const Toolchain& toolchain) {
    require(manifest.at("sdk").at("profile") == toolchain.selection.at("profile"), "project SDK profile mismatch");
    auto version = manifest.at("sdk").at("version").get<std::string>();
    require(version == "*" || version == toolchain.selection.at("version"), "project SDK version mismatch");
}

void binding_outputs(const fs::path& root) {
    require(!fs::is_symlink(root / ".crt") && !fs::is_symlink(root / ".crt/local.json") && !fs::is_symlink(root / "crt.lock"),
            "project binding outputs must not be symlinks");
}

bool first_build_binding(const fs::path& root, const Json& lock) {
    return lock.contains("lock_format") && lock.at("lock_format") == 1 && lock.value("state", "") == "unresolved" &&
           !lock.contains("selection") && !fs::exists(root / ".crt/local.json");
}

std::map<std::string, std::string> configure_inputs(const fs::path& root, const std::map<std::string, std::string>& options) {
    std::map<std::string, std::string> requested;
    const auto config = options.count("--sdk-config") ? fs::path(options.at("--sdk-config")) : root / ".sdk.json";
    if (options.count("--sdk-config") || fs::exists(config)) requested = Toolchain::read_sdk_config(config);
    // An explicit selector replaces any selector inherited from local config.
    if (options.count("--sdk") || options.count("--sdk-root") || options.count("--sdk-id") || options.count("--sdk-source"))
        for (auto selector : {"--sdk", "--sdk-root", "--sdk-id", "--sdk-source"}) requested.erase(selector);
    for (const auto& option : options)
        if (option.first != "--project" && option.first != "--sdk-config" && option.first != "--target") requested[option.first] = option.second;
    return requested;
}

void require_first_build_tools(const std::map<std::string, std::string>& options) {
    for (const auto& role : {"--cc", "--cxx", "--linker", "--ar"}) {
        require(options.count(role), std::string("first build requires explicit ") + role +
                " or its declaration in .sdk.json; install compatible LLVM tools and specify absolute paths for --cc, --cxx, --linker and --ar");
        require(fs::path(options.at(role)).is_absolute(), std::string("first-build tool must be an absolute path: ") + role +
                "; correct the path in .sdk.json or pass the absolute path to build");
    }
}

void select_installed_sdk(std::map<std::string, std::string>& options, const Json& manifest) {
    if (!options.empty() && !options.count("--sdk") && !options.count("--sdk-root") && !options.count("--sdk-id"))
        options["--sdk"] = Toolchain::select_store_sdk(manifest.at("sdk").at("version"), manifest.at("sdk").at("profile"));
}

Json binding_lock(const Toolchain& toolchain) {
    return {{"lock_format", 1}, {"state", "local-experiment"}, {"selection", toolchain.selection}};
}

// Build failures leave the unresolved lock untouched. Stage both metadata files
// before publishing local paths followed by the lock as the commit record.
// An interruption between renames is refused on the next build, never resolved
// again implicitly; explicit configure remains the recovery entry point.
void bind_first_build(const fs::path& root, const std::string& original_lock, const Toolchain& toolchain) {
    binding_outputs(root);
    require(read_text(root / "crt.lock") == original_lock && !fs::exists(root / ".crt/local.json"),
            "project binding changed during first build; inspect it and run configure explicitly");
    fs::create_directories(root / ".crt");
    const auto pending = root / ".crt" / ("binding.tmp-" + std::to_string(getpid()) + "-" +
        std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    require(fs::create_directory(pending), "cannot stage first-build binding");
    struct Cleanup { fs::path path; ~Cleanup() { std::error_code ignored; fs::remove_all(path, ignored); } } cleanup{pending};
    write_text(pending / "local.json", toolchain.local.dump(2) + "\n");
    write_text(pending / "crt.lock", binding_lock(toolchain).dump(2) + "\n");
    binding_outputs(root);
    require(read_text(root / "crt.lock") == original_lock && !fs::exists(root / ".crt/local.json"),
            "project binding changed during first build; inspect it and run configure explicitly");
    fs::rename(pending / "local.json", root / ".crt/local.json");
    try { fs::rename(pending / "crt.lock", root / "crt.lock"); }
    catch (...) { std::error_code ignored; fs::remove(root / ".crt/local.json", ignored); throw; }
}

std::string kind(const Json& target) { return target.value("kind", "executable"); }
std::string linkage(const Json& target) {
    return target.value("runtime_linkage", kind(target) == "shared-library" ? "shared" : "static");
}
std::string mode(const Json& target) {
    return kind(target) == "executable" ? "executable-" + linkage(target) : kind(target);
}

bool hex64(const std::string& value) {
    return value.size() == 64 && std::all_of(value.begin(), value.end(), [](unsigned char c) { return std::isdigit(c) || (c >= 'a' && c <= 'f'); });
}

// A target's explicit choice of provider for a port-recipe dependency (experimental, CLI-owned; D3 step 5).
struct PortUse { std::string name, provider, build_key; const PortAdapter* adapter = nullptr; };

struct Builder {
    fs::path root, build;
    std::map<std::string, std::vector<PortUse>> target_ports;
    std::map<std::string, fs::path> port_items;      // build key -> verified item directory
    std::set<std::string> rpaths;                    // -Wl,-rpath for the shared port libraries of the target being linked
    bool pinned = false;                             // crt.lock pins every provider-"port" dependency and the build matched them
    Json manifest, consumer_options, commands = Json::array(), artifacts = Json::object();
    size_t executed = 0, reused = 0;
    const Toolchain& toolchain;
    std::map<std::string, Json> targets;
    std::map<std::string, fs::path> outputs;
    std::map<std::string, bool> cpp;
    std::set<std::string> visiting;

    Builder(fs::path source, Json declaration, const Toolchain& tools)
        : root(std::move(source)), build(inside(root, "out/native")), manifest(std::move(declaration)), toolchain(tools) {
        // Planning and execution must share the same canonical, native-spelled
        // directory. A raw "out/native" join mixes separators on Windows and
        // produces different literal compiler argv despite naming the same file.
        build.make_preferred();
        consumer_options = read_json(toolchain.sdk / sdk_profile_path(toolchain.selection.at("profile"))).at("consumer_compile_options");
        auto list = manifest.contains("targets") ? manifest.at("targets") : Json::array({manifest.at("application")});
        require(list.is_array() && !list.empty(), "project targets are required");
        for (const auto& target : list) add(target, false);
        for (const auto& target : manifest.value("tests", Json::array())) add(target, true);
        for (const auto& entry : targets) {
            for (const auto& value : entry.second.value("dependencies", Json::array())) {
                std::string name = value;
                require(targets.count(name) && kind(targets.at(name)) != "executable", "dependency must name a library target: " + name);
                require(!(linkage(entry.second) == "static" && kind(entry.second) == "executable" && kind(targets.at(name)) == "shared-library"), "a shared-library consumer must select shared runtime linkage");
            }
        }
        read_ports();
        for (const auto& entry : targets) {
            if (kind(entry.second) != "executable") continue;
            std::set<std::string> checked;
            check_runtime_closure(entry.first, linkage(entry.second), checked);
        }
    }

    void check_runtime_closure(const std::string& name, const std::string& runtime,
                               std::set<std::string>& checked) const {
        if (!checked.insert(name).second) return;
        const auto& target = targets.at(name);
        require(runtime == "shared" || kind(target) != "shared-library",
                "a shared-library consumer must select shared runtime linkage");
        const bool has_libraries = !target.value("sdk_libraries", Json::array()).empty() || target_ports.count(name);
        // SDK/port DSOs use the same CRT domain as project DSOs. Check the
        // entire closure before configure publishes a binding or build writes
        // objects; a static archive can carry an explicit shared SDK choice.
        require(runtime == "shared" || !has_libraries || target.value("sdk_library_linkage", runtime) != "shared",
                "shared SDK/port libraries require shared runtime linkage");
        for (const auto& dependency : target.value("dependencies", Json::array()))
            check_runtime_closure(dependency.get<std::string>(), runtime, checked);
    }

    // `ports`: [{"name":"zlib","provider":"sdk"}] or [{"name":"zlib","provider":"port","build_key":"<64 hex>"}]. The choice is
    // always written down; one project uses one provider per port; and a link closure that could reach both the SDK's library
    // and the port's is an error (one ABI per runtime closure).
    void read_ports() {
        std::map<std::string, PortUse> chosen;
        for (const auto& entry : targets) {
            const auto& target = entry.second;
            if (!target.contains("ports")) continue;
            require(target.at("ports").is_array(), "target 'ports' must be an array");
            std::set<std::string> names;
            for (const auto& item : target.at("ports")) {
                require(item.is_object(), "a port declaration must be an object");
                for (auto it = item.begin(); it != item.end(); ++it)
                    require(it.key() == "name" || it.key() == "provider" || it.key() == "build_key", "unknown port declaration key: " + it.key());
                PortUse use;
                require(item.contains("name") && item.at("name").is_string() && item.contains("provider") && item.at("provider").is_string(),
                        "a port declaration needs a name and a provider");
                use.name = item.at("name");
                use.provider = item.at("provider");
                for (const auto& adapter : port_adapters()) if (adapter.name == use.name) use.adapter = &adapter;
                require(use.adapter, "unknown port: " + use.name);
                require(names.insert(use.name).second, "port declared twice in one target: " + use.name);
                require(use.provider == "sdk" || use.provider == "port", "port provider must be 'sdk' or 'port'");
                if (use.provider == "port") {
                    require(item.contains("build_key") && item.at("build_key").is_string() && hex64(item.at("build_key")),
                            "provider 'port' requires build_key (64 lowercase hex digits)");
                    use.build_key = item.at("build_key");
                } else require(!item.contains("build_key"), "provider 'sdk' takes no build_key");
                auto found = chosen.emplace(use.name, use);
                require(found.second || (found.first->second.provider == use.provider && found.first->second.build_key == use.build_key),
                        "port '" + use.name + "' is declared with different providers or keys; a project uses one provider per dependency");
                target_ports[entry.first].push_back(use);
            }
        }
        for (const auto& entry : targets) {
            std::set<std::string> closure, libraries;
            std::vector<PortUse> ports;
            collect(entry.first, closure, libraries, ports);
            for (const auto& use : ports)
                if (use.provider == "port")
                    require(!libraries.count(use.adapter->sdk_library), "the closure of target '" + entry.first + "' reaches both the SDK's '" +
                            use.adapter->sdk_library + "' and the port '" + use.name + "'; choose one provider");
        }
    }

    void collect(const std::string& name, std::set<std::string>& closure, std::set<std::string>& libraries, std::vector<PortUse>& ports) const {
        if (!closure.insert(name).second) return;
        const auto& target = targets.at(name);
        for (const auto& value : target.value("sdk_libraries", Json::array())) libraries.insert(value.get<std::string>());
        auto declared = target_ports.find(name);
        if (declared != target_ports.end()) ports.insert(ports.end(), declared->second.begin(), declared->second.end());
        for (const auto& value : target.value("dependencies", Json::array())) collect(value.get<std::string>(), closure, libraries, ports);
    }

    // The published, re-verified item for a key; it must have been built for this exact SDK.
    fs::path port_item(const PortUse& use) {
        auto found = port_items.find(use.build_key);
        if (found != port_items.end()) return found->second;
        PortStore store(sdk_store_root().parent_path() / "ports");
        store.verify(use.build_key, toolchain.sdk);
        auto item = store.item_path(use.build_key);
        auto item_manifest = read_json(item / "manifest.json");
        const auto& inputs = item_manifest.at("key_inputs");
        require(inputs.at("recipe").at("name") == use.name, "port item " + use.build_key + " is not a '" + use.name + "' build");
        require(inputs.at("sdk").at("content_sha256") == toolchain.selection.at("sdk_content_sha256"),
                "port item " + use.build_key + " was built for another SDK than the one this project selects");
        require(inputs.at("target") == native_target(), "port item " + use.build_key + " was built for another target");
        return port_items.emplace(use.build_key, item).first->second;
    }

    // One entry per port that uses provider "port", in name order.
    std::vector<PortUse> port_uses() const {
        std::map<std::string, PortUse> distinct;
        for (const auto& entry : target_ports)
            for (const auto& use : entry.second) if (use.provider == "port") distinct.emplace(use.name, use);
        std::vector<PortUse> result;
        for (const auto& entry : distinct) result.push_back(entry.second);
        return result;
    }

    // What `crt.lock` records for a port: the key, the SHA-256 of the item's manifest (which lists every file's hash, so the
    // pin names the exact content, not only the inputs) and the SDK identity it was built for.
    Json pin_of(const PortUse& use) {
        auto directory = port_item(use);
        return {{"name", use.name}, {"build_key", use.build_key}, {"manifest_sha256", file_sha256(directory / "manifest.json")},
                {"sdk_content_sha256", toolchain.selection.at("sdk_content_sha256")}};
    }

    // Optional pins (experimental): a lock without `ports` keeps the earlier behavior; a lock with `ports` must match the
    // project's provider-"port" dependencies exactly, and every item must still be the pinned one.
    void check_pins() {
        const auto lock = read_json(root / "crt.lock");
        if (!lock.contains("ports")) return;
        require(lock.at("ports").is_array(), "crt.lock 'ports' must be an array");
        std::map<std::string, Json> pins;
        for (const auto& pin : lock.at("ports")) {
            require(pin.is_object() && pin.size() == 4, "a crt.lock port pin must be an object with name, build_key, manifest_sha256 and sdk_content_sha256");
            for (const char* field : {"name", "build_key", "manifest_sha256", "sdk_content_sha256"})
                require(pin.contains(field) && pin.at(field).is_string(), std::string("a crt.lock port pin needs a string '") + field + "'");
            require(pins.emplace(pin.at("name").get<std::string>(), pin).second, "crt.lock pins port '" + pin.at("name").get<std::string>() + "' twice");
        }
        auto uses = port_uses();
        std::set<std::string> declared;
        for (const auto& use : uses) {
            declared.insert(use.name);
            auto found = pins.find(use.name);
            require(found != pins.end(), "port '" + use.name + "' uses provider 'port' but crt.lock does not pin it; run `crt-cli port lock`");
            const auto& pin = found->second;
            require(pin.at("build_key") == use.build_key, "crt.lock pins port '" + use.name + "' to key " + pin.at("build_key").get<std::string>() +
                    " but the project declares " + use.build_key);
            auto current = pin_of(use);
            require(current.at("sdk_content_sha256") == pin.at("sdk_content_sha256"), "crt.lock pins port '" + use.name + "' for another SDK than the selected one");
            require(current.at("manifest_sha256") == pin.at("manifest_sha256"), "port item " + use.build_key + " differs from the crt.lock pin (manifest digest)");
        }
        for (const auto& pin : pins)
            require(declared.count(pin.first), "crt.lock pins port '" + pin.first + "' that no target declares with provider 'port'");
        pinned = true;
    }

    void add(const Json& target, bool test) {
        std::string name = target.at("name");
        require(identifier(name) && targets.emplace(name, target).second, "invalid or duplicate target name: " + name);
        require(kind(target) == "executable" || kind(target) == "static-library" || kind(target) == "shared-library", "unsupported target kind");
        require(!test || kind(target) == "executable", "test target must be executable");
        require(linkage(target) == "static" || linkage(target) == "shared", "unsupported runtime linkage");
        require(kind(target) != "shared-library" || linkage(target) == "shared", "shared libraries require shared runtime linkage");
        require(target.at("sources").is_array() && !target.at("sources").empty(), "target requires a source array");
    }

    fs::path output(const std::string& name) const {
        const auto& target = targets.at(name);
        const auto& names = toolchain.contract.at("artifacts");
        std::string file = name;
        if (kind(target) == "executable") file += names.at("executable_suffix").get<std::string>();
        else {
            std::string prefix = kind(target) == "static-library" ? "static_library_" : "shared_library_";
            file = names.at(prefix + "prefix").get<std::string>() + name + names.at(prefix + "suffix").get<std::string>();
        }
        require(fs::path(file).filename() == file, "invalid SDK artifact naming policy");
        require(!fs::is_symlink(root / "out/native" / file), "build output must not be a symlink");
        return inside(root, "out/native/" + file);
    }

    void sdk_libraries(const std::string& target_name, const Json& target, const std::string& selected_linkage, std::vector<std::string>& libraries) {
        std::string selected = target.value("sdk_library_linkage", selected_linkage);
        require(selected == "static" || selected == "shared", "unsupported SDK library linkage");
        // A port provider's library replaces the SDK's: it is named by its item path, ahead of the SDK libraries.
        auto declared = target_ports.find(target_name);
        if (declared != target_ports.end())
            for (const auto& use : declared->second) {
                if (use.provider != "port") continue;
                auto item = port_item(use);
                const auto layout = port_layout(*use.adapter, toolchain.selection.at("target").at("os").get<std::string>());
                auto library = item / (selected == "static" ? layout.static_library : layout.shared_library);
                require(fs::exists(library), "port item lacks " + library.string());
                libraries.push_back(library.string());
                if (selected == "shared") rpaths.insert("-Wl,-rpath," + (item / "lib").string());
            }
        for (const auto& value : target.value("sdk_libraries", Json::array())) {
            std::string name = value;
            require(identifier(name), "invalid SDK library name");
            require(toolchain.contract.at("libraries").contains(name), "the SDK contract declares no library '" + name + "'");
            const auto& variants = toolchain.contract.at("libraries").at(name);
            require(variants.contains(selected), "the SDK contract declares no " + selected + " variant of library '" + name + "' for this target");
            libraries.push_back(inside(toolchain.sdk, variants.at(selected).get<std::string>()).string());
        }
    }

    void dependencies(const Json& target, const std::string& selected_linkage, std::vector<std::string>& libraries, std::set<std::string>& seen) {
        for (const auto& value : target.value("dependencies", Json::array())) {
            std::string name = value;
            if (!seen.insert(name).second) continue;
            require(selected_linkage == "shared" || kind(targets.at(name)) != "shared-library", "transitive shared dependency requires shared runtime linkage");
            libraries.push_back(outputs.at(name).string());
            dependencies(targets.at(name), selected_linkage, libraries, seen);
            sdk_libraries(name, targets.at(name), selected_linkage, libraries);
            seen.erase(name); // Repeat diamond dependencies after each dependent archive.
        }
    }

    struct CompileUnit { fs::path file, object; bool cpp; std::vector<std::string> flags; };
    std::vector<CompileUnit> compile_units(const std::string& name) {
        const auto& target = targets.at(name);
        std::vector<CompileUnit> units;
        std::set<std::string> seen;
        for (const auto& source : target.at("sources")) {
            auto file = inside(root, source.get<std::string>());
            require(fs::is_regular_file(file), "missing source: " + file.string());
            require(seen.insert(file.string()).second, "duplicate source: " + file.string());
            auto extension = file.extension().string();
            bool is_cpp = extension == ".cpp" || extension == ".cc" || extension == ".cxx";
            require(is_cpp || extension == ".c", "unsupported C/C++ source extension");
            auto object = build / (name + "-" + sha256(file.string()).substr(0, 16) + ".o");
            require(!fs::is_symlink(object), "object output must not be a symlink");
            std::vector<std::string> flags{is_cpp ? "-std=c++17" : "-std=c99", "-O1", "-g", "-I" + (build / "generated").string()};
            for (const auto& dir : manifest.value("include_dirs", Json::array())) flags.push_back("-I" + inside(root, dir).string());
            for (const auto& dir : target.value("include_dirs", Json::array())) flags.push_back("-I" + inside(root, dir).string());
            if (target_ports.count(name))
                for (const auto& use : target_ports.at(name))
                    if (use.provider == "port") flags.push_back("-I" + (port_item(use) / use.adapter->include_dir).string());
            // The SDK's consumer options (Windows: -U_WIN32 ... so the curl headers take their POSIX branch) change how libc++
            // sees the target, so they apply only to the translation units that declare they need them, never to <filesystem> users.
            bool wants_options = false;
            for (const auto& listed : target.value("sdk_consumer_option_sources", Json::array())) wants_options |= listed == source;
            for (const auto& option : consumer_options) {
                if (!wants_options) break;
                auto text = option.get<std::string>();
                require(text.rfind("-U", 0) == 0, "unsupported SDK consumer option");
                flags.push_back(text);
            }
            units.push_back({file, object, is_cpp, std::move(flags)});
        }
        return units;
    }

    fs::path build_one(const std::string& name) {
        require(targets.count(name), "unknown target: " + name);
        if (outputs.count(name)) return outputs.at(name);
        require(visiting.insert(name).second, "target dependency cycle: " + name);
        const auto& target = targets.at(name);
        bool uses_cpp = false;
        for (const auto& value : target.value("dependencies", Json::array())) {
            std::string dependency = value;
            build_one(dependency);
            uses_cpp |= cpp.at(dependency);
        }
        auto destination = output(name);
        require(!fs::is_symlink(build / destination.filename()), "build output must not be a symlink");
        std::vector<std::string> objects, libraries;
        for (const auto& unit : compile_units(name)) {
            uses_cpp |= unit.cpp;
            (toolchain.invoke("compile", unit.cpp, {unit.file.string()}, unit.object, unit.flags, {}, commands, mode(target), root) ? executed : reused)++;
            objects.push_back(unit.object.string());
        }
        std::set<std::string> linked;
        rpaths.clear();
        dependencies(target, linkage(target), libraries, linked);
        sdk_libraries(name, target, linkage(target), libraries);
        // The SDK's link recipes have no extra-argument slot; the run-time search path for a shared port library travels in
        // the library list (flags there are part of the command key and are not hashed as files).
        if (kind(target) != "static-library") libraries.insert(libraries.end(), rpaths.begin(), rpaths.end());
        (toolchain.invoke(kind(target) == "static-library" ? "archive" : "link", uses_cpp, objects, destination, {}, libraries, commands, mode(target), root) ? executed : reused)++;
        outputs[name] = destination;
        cpp[name] = uses_cpp;
        visiting.erase(name);
        artifacts[name] = {{"path", destination.string()}, {"kind", kind(target)}, {"runtime_linkage", linkage(target)}, {"sha256", file_sha256(destination)}};
        return destination;
    }
};

Reply create(const std::vector<std::string>& args) {
    require(args.size() >= 2, "usage: new <directory> [--language c|cxx] [--kind executable|static-library|shared-library] [--runtime-linkage static|shared]");
    std::map<std::string, std::string> options;
    for (size_t i = 2; i < args.size(); i += 2) {
        require(i + 1 < args.size() && (args[i] == "--language" || args[i] == "--kind" || args[i] == "--runtime-linkage" ||
                args[i] == "--sdk-profile"), "unsupported/missing new option");
        require(options.emplace(args[i], args[i + 1]).second, "duplicate new option");
    }
    std::string language = options.count("--language") ? options.at("--language") : "cxx";
    const std::string profile = options.count("--sdk-profile") ? options.at("--sdk-profile") : "dev";
    require(profile == "dev" || profile == "full", "unsupported SDK profile: " + profile);
    std::string type = options.count("--kind") ? options.at("--kind") : "executable";
    std::string runtime = options.count("--runtime-linkage") ? options.at("--runtime-linkage") : type == "shared-library" ? "shared" : "static";
    require(language == "c" || language == "cxx", "unsupported language");
    require(type == "executable" || type == "static-library" || type == "shared-library", "unsupported target kind");
    require((runtime == "static" || runtime == "shared") && (type != "shared-library" || runtime == "shared"), "unsupported kind/runtime linkage");
    auto root = fs::absolute(args[1]).lexically_normal();
    auto name = root.filename().string();
    require(identifier(name), "project directory basename must be a package identifier");
    require(!fs::exists(root), "new destination already exists");
    std::string suffix = language == "cxx" ? "cpp" : "c";
    Json sources = Json::array({"src/main/greeting." + suffix});
    if (type == "executable") sources.push_back("src/main/main." + suffix);
    Json target{{"name", name}, {"kind", type}, {"runtime_linkage", runtime}, {"sources", sources}};
    Json test{{"name", "greeting-test"}, {"kind", "executable"}, {"runtime_linkage", runtime}, {"sources", {"src/test/greeting_test." + suffix}}};
    if (type == "executable") test["sources"].push_back("src/main/greeting." + suffix);
    else test["dependencies"] = {name};
    Json manifest{{"manifest_format", 1}, {"package", {{"name", name}, {"version", "0.1.0"}}},
        {"sdk", {{"profile", profile}, {"version", "*"}, {"target", "native"}, {"storage", "shared-immutable"}}},
        {"include_dirs", {"include"}}, {"targets", {target}}, {"tests", {test}}};
    fs::create_directories(root / "src/main"); fs::create_directories(root / "src/test"); fs::create_directories(root / "include");
    write_text(root / "crt.json", manifest.dump(2) + "\n");
    write_text(root / "crt.lock", Json{{"lock_format", 1}, {"state", "unresolved"}}.dump(2) + "\n");
    write_text(root / ".gitignore", "/out/\n/.crt/\n/.sdk.json\n");
    write_text(root / "include/greeting.h", "#pragma once\nconst char* greeting(void);\n");
    write_text(root / ("src/main/greeting." + suffix), "#include <greeting.h>\nconst char* greeting(void) { return \"Hello from CRT\"; }\n");
    if (type == "executable") write_text(root / ("src/main/main." + suffix), "#include <greeting.h>\n#include <stdio.h>\nint main(void) { puts(greeting()); return 0; }\n");
    write_text(root / ("src/test/greeting_test." + suffix), "#include <greeting.h>\n#include <string.h>\nint main(void) { return strcmp(greeting(), \"Hello from CRT\") != 0; }\n");
    return {0, "new", {{"path", root.string()}, {"sdk_acquired", false}}, "created " + root.string()};
}
}

Json inspect_project(const fs::path& root) {
    Json data{{"schema", "crt-cli.project-info"}, {"format", 1}, {"api_version", 1},
              {"state", "incompatible"}, {"project", {{"root", root.string()}}},
              {"lock", nullptr}, {"selection", nullptr}, {"sdk", nullptr},
              {"build_directory", (root / "out" / "native").string()}, {"executable", nullptr},
              {"generated_header", {{"path", (root / "out" / "native" / "generated" / "bootstrap_config.h").string()},
                                    {"exists", fs::is_regular_file(root / "out" / "native" / "generated" / "bootstrap_config.h")}}},
              {"targets", Json::array()}, {"diagnostics", Json::array()}};
    try {
        binding_outputs(root);
        auto manifest = project(root);
        const auto manifest_hash = file_sha256(root / "crt.json");
        data["project"]["package"] = manifest.at("package");
        data["project"]["manifest_format"] = manifest.at("manifest_format");
        data["project"]["manifest_sha256"] = manifest_hash;
        data["project"]["sdk_request"] = manifest.at("sdk");
        std::string lock_hash;
        Json lock;
        if (fs::exists(root / "crt.lock")) {
            lock_hash = file_sha256(root / "crt.lock");
            lock = read_json(root / "crt.lock");
            data["lock"] = {{"path", (root / "crt.lock").string()}, {"sha256", lock_hash},
                            {"lock_format", lock.value("lock_format", Json())}, {"state", lock.value("state", Json())}};
        }
        if ((lock.is_null() || (lock.value("lock_format", 0) == 1 && lock.value("state", "") == "unresolved" && !lock.contains("selection"))) &&
                !fs::exists(root / ".crt/local.json")) {
            data["state"] = "unresolved";
            data["diagnostics"].push_back({{"code", "project_unresolved"},
                {"message", "configure or first-build this project with an installed SDK and declared LLVM tools"}});
            return data;
        }
        auto tools = Toolchain::load(root);
        match_request(manifest, tools);
        Builder builder(root, manifest, tools);
        data["build_directory"] = builder.build.string();
        data["generated_header"]["path"] = (builder.build / "generated" / "bootstrap_config.h").string();
        builder.check_pins();
        Json entries = Json::array();
        std::set<std::string> active, complete;
        std::function<void(const std::string&)> plan = [&](const std::string& name) {
            if (complete.count(name)) return;
            require(active.insert(name).second, "target dependency cycle: " + name);
            const auto& target = builder.targets.at(name);
            for (const auto& dependency : target.value("dependencies", Json::array())) plan(dependency.get<std::string>());
            std::vector<std::string> libraries;
            builder.sdk_libraries(name, target, linkage(target), libraries);
            for (const auto& unit : builder.compile_units(name))
                entries.push_back({{"directory", root.string()}, {"file", unit.file.string()},
                    {"output", unit.object.string()}, {"arguments", tools.arguments("compile", unit.cpp,
                        {unit.file.string()}, unit.object, unit.flags, {}, mode(target))}});
            auto output = builder.output(name);
            data["targets"].push_back({{"name", name}, {"kind", kind(target)}, {"runtime_linkage", linkage(target)},
                {"path", output.string()}, {"exists", fs::is_regular_file(output)}});
            active.erase(name);
            complete.insert(name);
        };
        for (const auto& target : builder.targets) plan(target.first);
        auto list = manifest.contains("targets") ? manifest.at("targets") : Json::array({manifest.at("application")});
        for (const auto& target : list)
            if (kind(target) == "executable") { data["executable"] = builder.output(target.at("name")).string(); break; }
        require(file_sha256(root / "crt.json") == manifest_hash && file_sha256(root / "crt.lock") == lock_hash,
                "project manifest/lock changed during inspection; retry the query");
        data["selection"] = tools.selection;
        data["sdk"] = {{"root", tools.sdk.string()}, {"contract_path", tools.contract_path.string()},
                       {"profile", tools.selection.at("profile")}, {"target", tools.selection.at("target")}};
        data["tools"] = {{"cc", tools.cc.string()}, {"cxx", tools.cxx.string()}, {"linker", tools.linker.string()},
                         {"ar", tools.archiver.string()}, {"resource", tools.resource.string()}};
        data["compile_commands"] = std::move(entries);
        data["state"] = "ready";
    } catch (const std::exception& error) {
        data["diagnostics"].push_back({{"code", "project_incompatible"}, {"message", error.what()}});
    }
    return data;
}

Reply environment_report(const std::vector<std::string>& args) {
    for (size_t i = 1; i + 1 < args.size(); ++i)
        if (args[i] == "--profile" && args[i + 1] == "port-build") return host_environment(args);
    std::map<std::string, std::string> options;
    for (size_t i = 1; i < args.size(); i += 2) {
        require(i + 1 < args.size() && (args[i] == "--profile" || args[i] == "--project"), "unsupported/missing env option");
        require(options.emplace(args[i], args[i + 1]).second, "duplicate env option");
    }
    require(options.count("--profile"), "env requires --profile control|app-build|app-run");
    const auto& profile = options.at("--profile");
    require(profile == "control" || profile == "app-build" || profile == "app-run", "unsupported environment profile");
    Json data{{"environment_format", 0}, {"profile", profile}, {"build_host", native_target()}, {"scope", "child-process"}};
    std::vector<std::string> runtime;
    if (profile == "control") {
        require(!options.count("--project"), "control does not accept --project");
    } else {
        auto root = fs::canonical(options.count("--project") ? fs::path(options.at("--project")) : fs::current_path());
        auto manifest = project(root);
        auto toolchain = Toolchain::load(root);
        match_request(manifest, toolchain);
        data["project"] = root.string();
        data["selection"] = toolchain.selection;
        if (profile == "app-build") data["executables"] = {{"cc", toolchain.cc.string()}, {"cxx", toolchain.cxx.string()},
                                                         {"linker", toolchain.linker.string()}, {"ar", toolchain.archiver.string()}};
        else runtime = {(toolchain.sdk / "bin").string(), (toolchain.sdk / "lib").string()};
    }
    auto environment = child_environment(profile == "app-build", runtime);
    data["fixed"] = environment.fixed;
    data["inherited_names"] = environment.inherited_names;
    data["other_inheritance"] = "none";
    return {0, "env", data, data.dump(2)};
}

Reply project_doctor(const fs::path& path) {
    const auto root = fs::canonical(path);
    binding_outputs(root);
    if (fs::is_regular_file(root / "crt.lock") && first_build_binding(root, read_json(root / "crt.lock"))) {
        const auto manifest = project(root);
        auto options = configure_inputs(root, {});
        require_first_build_tools(options);
        require(!options.count("--sdk-source"), "first build requests HTTPS SDK acquisition; run `crt-cli build` explicitly with this .sdk.json, or run `crt-cli sdk acquire --source <pinned-source.json>` and select the installed SDK in .sdk.json");
        select_installed_sdk(options, manifest);
        const auto toolchain = Toolchain::configure(options);
        match_request(manifest, toolchain);
        Json data{{"scope", "project"}, {"project", root.string()}, {"build_host", native_target()}, {"selection", toolchain.selection},
                  {"checks", {{"first_build_inputs", "pass"}, {"manifest_sdk_tool_binding", "not_bound"}, {"compile_link_run", "not_run"}}},
                  {"next_step", "Run `crt-cli build` with this project to create its binding."}};
        return {0, "doctor", data, data.dump(2)};
    }
    auto result = environment_report({"env", "--profile", "app-build", "--project", root.string()});
    result.command = "doctor";
    result.data["scope"] = "project";
    result.data["checks"] = {{"manifest_sdk_tool_binding", "pass"}, {"compile_link_run", "not_run"}};
    result.message = result.data.dump(2);
    return result;
}

Reply port_lock(const std::vector<std::string>& args) {
    require(args.size() == 2 || (args.size() == 4 && args[2] == "--project"), "usage: port lock [--project <dir>]");
    auto root = fs::canonical(args.size() == 4 ? fs::path(args[3]) : fs::current_path());
    auto manifest = project(root);
    binding_outputs(root);
    auto toolchain = Toolchain::load(root);
    match_request(manifest, toolchain);
    Builder builder(root, manifest, toolchain);
    Json pins = Json::array();
    for (const auto& use : builder.port_uses()) pins.push_back(builder.pin_of(use));
    auto original = read_text(root / "crt.lock");
    auto lock = Json::parse(original);
    if (pins.empty()) lock.erase("ports"); else lock["ports"] = pins;
    const auto pending = root / ("crt.lock.tmp-" + std::to_string(getpid()));
    write_text(pending, lock.dump(2) + "\n");
    if (read_text(root / "crt.lock") != original) { std::error_code ignored; fs::remove(pending, ignored); throw Error("crt.lock changed while pinning; run again"); }
    fs::rename(pending, root / "crt.lock");
    return {0, "port", {{"pins", pins}}, pins.empty() ? "no provider 'port' dependency; crt.lock carries no port pins"
                                                      : "pinned " + std::to_string(pins.size()) + " port(s) in crt.lock"};
}

Reply workflow(const std::vector<std::string>& args) {
    require(!args.empty(), "missing workflow command");
    if (args[0] == "new") return create(args);
    require(args[0] == "configure" || args[0] == "build" || args[0] == "test" || args[0] == "run", "unsupported command or arguments");
    fs::path root = fs::current_path();
    std::map<std::string, std::string> options;
    const std::set<std::string> configure_options{"--sdk", "--sdk-root", "--sdk-id", "--sdk-source", "--os-sdk", "--sdk-contract", "--contract-sha256", "--cc", "--cxx", "--linker", "--ar", "--allow-dirty-sdk", "--sdk-config"};
    for (size_t i = 1; i < args.size(); i += 2) {
        require(i + 1 < args.size() && (args[i] == "--project" || (args[0] != "configure" && args[i] == "--target") ||
            ((args[0] == "configure" || args[0] == "build") && configure_options.count(args[i]))), "unsupported/missing workflow option");
        require(options.emplace(args[i], args[i + 1]).second, "duplicate workflow option");
    }
    if (options.count("--project")) root = options.at("--project");
    root = fs::canonical(root);
    auto manifest = project(root);
    bool first_build = false;
    std::string original_lock;
    if (args[0] == "build") {
        binding_outputs(root);
        original_lock = read_text(root / "crt.lock");
        const auto lock = read_json(root / "crt.lock");
        first_build = first_build_binding(root, lock);
        if (!first_build)
            for (const auto& option : options)
                require(!configure_options.count(option.first), "build cannot replace an existing or incomplete binding; use configure explicitly");
    }
    std::map<std::string, std::string> requested;
    if (args[0] == "configure" || first_build) {
        requested = configure_inputs(root, options);
        if (first_build) require_first_build_tools(requested);
        if (requested.count("--sdk-source")) {
            for (auto selector : {"--sdk", "--sdk-root", "--sdk-id", "--sdk-contract", "--contract-sha256"})
                require(!requested.count(selector), "--sdk-source cannot be combined with another SDK/provider selection");
            for (auto role : {"--cc", "--cxx", "--linker", "--ar"}) {
                require(requested.count(role), std::string("SDK acquisition requires explicit ") + role);
                native_executable(requested.at(role));
            }
            auto acquired = acquire_sdk(requested.at("--sdk-source"), sdk_store_root(),
                                        manifest.at("sdk").at("version"), manifest.at("sdk").at("profile"));
            requested.erase("--sdk-source");
            requested["--sdk"] = acquired.at("identity").at("directory");
        }
        select_installed_sdk(requested, manifest);
    }
    bool explicit_selection = !requested.empty();
    auto toolchain = explicit_selection ? Toolchain::configure(requested) : Toolchain::load(root);
    match_request(manifest, toolchain);
    Builder builder(root, manifest, toolchain);
    if (args[0] == "configure") {
        binding_outputs(root);
        fs::create_directories(inside(root, ".crt"));
        auto new_lock = binding_lock(toolchain);
        Json data{{"selection", toolchain.selection}, {"promotion", "none"}};
        // Port pins belong to one SDK identity: they survive a configure that selects the same SDK and are dropped, visibly,
        // when it selects another (the items were built for the old one).
        if (fs::exists(root / "crt.lock")) {
            auto old_lock = read_json(root / "crt.lock");
            if (old_lock.contains("ports") && old_lock.at("ports").is_array() && !old_lock.at("ports").empty()) {
                bool same = true;
                for (const auto& pin : old_lock.at("ports")) same = same && pin.value("sdk_content_sha256", "") == toolchain.selection.at("sdk_content_sha256");
                if (same) { new_lock["ports"] = old_lock.at("ports"); data["port_pins"] = "kept"; }
                else data["port_pins"] = "dropped: pinned for another SDK; run `crt-cli port lock` after rebuilding the ports";
            }
        }
        write_text(inside(root, ".crt/local.json"), toolchain.local.dump(2) + "\n");
        write_text(inside(root, "crt.lock"), new_lock.dump(2) + "\n");
        return {0, "configure", data, "configured local SDK experiment"};
    }
    builder.check_pins();
    auto build = builder.build;
    require(!fs::is_symlink(root / "out") && !fs::is_symlink(root / "out/native") && !fs::is_symlink(build / "generated") &&
            !fs::is_symlink(build / "generated/bootstrap_config.h") && !fs::is_symlink(build / "last-build.json"), "build outputs must not be symlinks");
    fs::create_directories(build / "generated");
    auto selection = toolchain.selection;
    write_text(build / "generated/bootstrap_config.h", "#pragma once\n#define CRT_CLI_VERSION " + Json(cli_version).dump() +
               "\n#define CRT_CLI_TARGET_OS " + selection.at("target").at("os").dump() +
               "\n#define CRT_CLI_TARGET_ARCH " + selection.at("target").at("arch").dump() +
               "\n#define CRT_CLI_SDK_VERSION " + selection.at("version").dump() +
               "\n#define CRT_CLI_SDK_COMMIT " + selection.at("producer_source_commit").dump() +
               "\n#define CRT_CLI_SDK_CONTENT " + selection.at("sdk_content_sha256").dump() + "\n");
    auto list = manifest.contains("targets") ? manifest.at("targets") : Json::array({manifest.at("application")});
    std::string primary;
    for (const auto& target : list) if (kind(target) == "executable" && primary.empty()) primary = target.at("name");
    std::string chosen = options.count("--target") ? options.at("--target") : primary;
    if (args[0] == "run") require(!chosen.empty() && builder.targets.count(chosen) && kind(builder.targets.at(chosen)) == "executable", "run requires an executable target");
    if (args[0] == "run" || (args[0] == "build" && options.count("--target"))) builder.build_one(chosen);
    else for (const auto& target : list) builder.build_one(target.at("name"));
    Json outcomes = Json::array(); int code = 0;
    // The SDK's runtime images (Windows DLLs live in bin/ and lib/) for programs linked against its shared runtime.
    // A port item's own shared libraries come first: the Windows loader has no run path, so the item's lib/ must precede the
    // SDK's (whose lib/ may ship another libz) for a consumer that links the item's DLL.
    std::vector<std::string> runtime_path;
    for (const auto& item : builder.port_items) runtime_path.push_back((item.second / "lib").string());
    runtime_path.push_back((toolchain.sdk / "bin").string());
    runtime_path.push_back((toolchain.sdk / "lib").string());
    if (args[0] == "test") {
        require(manifest.contains("tests") && !manifest.at("tests").empty(), "project declares no tests");
        for (const auto& target : manifest.at("tests")) {
            if (options.count("--target") && target.at("name") != chosen) continue;
            auto test = builder.build_one(target.at("name"));
            unsigned timeout = target.value("timeout_seconds", 180u);
            require(timeout >= 1 && timeout <= 3600, "test timeout_seconds must be between 1 and 3600");
            auto child = execute({test.string(), primary.empty() ? "" : builder.output(primary).string(), root.string()}, timeout, true, false, runtime_path);
            outcomes.push_back({{"name", target.at("name")}, {"exit_code", child.exit_code}, {"timed_out", child.timed_out}, {"stdout_truncated", child.output_truncated}});
            if (child.exit_code) code = 1;
        }
        require(!outcomes.empty(), "unknown test target");
    } else if (args[0] == "run") {
        auto child = execute({builder.output(chosen).string()}, 180, true, false, runtime_path);
        outcomes.push_back({{"exit_code", child.exit_code}, {"timed_out", child.timed_out}, {"stdout_truncated", child.output_truncated}});
        code = child.exit_code ? 1 : 0;
    }
    Json ports = Json::array();
    {
        std::set<std::string> seen;
        for (const auto& entry : builder.target_ports)
            for (const auto& use : entry.second)
                if (seen.insert(use.name).second) {
                    Json item{{"name", use.name}, {"provider", use.provider}};
                    if (use.provider == "port") { item["build_key"] = use.build_key; item["pinned"] = builder.pinned; if (builder.port_items.count(use.build_key)) item["path"] = builder.port_items.at(use.build_key).string(); }
                    ports.push_back(item);
                }
    }
    Json receipt{{"selection", selection}, {"ports", ports}, {"commands", builder.commands}, {"cache", {{"executed", builder.executed}, {"reused", builder.reused}}}, {"outcomes", outcomes}, {"artifacts", builder.artifacts}};
    if (!primary.empty() && builder.outputs.count(primary)) {
        receipt["executable"] = builder.output(primary).string();
        receipt["executable_sha256"] = file_sha256(builder.output(primary));
    }
    write_text(build / "last-build.json", receipt.dump(2, ' ', false, Json::error_handler_t::replace) + "\n");
    if (first_build && code == 0) bind_first_build(root, original_lock, toolchain);
    return {code, args[0], receipt, code ? "child workflow failed" : args[0] + " completed"};
}
}
