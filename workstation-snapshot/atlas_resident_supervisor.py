"""Restart the local ingestion worker after exit. One supervisor per workstation."""
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
import time
from atlas_worker_memory import monitor

root = Path(__file__).resolve().parent
data = Path(os.environ.get('ATLAS_DATA',root/'data'))
guard = (data/'resident-supervisor.lock').open('a+b')
guard.seek(0)
try:
    msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
except OSError:
    sys.exit(0)
while True:
    with (data/'resident-worker.lock').open('a+b') as probe:
        probe.seek(0)
        try:
            msvcrt.locking(probe.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            time.sleep(30)
            continue
        msvcrt.locking(probe.fileno(),msvcrt.LK_UNLCK,1)
    with (data/'resident-restarts.log').open('ab') as log:
        child = subprocess.Popen([sys.executable,'-B',str(root/'atlas_resident_worker.py')],cwd=root,
                       stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            monitor(child,data)
        except Exception as exc:
            log.write((str(exc)+chr(10)).encode())
            child.wait()
    time.sleep(30)

