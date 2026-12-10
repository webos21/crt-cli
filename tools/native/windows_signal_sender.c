/* Test tool, not a product: a CRT program that starts crt-cli.exe and sends it one signal, the only way another process can
 * signal it on Windows (CRT delivers kill() to a CRT process's own unreaped CRT child; there is no console or terminal
 * delivery). It is built with the SDK under test and run by replay_cancellation_windows.py.
 *
 *   windows_signal_sender <result-file> <ready-file> <TERM|INT|HUP|QUIT|KILL> <delay-ms> <exit-timeout-s> <program> [args...]
 *
 * It waits until <ready-file> exists (the harness creates it, or the job under test does), waits <delay-ms>, sends the signal,
 * then waits for the child. The result file gets one JSON line; standard output and error are the child's own.
 */
#include <errno.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern char** environ;

static long long now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (long long)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

static void pause_ms(int ms) {
    struct timespec t = {ms / 1000, (long)(ms % 1000) * 1000000L};
    nanosleep(&t, NULL);
}

static int signal_number(const char* name) {
    if (!strcmp(name, "TERM")) return SIGTERM;
    if (!strcmp(name, "INT")) return SIGINT;
    if (!strcmp(name, "HUP")) return SIGHUP;
    if (!strcmp(name, "QUIT")) return SIGQUIT;
    if (!strcmp(name, "KILL")) return SIGKILL;
    return 0;
}

static void report(const char* path, pid_t pid, int ready, int sent, int send_error, int exited, int status, long long ms) {
    FILE* f = fopen(path, "w");
    if (!f) return;
    fprintf(f, "{\"pid\": %d, \"ready_seen\": %s, \"signal_sent\": %d, \"send_errno\": %d, \"exited\": %s, \"exit_status\": %d, \"killed_by\": %d, \"ms_after_signal\": %lld}\n",
            (int)pid, ready ? "true" : "false", sent, send_error, exited ? "true" : "false",
            exited && WIFEXITED(status) ? WEXITSTATUS(status) : -1, exited && WIFSIGNALED(status) ? WTERMSIG(status) : 0, ms);
    fclose(f);
}

int main(int argc, char** argv) {
    if (argc < 7) return 2;
    const char* result = argv[1];
    const char* ready_file = argv[2];
    int number = signal_number(argv[3]);
    int delay = atoi(argv[4]);
    int limit = atoi(argv[5]);
    if (!number || limit <= 0) return 2;
    pid_t pid = -1;
    int launch = posix_spawn(&pid, argv[6], NULL, NULL, argv + 6, environ);
    if (launch != 0) {
        fprintf(stderr, "sender: cannot start %s (%d)\n", argv[6], launch);
        return 3;
    }
    int status = 0, exited = 0, ready = 0;
    struct stat st;
    for (long long end = now_ms() + 600000; now_ms() < end;) {
        if (waitpid(pid, &status, WNOHANG) == pid) { exited = 1; break; }
        if (stat(ready_file, &st) == 0) { ready = 1; break; }
        pause_ms(20);
    }
    int sent = 0, send_error = 0;
    long long signaled = now_ms();
    if (ready && !exited) {
        pause_ms(delay);
        signaled = now_ms();
        sent = number;
        if (kill(pid, number) != 0) send_error = errno;
    }
    for (long long end = now_ms() + (long long)limit * 1000; !exited && now_ms() < end;) {
        if (waitpid(pid, &status, WNOHANG) == pid) { exited = 1; break; }
        pause_ms(20);
    }
    long long took = now_ms() - signaled;
    if (!exited) {
        /* Never leave the process under test behind; the harness records that it had to be ended. */
        report(result, pid, ready, sent, send_error, 0, 0, took);
        kill(pid, SIGKILL);
        waitpid(pid, &status, 0);
        return 4;
    }
    report(result, pid, ready, sent, send_error, 1, status, took);
    return 0;
}
