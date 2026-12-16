"""Read consistent snapshots of Atlas evidence indexes for local integrity checks."""
import sqlite3

SOURCES = {'newspapers':'pages','pages':'pages','press':'ocr','chronology':'entries'}


class EvidenceIndexes:
    def __init__(self):
        self.open = {}

    def inspect(self,root):
        counts = {}
        for name,table in SOURCES.items():
            path = root/(name+'.sqlite')
            stat = path.stat()
            version = (stat.st_mtime_ns,stat.st_size)
            old = self.open.get(name)
            if old and old[0]==version:
                counts[name] = old[2]
                continue
            if old:
                old[1].close()
                del self.open[name]
            reader = sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
            # Retain read-only evidence indexes up to the process cache budget.
            if stat.st_size+sum(x[3] for x in self.open.values()) <= 390_000_000:
                copy = sqlite3.connect(':memory:')
                reader.backup(copy,pages=256)
                reader.close()
                resident_bytes = stat.st_size
            else:
                copy = reader
                resident_bytes = 0
            copy.execute('PRAGMA query_only=ON')
            check = copy.execute('PRAGMA quick_check(1)').fetchone()[0]
            if check!='ok':
                copy.close()
                raise ValueError(f'{name} integrity check: {check}')
            count = copy.execute('SELECT count(*) FROM '+table).fetchone()[0]
            self.open[name] = (version,copy,count,resident_bytes)
            counts[name] = count
        return counts
