// Port audit, build key and store (D3 step 4). The ELF and audit cases mutate a real SDK shared object; the end-to-end part
// builds the reviewed zlib recipe with the step 3 executor and publishes it. Inputs are machine-local, named in the
// environment (the same ones as port-build-test), and the test reports "skipped" without them:
//   CRT_CLI_TEST_PORT_PROJECT, CRT_CLI_TEST_PORT_HOST_TOOLS, CRT_CLI_TEST_PORT_HOST_TOOLS_SHA256, CRT_CLI_TEST_PORT_ARCHIVE
#include <crtcli/archive.h>
#include <crtcli/port_store.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <spawn.h>
#include <sys/wait.h>
#include <unistd.h>
using namespace crtcli;
namespace {
size_t checks = 0;
constexpr int already_published_exit = 3;
std::string zlib_version;   // from the SDK's recipe; the shared object's file and DLL names carry it
void check(bool condition, const std::string& message) { require(condition, "test failed: " + message); ++checks; }
std::string getenv_or_empty(const char* name) { const char* v = std::getenv(name); return v ? v : ""; }
std::string error_of(const std::function<void()>& action) { try { action(); } catch (const Error& e) { return e.what(); } return {}; }

bool has_rule(const PortAudit& audit, const std::string& rule) {
    for (const auto& finding : audit.findings) if (finding.rule == rule) return true;
    return false;
}

const std::string host_os = native_target().at("os").get<std::string>();
const bool darwin = host_os == "macos";
const bool windows = host_os == "windows";

PortAuditRequest audit_of(const fs::path& root, const fs::path& sdk, std::vector<std::string> forbidden = {}) {
    PortAdapter adapter;
    if (darwin) {
        adapter.layouts["macos"] = {{"lib/libz.1.dylib"}, {"@rpath/libz.1.dylib"}, "lib/libz.a", "lib/libz.dylib"};
    } else if (windows) {
        adapter.layouts["windows"] = {{"lib/libz.so.1"}, {"libz.so." + zlib_version}, "lib/libz.a", "lib/libz.so"};
    } else {
        adapter.expected_files = {"lib/libz.so.1"};
        adapter.expected_sonames = {"libz.so.1"};
    }
    return {root, root, sdk, adapter, std::move(forbidden), {}, native_target().at("arch").get<std::string>(), host_os};
}

// A one-library item: the SDK's own libz with the alias layout the zlib install has.
void make_item(const fs::path& item, const fs::path& library) {
    fs::create_directories(item / "lib");
    if (darwin) {
        fs::copy_file(library, item / ("lib/libz." + zlib_version + ".dylib"));
        fs::create_symlink("libz." + zlib_version + ".dylib", item / "lib/libz.1.dylib");
        fs::create_symlink("libz.1.dylib", item / "lib/libz.dylib");
        return;
    }
    fs::copy_file(library, item / ("lib/libz.so." + zlib_version));
    fs::create_symlink("libz.so." + zlib_version, item / "lib/libz.so.1");
    fs::create_symlink("libz.so.1", item / "lib/libz.so");
}

void patch_bytes(const fs::path& file, size_t offset, const std::string& replacement) {
    auto data = read_text(file);
    data.replace(offset, replacement.size(), replacement);
    write_text(file, data);
}
}  // namespace

