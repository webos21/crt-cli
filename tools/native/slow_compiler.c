/* Test tool, not a product: a native stand-in for clang that waits while a flag file exists, so a cancellation can
 * be delivered while the compiler is demonstrably running. The CLI refuses script tools, hence a native program.
 * Environment (the CLI clears it, so the paths come from files next to this program instead):
 *   <self>.hold   while this file exists the wrapper waits (the probe removes it to release the compiler)
 *   <self>.alive  created when the wrapper starts, so the probe knows the compiler has begun
 *   <self>.real   one line: the real clang to exec afterwards
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <limits.h>

int main(int argc, char** argv) {
    char self[PATH_MAX], hold[PATH_MAX + 8], alive[PATH_MAX + 8], real[PATH_MAX + 8], target[PATH_MAX];
    ssize_t n = readlink("/proc/self/exe", self, sizeof self - 1);
    if (n <= 0) return 111;
    self[n] = 0;
    snprintf(hold, sizeof hold, "%s.hold", self);
    snprintf(alive, sizeof alive, "%s.alive", self);
    snprintf(real, sizeof real, "%s.real", self);
    FILE* f = fopen(alive, "a");
    if (f) { fprintf(f, "%d\n", (int)getpid()); fclose(f); }
    struct stat st;
    while (stat(hold, &st) == 0) usleep(20000);
    f = fopen(real, "r");
    if (!f || !fgets(target, sizeof target, f)) return 112;
    fclose(f);
    target[strcspn(target, "\n")] = 0;
    argv[0] = target;
    execv(target, argv);
    return 113;
}
