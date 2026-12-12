"""Synchronous Windows pseudoconsole transport for the native test host."""

import ctypes as ct
import os
import subprocess
import threading
from ctypes import wintypes as w
from msvcrt import get_osfhandle


class Coord(ct.Structure):
    _fields_ = [('x', ct.c_short), ('y', ct.c_short)]


class StartupInfo(ct.Structure):
    _fields_ = [('cb', w.DWORD), ('reserved', w.LPWSTR), ('desktop', w.LPWSTR),
                ('title', w.LPWSTR), *[(name, w.DWORD) for name in
                  ('x', 'y', 'width', 'height', 'cols', 'rows', 'fill', 'flags')],
                ('show', w.WORD), ('reserved_size', w.WORD), ('reserved_data', ct.c_void_p),
                ('stdin', w.HANDLE), ('stdout', w.HANDLE), ('stderr', w.HANDLE)]


class StartupInfoEx(ct.Structure):
    _fields_ = [('startup', StartupInfo), ('attributes', ct.c_void_p)]


class ProcessInfo(ct.Structure):
    _fields_ = [('process', w.HANDLE), ('thread', w.HANDLE), ('pid', w.DWORD), ('tid', w.DWORD)]


kernel = ct.WinDLL('kernel32', use_last_error=True)


def bind(name, result, *args):
    fn = getattr(kernel, name)
    fn.restype, fn.argtypes = result, args
    return fn


create_console = bind('CreatePseudoConsole', ct.c_long, Coord, w.HANDLE, w.HANDLE, w.DWORD, ct.POINTER(w.HANDLE))
close_console = bind('ClosePseudoConsole', None, w.HANDLE)
init_attrs = bind('InitializeProcThreadAttributeList', w.BOOL, ct.c_void_p, w.DWORD, w.DWORD, ct.POINTER(ct.c_size_t))
set_attr = bind('UpdateProcThreadAttribute', w.BOOL, ct.c_void_p, w.DWORD, ct.c_size_t, ct.c_void_p,
                ct.c_size_t, ct.c_void_p, ct.c_void_p)
delete_attrs = bind('DeleteProcThreadAttributeList', None, ct.c_void_p)
create_process = bind('CreateProcessW', w.BOOL, w.LPCWSTR, w.LPWSTR, ct.c_void_p, ct.c_void_p, w.BOOL,
                      w.DWORD, ct.c_void_p, w.LPCWSTR, ct.POINTER(StartupInfoEx), ct.POINTER(ProcessInfo))
close_handle = bind('CloseHandle', w.BOOL, w.HANDLE)
wait_process = bind('WaitForSingleObject', w.DWORD, w.HANDLE, w.DWORD)
terminate_process = bind('TerminateProcess', w.BOOL, w.HANDLE, w.UINT)


def check(ok):
    if not ok:
        raise ct.WinError(ct.get_last_error())


class Pseudoconsole:
    def __init__(self, argv, cwd, transcript):
        self.handle = w.HANDLE()
        self.guest = None
        self.reader = None
        input_read, self.input = os.pipe()
        output_read, output_write = os.pipe()
        try:
            status = create_console(Coord(100, 30), get_osfhandle(input_read), get_osfhandle(output_write),
                                    0, ct.byref(self.handle))
            if status:
                raise OSError(f'CreatePseudoConsole HRESULT 0x{status & 0xffffffff:08x}')
            self.reader = threading.Thread(target=self.drain, args=(output_read, transcript), daemon=True)
            self.reader.start()
            self.guest = self.start(argv, cwd)
        except BaseException:
            self.close()
            if not self.reader:
                os.close(output_read)
            raise
        finally:
            os.close(input_read)
            os.close(output_write)

    @staticmethod
    def drain(fd, transcript):
        with os.fdopen(fd, 'rb') as reader, transcript.open('xb') as writer:
            while block := reader.read1(4096):
                writer.write(block)
                writer.flush()

    def start(self, argv, cwd):
        size = ct.c_size_t()
        init_attrs(None, 1, 0, ct.byref(size))
        buffer = ct.create_string_buffer(size.value)
        check(init_attrs(buffer, 1, 0, ct.byref(size)))
        try:
            # The HPCON value itself is passed to the pseudoconsole attribute.
            check(set_attr(buffer, 0, 0x00020016, self.handle, ct.sizeof(self.handle), None, None))
            startup = StartupInfoEx()
            startup.startup.cb = ct.sizeof(startup)
            startup.attributes = ct.cast(buffer, ct.c_void_p)
            info = ProcessInfo()
            command = ct.create_unicode_buffer(subprocess.list2cmdline(argv))
            check(create_process(argv[0], command, None, None, False, 0x00080000, None, str(cwd),
                                 ct.byref(startup), ct.byref(info)))
            close_handle(info.thread)
            return info
        finally:
            delete_attrs(buffer)

    def interrupt(self):
        if os.write(self.input, b'\x03') != 1:
            raise OSError('short write to pseudoconsole input')

    def close(self):
        os.close(self.input)
        if self.guest:
            if wait_process(self.guest.process, 5000) == 258:
                terminate_process(self.guest.process, 1)
                wait_process(self.guest.process, 5000)
            close_handle(self.guest.process)
        if self.handle:
            close_console(self.handle)
        if self.reader:
            self.reader.join(timeout=10)