int main(int argc, char** argv) {
    const auto project = getenv_or_empty("CRT_CLI_TEST_PORT_PROJECT"), bundle = getenv_or_empty("CRT_CLI_TEST_PORT_HOST_TOOLS"),
               pin = getenv_or_empty("CRT_CLI_TEST_PORT_HOST_TOOLS_SHA256"), archive = getenv_or_empty("CRT_CLI_TEST_PORT_ARCHIVE");
    if (project.empty() || bundle.empty() || pin.empty() || archive.empty()) {
        std::printf("port-store-test: skipped (CRT_CLI_TEST_PORT_* not set)\n");
        return 0;
    }
    auto toolchain = Toolchain::load(project);
    auto recipe = parse_port_recipe(read_text(toolchain.sdk / "porting/recipes/zlib.json"), host_os);
    zlib_version = recipe.version;
    auto tools = HostTools::load(bundle, pin);
    if (argc == 3 && std::string(argv[1]) == "--publish-worker") {
        try {
            const fs::path fixture = argv[2];
            const auto data = read_json(fixture);
            PortStore store(fixture.parent_path() / "concurrent" / "ports");
            store.lock_wait_seconds = 120;
            PortBuildRequest request;
            request.recipe = recipe;
            request.toolchain = &toolchain;
            request.tools = &tools;
            PortBuildResult build{data.at("prefix").get<std::string>(), data.at("logs").get<std::string>(), data.at("record")};
            return store.publish(request, build, data.at("inputs")).already_published ? already_published_exit : 0;
        } catch (const std::exception& error) {
            std::fprintf(stderr, "concurrent port publication failed: %s\n", error.what());
            return 1;
        }
    }
    require(argc == 1, "unexpected port-store-test arguments");
    const char* temporary = std::getenv("TMPDIR") ? std::getenv("TMPDIR") : "/tmp";
    std::string pattern = std::string(temporary) + "/crt-port-store-XXXXXX";
    std::vector<char> buffer(pattern.begin(), pattern.end());
    buffer.push_back('\0');
    require(mkdtemp(buffer.data()) != nullptr, "cannot create a scratch directory");
    fs::path scratch = buffer.data();
    auto library = toolchain.sdk / (darwin ? "lib/libz." + zlib_version + ".dylib" : "lib/libz.so." + zlib_version);
    check(fs::is_regular_file(library), "the SDK ships its libz shared object (the audit fixture)");
    const std::string main_library = darwin ? "lib/libz." + zlib_version + ".dylib" : "lib/libz.so." + zlib_version;
    const std::string alias_name = darwin ? "lib/libz.1.dylib" : "lib/libz.so.1", link_name = darwin ? "lib/libz.dylib" : "lib/libz.so";

    if (!darwin && !windows) {
    // ---- ELF reader --------------------------------------------------------------------------------------------------
    {
        write_text(scratch / "text.txt", "not an ELF\n");
        check(!read_elf_dynamic(scratch / "text.txt").has_value(), "a text file is not ELF");
        auto info = read_elf_dynamic(library);
        check(info && info->kind == "shared" && info->soname == "libz.so.1", "the SDK libz is a shared object with SONAME libz.so.1");
        check(info && std::find(info->needed.begin(), info->needed.end(), "libc.so") != info->needed.end(), "its DT_NEEDED names the CRT libc (libc.so, not libc.so.6)");
        check(info && info->runpath == std::vector<std::string>{"$ORIGIN"}, "its runpath is $ORIGIN");
        check(info && info->machine == (native_target().at("arch") == "x86_64" ? 62u : 183u), "its machine is the target's");

        auto data = read_text(library);
        auto broken = [&](const std::string& name, const std::function<void(std::string&)>& mutate) {
            auto copy = data;
            mutate(copy);
            auto file = scratch / name;
            write_text(file, copy);
            return error_of([&] { read_elf_dynamic(file); });
        };
        check(!broken("short.so", [](std::string& d) { d.resize(100); }).empty(), "a truncated header is refused");
        check(!broken("half.so", [](std::string& d) { d.resize(d.size() / 4); }).empty(), "a file cut inside its dynamic section is refused");
        check(broken("class.so", [](std::string& d) { d[4] = 1; }).find("64-bit") != std::string::npos, "32-bit ELF is refused");
        check(broken("endian.so", [](std::string& d) { d[5] = 2; }).find("little-endian") != std::string::npos, "big-endian ELF is refused");
        check(broken("type.so", [](std::string& d) { d[16] = 4; }).find("unsupported ELF type") != std::string::npos, "a core file is refused");
        // Point the program header table past the end of the file.
        check(!broken("phoff.so", [](std::string& d) { for (int i = 0; i < 8; ++i) d[32 + i] = static_cast<char>(i == 7 ? 0x7f : 0xff); }).empty(), "a program header table outside the file is refused");
    }

    // ---- audit rules -------------------------------------------------------------------------------------------------
    {
        auto item = scratch / "item";
        make_item(item, library);
        auto clean = audit_port_item(audit_of(item, toolchain.sdk));
        check(clean.findings.empty(), "a library with the zlib alias layout and the SDK's DT_NEEDED passes" + (clean.findings.empty() ? std::string() : " (" + clean.findings[0].rule + ": " + clean.findings[0].detail + ")"));
        check(clean.libraries.size() == 1 && clean.libraries[0].at("soname") == "libz.so.1", "the audit lists the library");

        auto fresh = [&](const std::string& name) { auto d = scratch / name; make_item(d, library); return d; };
        {
            auto d = fresh("absolute");
            fs::create_symlink("/etc/passwd", d / "lib/abs");
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-absolute"), "an absolute symlink is a finding");
        }
        {
            auto d = fresh("escape");
            fs::create_symlink("../../../etc/passwd", d / "lib/out");
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-escapes"), "a symlink out of the item is a finding");
        }
        {
            auto d = fresh("dangling");
            fs::create_symlink("nothing.so", d / "lib/dangling");
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-dangling"), "a dangling symlink is a finding");
        }
        {
            auto d = fresh("noalias");
            fs::remove(d / "lib/libz.so.1");
            fs::remove(d / "lib/libz.so");
            auto audit = audit_port_item(audit_of(d, toolchain.sdk));
            check(has_rule(audit, "soname-alias") && has_rule(audit, "expected-file"), "a shared object without its SONAME file is a finding");
        }
        {
            auto d = fresh("missing");
            fs::remove_all(d / "lib");
            fs::create_directory(d / "lib");
            auto audit = audit_port_item(audit_of(d, toolchain.sdk));
            check(has_rule(audit, "expected-soname") && has_rule(audit, "expected-file"), "an install without the expected library is a finding");
        }
        {
            auto d = fresh("leak");
            write_text(d / "lib/note.txt", "built in /home/someone/job/prefix\n");
            auto audit = audit_port_item(audit_of(d, toolchain.sdk, {"/home/someone/job"}));
            check(has_rule(audit, "host-path-reference"), "a file naming the build job is a finding");
            check(!has_rule(audit_port_item(audit_of(d, toolchain.sdk, {"/elsewhere"})), "host-path-reference"), "...and only then");
        }
        {
            auto d = fresh("setuid");
            fs::permissions(d / ("lib/libz.so." + zlib_version), fs::perms::set_uid, fs::perm_options::add);
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "special-mode"), "a setuid file is a finding");
        }
        {
            auto d = fresh("runpath");
            auto data = read_text(d / ("lib/libz.so." + zlib_version));
            auto at = data.find("$ORIGIN");
            check(at != std::string::npos, "the fixture carries a $ORIGIN runpath string");
            patch_bytes(d / ("lib/libz.so." + zlib_version), at, "/tmp/xx");
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "runpath"), "an absolute runpath outside the item and the SDK is a finding");
            patch_bytes(d / ("lib/libz.so." + zlib_version), at, "$ORIGIN");
            check(!has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "runpath"), "$ORIGIN inside the item is accepted");
        }
        {
            auto d = fresh("needed");
            auto data = read_text(d / ("lib/libz.so." + zlib_version));
            auto at = data.find("libdl.so");
            check(at != std::string::npos, "the fixture names libdl.so");
            patch_bytes(d / ("lib/libz.so." + zlib_version), at, "libXY.so");
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "needed-not-in-sdk"), "a DT_NEEDED that neither the SDK nor the item provides is a finding");
        }
        {
            auto d = fresh("machine");
            patch_bytes(d / ("lib/libz.so." + zlib_version), 18, std::string("\x28\x00", 2));   // EM_ARM
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "machine"), "a binary for another machine is a finding");
        }
        {
            auto d = fresh("broken");
            patch_bytes(d / ("lib/libz.so." + zlib_version), 4, std::string("\x01", 1));
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "elf-unreadable"), "an ELF the reader cannot account for fails the audit instead of being skipped");
        }
        if (fs::exists("/bin/ls") && read_elf_dynamic("/bin/ls") && !read_elf_dynamic("/bin/ls")->needed.empty()) {
            auto d = fresh("host");
            fs::copy_file("/bin/ls", d / "lib/hostbin");
            check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "needed-not-in-sdk"), "a host binary linked against the host libc is a finding");
        }
        {
            auto d = fresh("skip");
            fs::create_directories(d / "evidence/logs");
            write_text(d / "evidence/logs/1.log", "/home/someone/job\n");
            write_text(d / "manifest.json", "{}\n");
            PortAuditRequest request = audit_of(d, toolchain.sdk, {"/home/someone/job"});
            request.skip_top_level = {"evidence", "manifest.json"};
            check(audit_port_item(request).findings.empty(), "skipped top-level names (evidence, manifest) are outside the audit");
        }
    }

    }

    if (darwin) {
        // ---- Mach-O reader -----------------------------------------------------------------------------------------------
        {
            write_text(scratch / "text.txt", "not a Mach-O\n");
            check(!read_macho_image(scratch / "text.txt").has_value(), "a text file is not Mach-O");
            auto info = read_macho_image(library);
            check(info && info->kind == "shared" && info->install_name == "@rpath/libz.1.dylib", "the SDK libz is a dylib with install name @rpath/libz.1.dylib");
            check(info && std::find(info->needed.begin(), info->needed.end(), "@rpath/libc.dylib") != info->needed.end() &&
                  std::find(info->needed.begin(), info->needed.end(), "/usr/lib/libSystem.B.dylib") != info->needed.end(), "it depends on the CRT libc and on libSystem");
            check(info && info->rpaths == std::vector<std::string>{"@loader_path"}, "its run-path is @loader_path");
            check(info && info->cpu_type == (native_target().at("arch") == "x86_64" ? 0x01000007u : 0x0100000cu), "its cputype is the target's");

            auto data = read_text(library);
            auto broken = [&](const std::string& name, const std::function<void(std::string&)>& mutate) {
                auto copy = data;
                mutate(copy);
                auto file = scratch / name;
                write_text(file, copy);
                return error_of([&] { read_macho_image(file); });
            };
            auto put32 = [](std::string& d, size_t at, uint32_t v) { for (int i = 0; i < 4; ++i) d[at + i] = static_cast<char>((v >> (8 * i)) & 0xff); };
            check(!broken("short.dylib", [](std::string& d) { d.resize(20); }).empty(), "a truncated header is refused");
            check(!broken("half.dylib", [](std::string& d) { d.resize(200); }).empty(), "a file cut inside its load commands is refused");
            check(broken("thirtytwo.dylib", [&](std::string& d) { put32(d, 0, 0xfeedface); }).find("64-bit") != std::string::npos, "32-bit Mach-O is refused");
            check(broken("bigendian.dylib", [&](std::string& d) { put32(d, 0, 0xcffaedfe); }).find("little-endian") != std::string::npos, "big-endian Mach-O is refused");
            check(broken("fat.dylib", [&](std::string& d) { put32(d, 0, 0xbebafeca); }).find("universal") != std::string::npos, "a universal (fat) file is refused");
            check(broken("core.dylib", [&](std::string& d) { put32(d, 12, 4); }).find("unsupported Mach-O file type") != std::string::npos, "a core file is refused");
            check(broken("ncmds.dylib", [&](std::string& d) { put32(d, 16, 0x7fffffff); }).find("more load commands") != std::string::npos, "more load commands than fit is refused");
            check(!broken("short-string-command.dylib", [&](std::string& d) {
                put32(d, 32, 0xd); put32(d, 36, 8);
            }).empty(), "a dylib string command shorter than its header is refused");
            check(!broken("metadata-string.dylib", [&](std::string& d) {
                put32(d, 32, 0xd); put32(d, 40, 12);
            }).empty(), "a dylib name cannot point into its version metadata");
            check(broken("cmdsize.dylib", [&](std::string& d) { put32(d, 36, 0); }).find("impossible size") != std::string::npos ||
                  !broken("cmdsize2.dylib", [&](std::string& d) { put32(d, 36, 0); }).empty(), "a load command with size zero is refused");
            // The first LC_ID_DYLIB/LC_LOAD_DYLIB-style command's name offset is moved past its own size.
            check(!broken("nameoff.dylib", [&](std::string& d) {
                      for (uint32_t offset = 32, i = 0; i < 64 && offset + 8 <= d.size(); ++i) {
                          uint32_t command = 0, size = 0;
                          for (int b = 3; b >= 0; --b) { command = (command << 8) | static_cast<unsigned char>(d[offset + b]); size = (size << 8) | static_cast<unsigned char>(d[offset + 4 + b]); }
                          if (command == 0xd || command == 0xc) { put32(d, offset + 8, size + 8); return; }
                          offset += size;
                      }
                  }).empty(), "a load command naming a string outside itself is refused");
        }

        // ---- audit rules -------------------------------------------------------------------------------------------------
        {
            auto item = scratch / "item";
            make_item(item, library);
            auto clean = audit_port_item(audit_of(item, toolchain.sdk));
            check(clean.findings.empty(), "a dylib with the zlib alias layout and the SDK's dependencies passes" + (clean.findings.empty() ? std::string() : " (" + clean.findings[0].rule + ": " + clean.findings[0].detail + ")"));
            check(clean.libraries.size() == 1 && clean.libraries[0].at("install_name") == "@rpath/libz.1.dylib", "the audit lists the library");

            auto fresh = [&](const std::string& name) { auto d = scratch / name; make_item(d, library); return d; };
            auto replace_in = [&](const fs::path& d, const std::string& from, const std::string& to) {
                auto text = read_text(d / ("lib/libz." + zlib_version + ".dylib"));
                auto at = text.find(from);
                check(at != std::string::npos && from.size() == to.size(), "the fixture carries " + from);
                patch_bytes(d / ("lib/libz." + zlib_version + ".dylib"), at, to);
            };
            { auto d = fresh("absolute"); fs::create_symlink("/etc/passwd", d / "lib/abs"); check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-absolute"), "an absolute symlink is a finding"); }
            { auto d = fresh("escape"); fs::create_symlink("../../../etc/passwd", d / "lib/out"); check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-escapes"), "a symlink out of the item is a finding"); }
            { auto d = fresh("dangling"); fs::create_symlink("nothing.dylib", d / "lib/dangling"); check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-dangling"), "a dangling symlink is a finding"); }
            {
                auto d = fresh("noalias");
                fs::remove(d / "lib/libz.1.dylib");
                fs::remove(d / "lib/libz.dylib");
                auto audit = audit_port_item(audit_of(d, toolchain.sdk));
                check(has_rule(audit, "install-name-alias") && has_rule(audit, "expected-file"), "a dylib without the file its install name points to is a finding");
            }
            { auto d = fresh("missing"); fs::remove_all(d / "lib"); fs::create_directory(d / "lib");
              auto audit = audit_port_item(audit_of(d, toolchain.sdk));
              check(has_rule(audit, "expected-soname") && has_rule(audit, "expected-file"), "an install without the expected library is a finding"); }
            {
                auto d = fresh("leak");
                write_text(d / "lib/note.txt", "built in /home/someone/job/prefix\n");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk, {"/home/someone/job"})), "host-path-reference"), "a file naming the build job is a finding");
                check(!has_rule(audit_port_item(audit_of(d, toolchain.sdk, {"/elsewhere"})), "host-path-reference"), "...and only then");
            }
            {
                // Seatbelt may strip/refuse a new setuid bit. A replay can supply a pre-created data-only item; the
                // test still requires the real mode bit and the audit finding, never a skipped assertion.
                const char* fixture = std::getenv("CRT_CLI_TEST_PORT_SETUID_ITEM");
                auto d = fixture ? fs::path(fixture) : fresh("setuid");
                if (!fixture) fs::permissions(d / ("lib/libz." + zlib_version + ".dylib"), fs::perms::set_uid, fs::perm_options::add);
                check((fs::status(d / ("lib/libz." + zlib_version + ".dylib")).permissions() & fs::perms::set_uid) != fs::perms::none,
                      "the negative fixture really has a setuid mode bit");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "special-mode"), "a setuid file is a finding");
            }
            {
                // The install name of zlib's own Darwin configure is the absolute install directory: not relocatable.
                auto d = fresh("installname");
                replace_in(d, "@rpath/libz.1.dylib", "/lib/xxxxxxxxxx.dyl");
                auto audit = audit_port_item(audit_of(d, toolchain.sdk));
                check(has_rule(audit, "install-name") && has_rule(audit, "expected-soname"), "an absolute install name is a finding");
            }
            {
                auto d = fresh("rpath");
                replace_in(d, "@loader_path", "/tmp/xxxxxxx");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "runpath"), "an absolute LC_RPATH outside the item and the SDK is a finding");
                replace_in(d, "/tmp/xxxxxxx", "@loader_path");
                check(!has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "runpath"), "@loader_path inside the item is accepted");
                replace_in(d, "@loader_path", "relative_xxx");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "runpath"), "a relative LC_RPATH entry is a finding");
            }
            {
                auto d = fresh("needed");
                replace_in(d, "@rpath/libm.dylib", "@rpath/libQ.dylib");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "needed-not-in-sdk"), "an @rpath dependency that neither the SDK nor the item provides is a finding");
            }
            {
                auto d = fresh("hostlib");
                replace_in(d, "/usr/lib/libSystem.B.dylib", "/usr/lib/libxxxxxx.B.dylib");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "needed-not-in-sdk"), "a dependency on another system library is a finding");
            }
            {
                auto d = fresh("machine");
                const bool arm = native_target().at("arch") == "aarch64";
                patch_bytes(d / ("lib/libz." + zlib_version + ".dylib"), 4, arm ? std::string("\x07\x00\x00\x01", 4) : std::string("\x0c\x00\x00\x01", 4));
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "machine"), "a binary for another CPU is a finding");
            }
            { auto d = fresh("broken"); patch_bytes(d / ("lib/libz." + zlib_version + ".dylib"), 0, std::string("\xce\xfa\xed\xfe", 4));
              check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "macho-unreadable"), "a Mach-O the reader cannot account for fails the audit instead of being skipped"); }
            {
                auto d = fresh("elf");
                write_text(d / "lib/foreign.so", std::string("\x7f" "ELF") + std::string(100, '\0'));
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "foreign-format"), "an ELF image in a macOS item is a finding");
            }
            {
                auto d = fresh("skip");
                fs::create_directories(d / "evidence/logs");
                write_text(d / "evidence/logs/1.log", "/home/someone/job\n");
                write_text(d / "manifest.json", "{}\n");
                PortAuditRequest request = audit_of(d, toolchain.sdk, {"/home/someone/job"});
                request.skip_top_level = {"evidence", "manifest.json"};
                check(audit_port_item(request).findings.empty(), "skipped top-level names (evidence, manifest) are outside the audit");
            }
        }
    }

    if (windows) {
        // ---- PE reader ---------------------------------------------------------------------------------------------------
        const bool arm = native_target().at("arch") == "aarch64";
        auto get32 = [](const std::string& d, size_t at) { uint32_t v = 0; for (int i = 3; i >= 0; --i) v = (v << 8) | static_cast<unsigned char>(d[at + i]); return v; };
        auto put32 = [](std::string& d, size_t at, uint32_t v) { for (int i = 0; i < 4; ++i) d[at + i] = static_cast<char>((v >> (8 * i)) & 0xff); };
        {
            write_text(scratch / "text.txt", "not a PE\n");
            check(!read_pe_image(scratch / "text.txt").has_value(), "a text file is not PE");
            write_text(scratch / "dos.exe", std::string("MZ") + std::string(200, '\0'));
            check(!read_pe_image(scratch / "dos.exe").has_value(), "an MZ file without a PE signature is not a PE image");
            auto info = read_pe_image(library);
            check(info && info->kind == "shared" && info->dll_name == "libz.so." + zlib_version, "the SDK libz is a DLL named libz.so.<version> (the POSIX spelling is kept)");
            check(info && std::find(info->needed.begin(), info->needed.end(), "KERNEL32.dll") != info->needed.end(), "it imports the OS kernel32");
            check(info && info->machine == (arm ? 0xaa64u : 0x8664u), "its machine is the target's");
            for (const auto& name : info ? info->needed : std::vector<std::string>{})
                check(name == "KERNEL32.dll" || name.rfind("api-ms-win-", 0) == 0, "it imports only OS libraries, no other C runtime (" + name + ")");

            auto data = read_text(library);
            const size_t pe = get32(data, 0x3c), optional = pe + 24, directories = optional + 112;
            auto broken = [&](const std::string& name, const std::function<void(std::string&)>& mutate) {
                auto copy = data;
                mutate(copy);
                auto file = scratch / name;
                write_text(file, copy);
                return error_of([&] { read_pe_image(file); });
            };
            check(!broken("short.dll", [&](std::string& d) { d.resize(pe + 30); }).empty(), "a truncated header is refused");
            check(!broken("half.dll", [&](std::string& d) { d.resize(600); }).empty(), "a file cut inside its section table is refused");
            check(broken("pe32.dll", [&](std::string& d) { d[optional] = 0x0b; d[optional + 1] = 0x01; }).find("64-bit") != std::string::npos, "32-bit (PE32) is refused");
            check(!broken("importdir.dll", [&](std::string& d) { put32(d, directories + 8, 0x7ffff000); }).empty(), "an import directory outside every section is refused");
            check(!broken("exportdir.dll", [&](std::string& d) { put32(d, directories, 0x7ffff000); }).empty(), "an export directory outside every section is refused");
            check(!broken("sections.dll", [&](std::string& d) { d[pe + 6] = 0x7f; }).empty(), "a section count past the file is refused");
        }

        // ---- audit rules -------------------------------------------------------------------------------------------------
        {
            auto item = scratch / "item";
            make_item(item, library);
            auto clean = audit_port_item(audit_of(item, toolchain.sdk));
            check(clean.findings.empty(), "a DLL with the zlib alias layout and the SDK's imports passes" + (clean.findings.empty() ? std::string() : " (" + clean.findings[0].rule + ": " + clean.findings[0].detail + ")"));
            check(clean.libraries.size() == 1 && clean.libraries[0].at("dll_name") == "libz.so." + zlib_version, "the audit lists the library");

            auto fresh = [&](const std::string& name) { auto d = scratch / name; make_item(d, library); return d; };
            auto replace_in = [&](const fs::path& d, const std::string& from, const std::string& to) {
                auto text = read_text(d / ("lib/libz.so." + zlib_version));
                auto at = text.find(from);
                check(at != std::string::npos && from.size() == to.size(), "the fixture carries " + from);
                patch_bytes(d / ("lib/libz.so." + zlib_version), at, to);
            };
            { auto d = fresh("absolute"); fs::create_symlink("C:/Windows/win.ini", d / "lib/abs"); check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-absolute"), "an absolute symlink is a finding"); }
            { auto d = fresh("escape"); fs::create_symlink("../../../etc/passwd", d / "lib/out"); check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-escapes"), "a symlink out of the item is a finding"); }
            { auto d = fresh("dangling"); fs::create_symlink("nothing.dll", d / "lib/dangling"); check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "symlink-dangling"), "a dangling symlink is a finding"); }
            {
                auto d = fresh("noalias");
                fs::remove(d / "lib/libz.so.1");
                fs::remove(d / "lib/libz.so");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "expected-file"), "an install without the alias the layout names is a finding");
            }
            { auto d = fresh("missing"); fs::remove_all(d / "lib"); fs::create_directory(d / "lib");
              auto audit = audit_port_item(audit_of(d, toolchain.sdk));
              check(has_rule(audit, "expected-soname") && has_rule(audit, "expected-file"), "an install without the expected library is a finding"); }
            {
                auto d = fresh("leak");
                write_text(d / "lib/note.txt", "built in C:/Users/someone/job/prefix\n");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk, {"C:/Users/someone/job"})), "host-path-reference"), "a file naming the build job is a finding");
                check(!has_rule(audit_port_item(audit_of(d, toolchain.sdk, {"C:/elsewhere"})), "host-path-reference"), "...and only then");
            }
            {
                // The DLL's export name is what a consumer's import library records; renaming the file is not enough.
                auto d = fresh("dllname");
                // Same length as the real name, with every version digit replaced.
                std::string other = "libz.so." + zlib_version;
                for (size_t i = 8; i < other.size(); ++i) if (other[i] != '.') other[i] = '9';
                replace_in(d, "libz.so." + zlib_version, other);
                auto audit = audit_port_item(audit_of(d, toolchain.sdk));
                check(has_rule(audit, "expected-soname") && has_rule(audit, "dll-name-alias"), "a DLL whose export name differs from the layout is a finding");
            }
            {
                auto d = fresh("needed");
                replace_in(d, "KERNEL32.dll", "KERNELQQ.dll");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "needed-not-in-sdk"), "an import that neither the OS, the SDK nor the item provides is a finding");
            }
            {
                auto d = fresh("hostruntime");
                replace_in(d, "KERNEL32.dll", "ucrtbase.dll");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "needed-not-in-sdk"), "an import of the host's own C runtime is a finding");
            }
            {
                auto d = fresh("sdkdll");
                // A DLL the SDK ships in bin/ is a legitimate dependency, found case-insensitively like the loader does.
                auto fake_sdk = scratch / "sdk-with-dll";
                fs::create_directories(fake_sdk / "bin");
                write_text(fake_sdk / "bin" / "qqqqqq32.DLL", "x");
                replace_in(d, "KERNEL32.dll", "QQQQQQ32.dll");
                check(!has_rule(audit_port_item(audit_of(d, fake_sdk)), "needed-not-in-sdk"), "an import of an SDK DLL is accepted");
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "needed-not-in-sdk"), "...and only when the SDK ships it");
            }
            {
                auto d = fresh("machine");
                auto data = read_text(d / ("lib/libz.so." + zlib_version));
                const size_t pe = get32(data, 0x3c);
                patch_bytes(d / ("lib/libz.so." + zlib_version), pe + 4, arm ? std::string("\x64\x86", 2) : std::string("\x64\xaa", 2));
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "machine"), "a binary for another CPU is a finding");
            }
            {
                auto d = fresh("broken");
                auto data = read_text(d / ("lib/libz.so." + zlib_version));
                patch_bytes(d / ("lib/libz.so." + zlib_version), get32(data, 0x3c) + 24, std::string("\x0b\x01", 2));
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "pe-unreadable"), "a PE the reader cannot account for fails the audit instead of being skipped");
            }
            {
                auto d = fresh("elf");
                write_text(d / "lib/foreign.so", std::string("\x7f" "ELF") + std::string(100, '\0'));
                check(has_rule(audit_port_item(audit_of(d, toolchain.sdk)), "foreign-format"), "an ELF image in a Windows item is a finding");
            }
            {
                auto d = fresh("skip");
                fs::create_directories(d / "evidence/logs");
                write_text(d / "evidence/logs/1.log", "C:/Users/someone/job\n");
                write_text(d / "manifest.json", "{}\n");
                PortAuditRequest request = audit_of(d, toolchain.sdk, {"C:/Users/someone/job"});
                request.skip_top_level = {"evidence", "manifest.json"};
                check(audit_port_item(request).findings.empty(), "skipped top-level names (evidence, manifest) are outside the audit");
            }
        }
    }

    // ---- build key ---------------------------------------------------------------------------------------------------
    auto pristine = scratch / "pristine";
    fs::create_directory(pristine);
    check(file_sha256(archive) == recipe.source.sha256, "the supplied archive is the recipe's pinned source");
    extract_archive(archive, pristine);
    PortBuildRequest request;
    request.recipe = recipe;
    request.source_tree = pristine;
    request.test_root = toolchain.sdk;
    request.toolchain = &toolchain;
    request.tools = &tools;
    request.job = scratch / "job one";
    auto inputs = port_key_inputs(request);
    auto key = port_build_key(inputs);
    check(key.size() == 64 && key == port_build_key(port_key_inputs(request)), "the key is a SHA-256 and repeatable");
    if (darwin) {
        check(inputs.at("os_sdk").at("settings_sha256") == file_sha256(port_os_sdk(toolchain) / "SDKSettings.json"),
              "the configured OS SDK metadata is a key input");
        auto moved_toolchain = toolchain;
        moved_toolchain.os_sdk = (scratch / "OS SDK copy").string();
        fs::create_directory(moved_toolchain.os_sdk);
        fs::copy_file(port_os_sdk(toolchain) / "SDKSettings.json", fs::path(moved_toolchain.os_sdk) / "SDKSettings.json");
        auto moved_request = request; moved_request.toolchain = &moved_toolchain;
        check(port_build_key(port_key_inputs(moved_request)) == key, "the OS SDK's location is not a key input");
        write_text(fs::path(moved_toolchain.os_sdk) / "SDKSettings.json", "{\"Version\":\"changed-test-fixture\"}\n");
        check(port_build_key(port_key_inputs(moved_request)) != key, "changed OS SDK metadata changes the build key");
    } else if (windows) {
        // Content of the import libraries, not their location, is a key input.
        const auto libpath = port_os_sdk(toolchain);
        check(inputs.at("os_sdk").at("kind") == "windows-um-import-libraries" &&
              inputs.at("os_sdk").at("libraries").at("kernel32.lib") == file_sha256(libpath / "kernel32.lib") &&
              inputs.at("os_sdk").at("libraries").at("synchronization.lib") == file_sha256(libpath / "synchronization.lib"),
              "the configured Windows SDK import libraries are key inputs");
        auto moved_toolchain = toolchain;
        moved_toolchain.os_sdk = (scratch / "OS SDK copy").string();
        fs::create_directory(moved_toolchain.os_sdk);
        for (const char* name : {"kernel32.lib", "synchronization.lib"}) fs::copy_file(libpath / name, fs::path(moved_toolchain.os_sdk) / name);
        auto moved_request = request; moved_request.toolchain = &moved_toolchain;
        check(port_build_key(port_key_inputs(moved_request)) == key, "the Windows SDK's location is not a key input");
        write_text(fs::path(moved_toolchain.os_sdk) / "kernel32.lib", "changed test fixture\n");
        check(port_build_key(port_key_inputs(moved_request)) != key, "a changed import library changes the build key");
    } else {
        check(!inputs.contains("os_sdk") && !inputs.at("environment").contains("executor"), "Linux key inputs keep their previous shape");
    }
    {
        auto other = request;
        other.job = scratch / "another job elsewhere";
        other.jobs = 3;
        other.step_timeout_seconds = 5;
        check(port_build_key(port_key_inputs(other)) == key, "the job directory, -j and the step timeout are not key inputs");
        check(inputs.dump().find(scratch.string()) == std::string::npos, "no scratch path appears in the key inputs");

        auto changed = request;
        changed.recipe.env.push_back({"EXTRA", "1", false});
        check(port_build_key(port_key_inputs(changed)) != key, "a different declared environment changes the key");
        changed = request;
        changed.recipe.env[0].value += " ";
        check(port_build_key(port_key_inputs(changed)) != key, "a different environment value changes the key");
        changed = request;
        changed.recipe.source.sha256 = std::string(64, '0');
        check(port_build_key(port_key_inputs(changed)) != key, "a different source digest changes the key");

        auto compiler_copy = toolchain;
        // Any other native program stands in for "a different binary": /bin/true on POSIX, the bundle's awk on Windows.
        const std::string true_binary = windows ? (tools.root / "system/bin/awk.exe").string() : fs::exists("/bin/true") ? "/bin/true" : "/usr/bin/true";
        compiler_copy.cc = true_binary;
        changed = request;
        changed.toolchain = &compiler_copy;
        check(port_build_key(port_key_inputs(changed)) != key, "a different compiler binary changes the key");
        compiler_copy = toolchain;
        compiler_copy.linker = true_binary;
        check(port_build_key(port_key_inputs(changed)) != key, "a different linker binary changes the key");

        auto tools_copy = tools;
        tools_copy.manifest["content_sha256"] = std::string(64, '1');
        changed = request;
        changed.tools = &tools_copy;
        check(port_build_key(port_key_inputs(changed)) != key, "a different host-tools bundle changes the key");

        // The SDK's identity is read from its content: a directory with other bytes is another SDK.
        auto fake_sdk = scratch / "fake-sdk";
        fs::create_directories(fake_sdk);
        write_text(fake_sdk / "VERSION", "9.9.9\n");
        write_text(fake_sdk / "file", "x\n");
        auto toolchain_copy = toolchain;
        toolchain_copy.sdk = fake_sdk;
        changed = request;
        changed.toolchain = &toolchain_copy;
        auto first = port_build_key(port_key_inputs(changed));
        check(first != key, "a different SDK content identity changes the key");
        write_text(fake_sdk / "file", "y\n");
        check(port_build_key(port_key_inputs(changed)) != first, "...and so does one changed byte in it");
    }

    // ---- build, refuse bad results, publish ---------------------------------------------------------------------------
    auto result = run_port_build(request);
    PortStore store(scratch / "crt home 한글" / "ports");
    {
        // A finished build whose prefix names its job directory is refused, and nothing is published or left staged.
        write_text(result.prefix / "share/leak.txt", "built in " + result.prefix.generic_string() + "\n");
        auto message = error_of([&] { store.publish(request, result, inputs); });
        check(message.find("host-path-reference") != std::string::npos, "a leaked job path stops the publication (" + message + ")");
        check(store.list().empty() && fs::is_empty(store.root() / ".staging"), "the refused publication left no item and no staging");
        fs::remove(result.prefix / "share/leak.txt");

        auto failed = result;
        failed.record["tests"][0]["passed"] = false;
        check(error_of([&] { store.publish(request, failed, inputs); }).find("did not pass") != std::string::npos, "a failing recipe test stops the publication");
        failed = result;
        failed.record["tests"].erase(failed.record["tests"].begin());
        check(error_of([&] { store.publish(request, failed, inputs); }).find("does not hold every recipe test") != std::string::npos, "a result with missing tests is refused");
        auto stale = inputs;
        stale["sdk"]["content_sha256"] = std::string(64, '2');
        check(error_of([&] { store.publish(request, result, stale); }).find("SDK changed") != std::string::npos, "inputs naming another SDK are refused");
        auto other_recipe = inputs;
        other_recipe["recipe"]["sha256"] = std::string(64, '3');
        check(!error_of([&] { store.publish(request, result, other_recipe); }).empty(), "inputs for another recipe are refused");
        check(store.list().empty(), "none of the refused publications created an item");
    }

    auto sdk_before = read_identity(toolchain.sdk).content_sha256;
    auto published = store.publish(request, result, inputs);
    check(!published.already_published && published.build_key == key && published.path == store.item_path(key), "the build was published under its key");
    check(store.list() == std::vector<std::string>{key}, "the store lists the item");
    const auto& item = published.path;
    for (const std::string relative : {std::string("include/zlib.h"), std::string("include/zconf.h"), std::string("lib/libz.a"), main_library, std::string("manifest.json"), std::string("evidence/logs/1-configure.log")})
        check(fs::is_regular_file(item / relative), "the item holds " + relative);
    check(fs::is_symlink(item / alias_name) && fs::read_symlink(item / alias_name) == fs::path(main_library).filename(), "the SONAME / install-name alias is a relative symlink");
    auto pc = read_text(item / "lib/pkgconfig/zlib.pc");
    // The build shell on Windows takes forward slashes, so the recorded prefix is spelled that way (identical elsewhere).
    check(pc.find("prefix=" + item.generic_string()) != std::string::npos && pc.find(request.job.generic_string()) == std::string::npos &&
          pc.find(request.job.string()) == std::string::npos, "zlib.pc names the item, not the job");
    check(published.manifest.at("relocations").size() == 1 && published.manifest.at("relocations")[0].at("file") == "lib/pkgconfig/zlib.pc",
          "the one relocation is recorded");
    auto manifest = read_json(item / "manifest.json");
    check(manifest == published.manifest, "the returned manifest is the stored one");
    check(manifest.at("build_key") == key && manifest.at("key_inputs") == inputs && manifest.at("tests").size() == 2, "the manifest records the key, its inputs and the tests");
    check(manifest.at("libraries").size() == 1 && manifest.at("libraries")[0].at(darwin ? "install_name" : windows ? "dll_name" : "soname") == (darwin ? "@rpath/libz.1.dylib" : windows ? "libz.so." + zlib_version : "libz.so.1"), "the manifest lists the shared object");
    check(manifest.dump().find(result.prefix.parent_path().string()) == std::string::npos, "the manifest names no build-job path");
    check(!manifest.at("unsupported_scope").empty() && manifest.at("crt_review") == "approved", "unsupported scope and the CRT review decision are stated");
    check(store.verify(key, toolchain.sdk) == manifest.at("files").size() + 1, "verify accepts the item and counts the manifest too");
    check(read_identity(toolchain.sdk).content_sha256 == sdk_before, "the SDK is byte-identical after the publication");

    // The same finished build again is idempotent.
    auto again = store.publish(request, result, inputs);
    check(again.already_published && again.path == item, "publishing the same key again changes nothing");

    // A pre-approval item retains its original manifest bytes: project locks pin that digest.
    // This edits only a disposable test fixture, never a retained user's item.
    {
        auto approved_bytes = read_text(item / "manifest.json");
        auto pending = manifest;
        pending["crt_review"] = "pending";
        write_text(item / "manifest.json", pending.dump(2) + "\n");
        auto pending_digest = file_sha256(item / "manifest.json");
        check(port_build_key(pending.at("key_inputs")) == key && port_build_key(port_key_inputs(request)) == key,
              "pre-approval and approved builds have the same key");
        check(store.verify(key, toolchain.sdk) == pending.at("files").size() + 1,
              "approved adapter verifies a pre-approval item");
        auto reused = store.publish(request, result, inputs);
        check(reused.already_published && reused.manifest.at("crt_review") == "pending" &&
              file_sha256(item / "manifest.json") == pending_digest,
              "approved adapter reuses a pre-approval item without rewriting its pinned manifest");
        write_text(item / "manifest.json", approved_bytes);
    }

    // ---- concurrent publication of one key ----------------------------------------------------------------------------
    {
        PortStore other(scratch / "concurrent" / "ports");
        auto fixture = (scratch / "publish.json").string();
        write_text(fixture, Json{{"prefix", result.prefix.string()}, {"logs", result.logs.string()},
                                 {"record", result.record}, {"inputs", inputs}}.dump());
        auto self = fs::canonical(argv[0]).string();
        std::string mode = "--publish-worker";
        char* worker_argv[] = {self.data(), mode.data(), fixture.data(), nullptr};
        // Each CLI invocation publishes in its own process and competes for the same filesystem lock.
        pid_t workers[] = {-1, -1};
        int launch_errors[] = {posix_spawn(&workers[0], self.c_str(), nullptr, nullptr, worker_argv, environ),
                               posix_spawn(&workers[1], self.c_str(), nullptr, nullptr, worker_argv, environ)};
        int codes[] = {-1, -1};
        for (int i = 0; i < 2; ++i) {
            if (launch_errors[i] != 0) continue;
            int status;
            pid_t waited;
            do { waited = waitpid(workers[i], &status, 0); } while (waited < 0 && errno == EINTR);
            if (waited == workers[i] && WIFEXITED(status)) codes[i] = WEXITSTATUS(status);
        }
        check((codes[0] == 0 || codes[0] == already_published_exit) && (codes[1] == 0 || codes[1] == already_published_exit),
              "both concurrent publications finish (spawn " + std::to_string(launch_errors[0]) + "/" + std::to_string(launch_errors[1]) +
              ", exit " + std::to_string(codes[0]) + "/" + std::to_string(codes[1]) + ")");
        check(codes[0] != codes[1], "exactly one of two concurrent publications created the item");
        check(other.list() == std::vector<std::string>{key} && other.verify(key, toolchain.sdk) > 0, "the concurrently published item verifies");
        // A lock is an OS-held file that stays on disk (store_lock.h); only a leftover directory lock would be stale.
        size_t lock_directories = 0;
        for (const auto& entry : fs::directory_iterator(other.root() / ".locks")) if (entry.is_directory()) ++lock_directories;
        check(fs::is_empty(other.root() / ".staging") && lock_directories == 0, "no staging or lock directory is left behind");
    }

    // ---- verification catches changes ---------------------------------------------------------------------------------
    {
        auto header = item / "include/zlib.h";
        auto original = read_text(header);
        write_text(header, original + "/* tampered */\n");
        check(error_of([&] { store.verify(key, toolchain.sdk); }).find("differ from its manifest inventory") != std::string::npos, "a changed file fails verify");
        check(error_of([&] { store.publish(request, result, inputs); }).find("differ") != std::string::npos, "a damaged item is not silently replaced by a publication");
        write_text(header, original);
        check(store.verify(key, toolchain.sdk) > 0, "restoring the bytes verifies again");

        write_text(item / "include/extra.h", "x\n");
        check(error_of([&] { store.verify(key, toolchain.sdk); }).find("differ") != std::string::npos, "an added file fails verify");
        fs::remove(item / "include/extra.h");
        auto alias_target = fs::read_symlink(item / link_name);
        fs::remove(item / link_name);
        check(error_of([&] { store.verify(key, toolchain.sdk); }).find("differ") != std::string::npos, "a removed alias fails verify");
        fs::create_symlink(alias_target, item / link_name);

        auto stored = manifest;
        stored["build_key"] = std::string(64, '4');
        write_text(item / "manifest.json", stored.dump(2) + "\n");
        check(error_of([&] { store.verify(key, toolchain.sdk); }).find("names another build key") != std::string::npos, "a manifest naming another key fails verify");
        stored = manifest;
        stored["key_inputs"]["variants"] = Json::array({"static"});
        write_text(item / "manifest.json", stored.dump(2) + "\n");
        check(error_of([&] { store.verify(key, toolchain.sdk); }).find("does not match its recorded inputs") != std::string::npos, "inputs edited after the fact no longer produce the key");
        write_text(item / "manifest.json", manifest.dump(2) + "\n");
        check(store.verify(key, toolchain.sdk) > 0, "the restored manifest verifies");
        check(error_of([&] { store.verify(std::string(64, '5'), toolchain.sdk); }).find("no such port store item") != std::string::npos, "an unknown key is reported");
        check(!error_of([&] { store.verify("../" + key, toolchain.sdk); }).empty(), "a key that is not 64 hex digits is refused");
    }

    // ---- recovery of an interrupted publication -----------------------------------------------------------------------
    {
        auto dead = std::to_string(4194000);
        fs::create_directories(store.root() / ".staging" / "4194000-1" / "item");
        write_text(store.root() / ".staging" / "4194000-1" / "txn.json", Json{{"pid", 4194000}, {"state", "staging"}}.dump());
        fs::create_directories(store.root() / ".locks" / "stale.lock");
        write_text(store.root() / ".locks" / "stale.lock" / "owner", dead + "\n");
        fs::create_directories(store.root() / ".staging" / (std::to_string(getpid()) + "-live"));
        write_text(store.root() / ".staging" / (std::to_string(getpid()) + "-live") / "txn.json", Json{{"pid", static_cast<long>(getpid())}}.dump());
        auto removed = store.recover();
        check(removed.size() == 2 && !fs::exists(store.root() / ".staging" / "4194000-1") && !fs::exists(store.root() / ".locks" / "stale.lock"),
              "recover removes staging and locks whose owner is gone");
        check(fs::exists(store.root() / ".staging" / (std::to_string(getpid()) + "-live")), "...and keeps those of a live process");
        check(store.list() == std::vector<std::string>{key}, "published items are untouched by recovery");
    }

    std::error_code ignored;
    fs::remove_all(scratch, ignored);
    std::printf("port-store-test: %zu checks passed\n", checks);
    return 0;
}
