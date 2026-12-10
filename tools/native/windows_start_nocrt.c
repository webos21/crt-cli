/* Test tool support, not a product: the startup of slow_compiler_windows.c on a Windows/arm64 host whose MSVC Build Tools carry no
 * arm64 C runtime libraries (no libcmt.lib). The Universal CRT initializes itself in ucrtbase.dll, so only the entry point, the
 * argument vector and the one string function that lives in the MSVC runtime are supplied here. Large frames in the test tool need
 * a stack that is committed up front, because the stack probe (__chkstk) comes from the same missing runtime.
 *
 *   clang -O1 -fno-stack-protector -mno-stack-arg-probe -nostdlib -fuse-ld=lld slow_compiler_windows.c windows_start_nocrt.c
 *       -o slowcc.exe -Xlinker /entry:mainCRTStartup -Xlinker /subsystem:console -Xlinker /stack:4194304,4194304
 *       -lkernel32 -lshell32 -lucrt <resource-dir>/lib/windows/clang_rt.builtins-aarch64.lib
 *
 * with the Windows SDK's um/arm64 and ucrt/arm64 directories on LIB.
 */
#include <windows.h>
#include <shellapi.h>

int wmain(int argc, wchar_t** argv);

void mainCRTStartup(void) {
    int argc = 0;
    wchar_t** argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    ExitProcess(argv ? (UINT)wmain(argc, argv) : 111);
}

#pragma function(wcschr)
wchar_t* wcschr(const wchar_t* text, wchar_t wanted) {
    for (;; ++text) {
        if (*text == wanted) return (wchar_t*)text;
        if (!*text) return 0;
    }
}
