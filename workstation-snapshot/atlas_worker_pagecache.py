"""Allocate the SQLite page cache used by the resident evidence indexes on Windows."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys


class ResidentPages:
    def __init__(self):
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        bounds = kernel.SetProcessWorkingSetSizeEx
        bounds.argtypes = [wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t, wintypes.DWORD]
        if not bounds(-1,410_000_000,475_000_000,5):
            raise ctypes.WinError(ctypes.get_last_error())
        self.sqlite = ctypes.CDLL(str(Path(sys.base_prefix)/'DLLs'/'sqlite3.dll'))
        header = ctypes.c_int()
        if self.sqlite.sqlite3_config(24,ctypes.byref(header)):
            raise RuntimeError('SQLite was initialized before page-cache configuration')
        slot = (4096+header.value+7)//8*8
        slots = 401_000_000//slot
        size = slots*slot
        alloc = kernel.VirtualAlloc
        alloc.argtypes = [ctypes.c_void_p,ctypes.c_size_t,wintypes.DWORD,wintypes.DWORD]
        alloc.restype = ctypes.c_void_p
        memory = alloc(None,size,0x3000,4)
        lock = kernel.VirtualLock
        lock.argtypes = [ctypes.c_void_p,ctypes.c_size_t]
        if not memory or not lock(memory,size):
            raise ctypes.WinError(ctypes.get_last_error())
        if self.sqlite.sqlite3_config(7,ctypes.c_void_p(memory),slot,slots):
            raise RuntimeError('SQLite page cache unavailable')
        self.size = size
        self.slot = slot

    def occupied(self):
        current = ctypes.c_int()
        peak = ctypes.c_int()
        if self.sqlite.sqlite3_status(1,ctypes.byref(current),ctypes.byref(peak),0):
            raise RuntimeError('Cannot measure SQLite page-cache use')
        return current.value*self.slot
