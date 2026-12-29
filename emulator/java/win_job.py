"""Bound the Java child to one process and 384 MiB of private commit; kill it on parent exit."""
from ctypes import Structure, byref, c_longlong, c_size_t, c_ulonglong, sizeof, WinDLL, WinError
from ctypes.wintypes import BOOL, DWORD, HANDLE, LPCWSTR, LPVOID
import threading


class Limits(Structure):
    _fields_ = [("process_time", c_longlong), ("job_time", c_longlong),
                ("flags", DWORD), ("min_ws", c_size_t), ("max_ws", c_size_t),
                ("processes", DWORD), ("affinity", c_size_t), ("priority", DWORD),
                ("scheduling", DWORD), ("io", c_ulonglong * 6), ("process_memory", c_size_t),
                ("job_memory", c_size_t), ("peak_process", c_size_t), ("peak_job", c_size_t)]


k32 = WinDLL("kernel32", use_last_error=True)
k32.CreateJobObjectW.argtypes = (LPVOID, LPCWSTR)
k32.CreateJobObjectW.restype = HANDLE
k32.SetInformationJobObject.argtypes = (HANDLE, DWORD, LPVOID, DWORD)
k32.SetInformationJobObject.restype = BOOL
k32.AssignProcessToJobObject.argtypes = (HANDLE, HANDLE)
k32.AssignProcessToJobObject.restype = BOOL
k32.CloseHandle.argtypes = (HANDLE,)
k32.CloseHandle.restype = BOOL


class ChildGroup:
    def __init__(self, child):
        self.lock = threading.Lock()
        self.handle = k32.CreateJobObjectW(None, None)
        if not self.handle:
            raise WinError()
        info = Limits()
        # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | PROCESS_MEMORY | ACTIVE_PROCESS
        info.flags = 0x2000 | 0x0100 | 0x0008
        info.processes = 1
        info.process_memory = 384 * 1024**2
        if (not k32.SetInformationJobObject(self.handle, 9, byref(info), sizeof(info)) or
                not k32.AssignProcessToJobObject(self.handle, int(child._handle))):
            error = WinError()
            self.close()
            raise error

    def close(self):
        with self.lock:
            if self.handle:
                k32.CloseHandle(self.handle)
                self.handle = None
