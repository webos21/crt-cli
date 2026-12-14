#include <crtcli/core.h>
#include <crt/platform.h>
#include <cerrno>
#include <cstdio>
#include <crtcli/environment.h>
#include <memory>
#include <spawn.h>
#include <unistd.h>
#include <signal.h>
#include <sys/wait.h>
#include <time.h>
#include <fcntl.h>
#include <atomic>
#include <cstdint>
#include <mutex>
namespace crtcli {
namespace {
// Cancellation of the CLI itself. Every child runs in a process group of its own, so a signal sent to the CLI (or to the
// terminal's foreground group by Ctrl-C or a hangup) never reaches it. From the first owned child on, the CLI handles these
// signals for the rest of its life. While a child is owned they are only recorded; each owner forwards the signal to its
// group and reaps it, and the last one ends the CLI with status 128 + signal. With no child owned (between two jobs, or
// after the last one) there is nothing to forward, so the handler ends the CLI with that status at once. It does not raise
// the signal again: in SDKs up to v0.5.0-rc.2, CRT's raise() and kill() of the calling process only emulate the default
// action (SIGINT and SIGTERM end through abort(), SIGHUP and SIGQUIT do nothing). Later CRT delivers them for real; the
// documented exit status stays until that is revisited. Port builds own children on several threads. A signal that was
// ignored on entry (nohup) stays ignored. SIGKILL cannot be handled and leaves children running.
constexpr int cancel_signals[] = {SIGINT, SIGTERM, SIGHUP, SIGQUIT};
constexpr unsigned cancel_grace_seconds = 2;
// The number of owners (low half) and the first recorded signal (high half) change together, so a signal can never fall
// between "no child is owned" and the next launch.
std::atomic<std::uint64_t> ownership{0};
static_assert(std::atomic<std::uint64_t>::is_always_lock_free, "the signal handler needs a lock-free atomic");
std::once_flag installed;

unsigned owners_in(std::uint64_t state) { return static_cast<unsigned>(state & 0xffffffffu); }
int signal_in(std::uint64_t state) { return static_cast<int>(state >> 32); }
int canceled_by() { return signal_in(ownership.load()); }

extern "C" void record_cancellation(int number) {
    std::uint64_t seen = ownership.load();
    while (signal_in(seen) == 0 &&
           !ownership.compare_exchange_weak(seen, seen | static_cast<std::uint64_t>(number) << 32)) {}
    if (owners_in(seen) == 0) _exit(128 + (signal_in(seen) ? signal_in(seen) : number));
}

void install_cancellation_handlers() {
    for (int number : cancel_signals) {
        struct sigaction previous {}, action {};
        action.sa_handler = record_cancellation;
        sigemptyset(&action.sa_mask);
        if (sigaction(number, nullptr, &previous) == 0 && previous.sa_handler != SIG_IGN) sigaction(number, &action, nullptr);
    }
}

class ChildOwnership {
public:
    ChildOwnership() {
        std::call_once(installed, install_cancellation_handlers);
        std::uint64_t seen = ownership.load();
        do {
            require(signal_in(seen) == 0, "canceled by a signal");
        } while (!ownership.compare_exchange_weak(seen, seen + 1));
    }
    ~ChildOwnership() {
        const std::uint64_t before = ownership.fetch_sub(1);
        if (owners_in(before) == 1 && signal_in(before) != 0) {
            std::fflush(nullptr);
            _exit(128 + signal_in(before));
        }
    }
    ChildOwnership(const ChildOwnership&) = delete;
    ChildOwnership& operator=(const ChildOwnership&) = delete;
};
}
ProcessResult execute(const std::vector<std::string>& argv, unsigned timeout_seconds, bool relay, bool host_tool, const std::vector<std::string>& runtime_path) {
    return execute_child(argv, child_environment(host_tool, runtime_path), {}, timeout_seconds, relay);
}
ProcessResult execute_child(const std::vector<std::string>& argv, const ChildEnvironment& child,
                            const fs::path& directory, unsigned timeout_seconds, bool relay) {
    require(!argv.empty(), "empty process argv");
    native_executable(argv.front());
    // posix_spawn is the one process-creation path on every host: CRT's Windows PAL provides it natively, while a
    // fork child needs an opt-in self-relaunch there. Everything is allocated before the call.
    std::vector<char*> raw;
    for (const auto& arg : argv) raw.push_back(const_cast<char*>(arg.c_str()));
    raw.push_back(nullptr);
    std::vector<char*> environment;
    for (const auto& value : child.values) environment.push_back(const_cast<char*>(value.c_str()));
    environment.push_back(nullptr);
    int descriptors[2];
    require(pipe(descriptors) == 0, "cannot create process output pipe");
    fcntl(descriptors[0], F_SETFD, FD_CLOEXEC);
    fcntl(descriptors[1], F_SETFD, FD_CLOEXEC);
    fcntl(descriptors[0], F_SETFL, O_NONBLOCK);
    posix_spawn_file_actions_t actions;
    posix_spawnattr_t attributes;
    require(posix_spawn_file_actions_init(&actions) == 0 && posix_spawnattr_init(&attributes) == 0, "cannot initialize process attributes");
    bool prepared = posix_spawn_file_actions_adddup2(&actions, descriptors[1], STDOUT_FILENO) == 0 &&
                    posix_spawn_file_actions_addclose(&actions, descriptors[0]) == 0 &&
                    posix_spawnattr_setflags(&attributes, POSIX_SPAWN_SETPGROUP) == 0 && posix_spawnattr_setpgroup(&attributes, 0) == 0;
    if (!directory.empty()) prepared = prepared && posix_spawn_file_actions_addchdir_np(&actions, directory.string().c_str()) == 0;
    pid_t pid = -1;
    if (relay) std::fflush(stderr);
    std::unique_ptr<ChildOwnership> owned;
    try { owned = std::make_unique<ChildOwnership>(); }
    catch (...) {
        posix_spawn_file_actions_destroy(&actions);
        posix_spawnattr_destroy(&attributes);
        close(descriptors[0]); close(descriptors[1]);
        throw;
    }
    int launch = ECANCELED;
    if (canceled_by() == 0) {
        launch = prepared ? posix_spawn(&pid, raw[0], &actions, &attributes, raw.data(), environment.data()) : EINVAL;
    }
    posix_spawn_file_actions_destroy(&actions);
    posix_spawnattr_destroy(&attributes);
    if (launch != 0) { close(descriptors[0]); close(descriptors[1]); throw Error("cannot start process: " + argv.front() + " (error " + std::to_string(launch) + ")"); }
    close(descriptors[1]);
    timespec start{}, now{};
    clock_gettime(CLOCK_MONOTONIC, &start);
    int status = 0;
    bool timeout = false;
    bool truncated = false;
    bool forwarded = false, canceled = false;
    timespec forwarded_at{};
    std::string output;
    auto drain = [&]() -> size_t {
        char buffer[4096]; ssize_t count; size_t total = 0;
        // Bound each drain so a flooding child cannot starve timeout checks.
        for (int reads = 0; reads < 64 && (count = read(descriptors[0], buffer, sizeof(buffer))) > 0; ++reads) {
            size_t remaining = 8 * 1024 * 1024 - output.size();
            size_t kept = static_cast<size_t>(count) < remaining ? static_cast<size_t>(count) : remaining;
            truncated |= kept < static_cast<size_t>(count);
            // CRT's unbuffered stderr can issue one write per byte through fwrite.
            // Relay in blocks so a large capture does not stall the child's stdout pipe.
            if (relay) {
                size_t sent = 0;
                while (sent < kept) {
                    ssize_t written = write(STDERR_FILENO, buffer + sent, kept - sent);
                    if (written < 0 && errno == EINTR) continue;
                    if (written <= 0) break;
                    sent += static_cast<size_t>(written);
                }
            }
            output.append(buffer, kept);
            total += static_cast<size_t>(count);
        }
        return total;
    };
    for (;;) {
        drain();
        pid_t state = waitpid(pid, &status, WNOHANG);
        if (state == pid) {
            // A completed owned job must not leave background descendants alive.
            // Each launch owns its own process group; never kill by executable name.
            kill(-pid, SIGKILL);
            canceled = canceled_by() != 0;
            break;
        }
        if (state < 0 && errno != EINTR) { close(descriptors[0]); throw Error("waitpid failed"); }
        clock_gettime(CLOCK_MONOTONIC, &now);
        if (int number = canceled_by()) {
            // Forward once so the child can end cleanly; kill the whole group if it is still there after the grace period.
            if (!forwarded) {
                forwarded = true; forwarded_at = now;
                int child_signal = number;
                if (number == SIGINT && std::string(crt_get_platform_info()->os) == "windows") {
                    // Windows console Ctrl-C reaches the CLI as SIGINT. Detached CRT jobs have a
                    // cooperative SIGTERM channel. The CLI still reports the original SIGINT.
                    child_signal = SIGTERM;
                }
                if (kill(-pid, child_signal) != 0) kill(pid, child_signal);
            } else if (now.tv_sec - forwarded_at.tv_sec > static_cast<time_t>(cancel_grace_seconds)) {
                kill(-pid, SIGKILL); kill(pid, SIGKILL);
            }
        }
        if (now.tv_sec - start.tv_sec >= timeout_seconds) {
            timeout = true;
            kill(-pid, SIGKILL);
            kill(pid, SIGKILL);
            while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {}
            break;
        }
        timespec pause{0, 10000000}; nanosleep(&pause, nullptr);
    }
    // The child is gone but its pipe may still hold more than one bounded drain (a Windows pipe buffers far more than 64 KiB).
    while (drain() > 0) {}
    close(descriptors[0]);
    // Releasing the last ownership ends the process by the recorded signal. An owner on another thread only reports it,
    // so no caller treats the output of a canceled child as a result.
    if (canceled || canceled_by() != 0) { owned.reset(); throw Error("canceled by a signal"); }
    if (truncated && relay) std::fprintf(stderr, "[child stdout truncated at 8 MiB]\n");
    int code = timeout ? 124 : WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
    return {code, timeout, output, truncated};
}
}
