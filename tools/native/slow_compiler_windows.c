/* Test tool, not a product: the Windows counterpart of slow_compiler.c, a native (non-CRT) stand-in for clang that waits on a
 * compile while a flag file exists, so a cancellation can be delivered while the compiler is demonstrably running. Being native
 * it never takes a SIGTERM: the CLI has to end it with the group's SIGKILL after its grace period.
 * Files next to this program (the CLI clears the environment):
 *   <self>.hold   while this file exists a compile (an argument "-c") waits
 *   <self>.alive  gets the pid of each waiting compile
 *   <self>.real   one line: the real compiler, started with the same arguments
 */
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

int wmain(int argc, wchar_t** argv) {
    wchar_t self[32768], hold[32800], alive[32800], real_list[32800], real[32768];
    GetModuleFileNameW(NULL, self, 32768);
    swprintf(hold, 32800, L"%ls.hold", self);
    swprintf(alive, 32800, L"%ls.alive", self);
    swprintf(real_list, 32800, L"%ls.real", self);
    int compiling = 0;
    for (int i = 1; i < argc; ++i)
        if (!wcscmp(argv[i], L"-c")) compiling = 1;
    if (compiling && GetFileAttributesW(hold) != INVALID_FILE_ATTRIBUTES) {
        FILE* f = _wfopen(alive, L"a");
        if (f) {
            fprintf(f, "%lu\n", GetCurrentProcessId());
            fclose(f);
        }
        while (GetFileAttributesW(hold) != INVALID_FILE_ATTRIBUTES) Sleep(20);
    }
    FILE* f = _wfopen(real_list, L"r, ccs=UTF-8");
    if (!f || !fgetws(real, 32768, f)) return 112;
    fclose(f);
    real[wcscspn(real, L"\r\n")] = 0;
    /* Same command line, with the program name replaced. */
    const wchar_t* rest = GetCommandLineW();
    if (*rest == L'"') {
        rest = wcschr(rest + 1, L'"');
        rest = rest ? rest + 1 : L"";
    } else {
        while (*rest && *rest != L' ') ++rest;
    }
    size_t size = wcslen(real) + wcslen(rest) + 8;
    wchar_t* line = (wchar_t*)HeapAlloc(GetProcessHeap(), 0, size * sizeof(wchar_t));
    swprintf(line, size, L"\"%ls\"%ls", real, rest);
    STARTUPINFOW startup;
    PROCESS_INFORMATION process;
    ZeroMemory(&startup, sizeof(startup));
    startup.cb = sizeof(startup);
    startup.dwFlags = STARTF_USESTDHANDLES;
    startup.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    startup.hStdOutput = GetStdHandle(STD_OUTPUT_HANDLE);
    startup.hStdError = GetStdHandle(STD_ERROR_HANDLE);
    if (!CreateProcessW(real, line, NULL, NULL, TRUE, 0, NULL, NULL, &startup, &process)) return 113;
    WaitForSingleObject(process.hProcess, INFINITE);
    DWORD code = 114;
    GetExitCodeProcess(process.hProcess, &code);
    return (int)code;
}
