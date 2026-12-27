#include <crtcli/core.h>
#include <crtcli/host_tools.h>
#include <crtcli/sdk_store.h>
#include <crtcli/port_store.h>
#include <crtcli/editor.h>
#include <set>
int main(int argc, char** argv) {
    using namespace crtcli;
    bool json = false; std::string command = "invalid";
    try {
        std::vector<std::string> args;
        bool application_arguments = false;
        for (int i = 1; i < argc; ++i) {
            if (std::string(argv[i]) == "--" && !args.empty() && args.front() == "run") application_arguments = true;
            if (!application_arguments && std::string(argv[i]) == "--json") { require(!json, "duplicate --json"); json = true; }
            else args.emplace_back(argv[i]);
        }
        if (args.empty() || args == std::vector<std::string>{"--help"}) return print_reply({0, "help", {{"usage", "crt-cli [--json] --help|--version|capabilities|project|export|doctor|shell|fetch|sdk|port|env|new|configure|build|test|run"}},
            "crt-cli [--json]\n"
            "  --help | --version\n"
            "  capabilities [--api-version 1]\n"
            "  project info [--project <dir>] [--api-version 1]\n"
            "  export compile-commands --output <file.json> [--project <dir>] [--api-version 1]\n"
            "  doctor [--scope self] [--resources <dir> --resources-sha256 <hex>] [--publisher-key <pem> --signature <file>]\n"
            "  doctor --scope project [--project <dir>]\n"
            "  doctor --scope environment --host-tools <dir> --host-tools-sha256 <hex>\n"
            "  env --profile control|app-build|app-run [--project <dir>] [--target <app-run target>]\n"
            "  env --profile port-build --host-tools <dir> --host-tools-sha256 <hex> --work-root <new-dir> [--project <dir>]\n"
            "  shell --host-tools <dir> --host-tools-sha256 <hex> --work-root <new-dir> --script <file> [--directory <dir>] [--timeout <seconds>] [--project <dir>]\n"
            "  fetch --url <https-url> --ca-file <pem> --output <file> --sha256 <hex> --size <bytes> [--redirect-policy github-release|--redirect-hosts <list>] [--max-redirects <1-5>] [--publisher-key <pem> --signature <file>]\n"
            "  sdk install --archive <file> --archive-sha256 <hex> [--content-sha256 <hex>] [--store <dir>] [--lock-wait <seconds>]\n"
            "  sdk install --archive <file> --release-manifest <file> --release-manifest-sha256 <hex> [--store <dir>] [--lock-wait <seconds>]\n"
            "  sdk install|repair ... [--publisher-key <pem> --signature <file> [--publisher-key-spki-sha256 <hex>]]\n"
            "  sdk repair <sdk-directory> --archive <file> --release-manifest <file> --release-manifest-sha256 <hex> [--store <dir>]\n"
            "  sdk acquire --source <pinned-source.json> [--store <dir>]\n"
            "  sdk list|recover [--store <dir>]; sdk verify <sdk-directory> [--store <dir>]\n"
            "  port build <name> --archive <file> --host-tools <dir> --host-tools-sha256 <hex> [--project <dir>] [--jobs <n>] [--timeout <seconds>]\n"
            "  port list|recover; port verify <build-key> [--project <dir>]; port lock [--project <dir>]\n"
            "  new <dir> [--language c|cxx] [--sdk-profile dev|full]\n"
            "  configure/build/test/run [--project <dir>]\n"
            "  run [--project <dir>] [--target <name>] [-- <application arguments>]\n"
            "  First build: declare --cc <clang> --cxx <clang++> --linker <lld> --ar <llvm-ar> or local .sdk.json.\n"
            "  An explicit --sdk-source <file> may acquire the pinned SDK via HTTPS.\n"
            "  Existing bindings require explicit configure to change SDK/tools."}, json);
        check_arguments(args);
        command = args.front();
        if (args == std::vector<std::string>{"--version"}) return print_reply({0, "version", {{"version", cli_version}}, std::string("crt-cli ") + cli_version}, json);
        if (command == "capabilities" || command == "project" || command == "export") return print_reply(editor_command(args), json);
        if (command == "doctor") return print_reply(doctor(args), json);
        if (command == "shell") return print_reply(shell(args), json);
        if (command == "fetch") return print_reply(fetch(args), json);
        if (command == "sdk") return print_reply(sdk_command(args), json);
        if (command == "port") return print_reply(args.size() > 1 && args[1] == "lock" ? port_lock(args) : port_command(args), json);
        if (command == "env") return print_reply(environment_report(args), json);
        if (!std::set<std::string>{"new", "configure", "build", "test", "run"}.count(command)) throw Error("unsupported command or arguments; use --help", 2);
        return print_reply(workflow(args), json);
    } catch (const Error& error) {
        return print_reply({error.code, command, {{"code", error.category}, {"message", error.what()}}, error.what()}, json);
    } catch (const std::exception& error) {
        return print_reply({1, command, {{"code", "invalid_input"}, {"message", error.what()}}, error.what()}, json);
    }
}
