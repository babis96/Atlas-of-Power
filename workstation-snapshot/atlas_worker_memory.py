"""Working-set measurements of the supervisor and its Windows child."""
import ctypes
import os
import sqlite3
import subprocess
import time
from ctypes import wintypes


class Counters(ctypes.Structure):
    _fields_ = [('size',wintypes.DWORD),('faults',wintypes.DWORD)] + [
        (field,ctypes.c_size_t) for field in ('peak','resident','peak_paged','paged',
        'peak_nonpaged','nonpaged','commit','peak_commit')]


measure = ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
measure.argtypes = [wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
measure.restype = wintypes.BOOL


def resident(handle):
    sample = Counters()
    sample.size = ctypes.sizeof(sample)
    if not measure(handle,ctypes.byref(sample),sample.size):
        raise ctypes.WinError(ctypes.get_last_error())
    return sample.resident


def monitor(child,directory):
    with sqlite3.connect(directory/'resident-memory.sqlite') as db:
        db.execute('CREATE TABLE IF NOT EXISTS samples(t REAL PRIMARY KEY, supervisor INTEGER, worker INTEGER, supervisor_bytes INTEGER, worker_bytes INTEGER)')
        db.execute('DELETE FROM samples WHERE t < ?', (time.time()-30*86400,))
        db.commit()
        while child.poll() is None:
            try:
                worker = resident(int(child._handle))
            except OSError:
                if child.poll() is not None:
                    return
                raise
            db.execute('INSERT INTO samples VALUES(?,?,?,?,?)',(time.time(),os.getpid(),child.pid,resident(-1),worker))
            db.commit()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass

