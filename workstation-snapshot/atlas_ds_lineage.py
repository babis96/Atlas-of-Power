"""Versioned staging ledger for world-scoped derivations in the Workstation."""
from contextlib import contextmanager
import hashlib
import json
import sqlite3

APPLICATION_ID = 0x41544453
VERSION = 1
DDL = (
    "CREATE TABLE ds_artifact(world TEXT NOT NULL,id TEXT NOT NULL,kind TEXT NOT NULL,input_sha TEXT NOT NULL,PRIMARY KEY(world,id))",
    """CREATE TABLE ds_dependency(world TEXT NOT NULL,parent TEXT NOT NULL,child TEXT NOT NULL,role TEXT NOT NULL,
       PRIMARY KEY(world,parent,child,role),CHECK(parent<>child),
       FOREIGN KEY(world,parent) REFERENCES ds_artifact(world,id),
       FOREIGN KEY(world,child) REFERENCES ds_artifact(world,id))""",
    """CREATE TRIGGER ds_no_cycle BEFORE INSERT ON ds_dependency BEGIN
        SELECT RAISE(ABORT,'derivation cycle') WHERE EXISTS(
          WITH RECURSIVE descendants(id) AS (
            SELECT NEW.child UNION SELECT d.child FROM ds_dependency d JOIN descendants p
            ON p.id=d.parent WHERE d.world=NEW.world)
          SELECT 1 FROM descendants WHERE id=NEW.parent);
       END""",
    """CREATE TRIGGER ds_immutable_edge BEFORE UPDATE ON ds_dependency BEGIN
       SELECT RAISE(ABORT,'replace derivation edges via a new artifact'); END""",
)


def migrate(connection,dry_run=False):
    if connection.in_transaction:
        raise ValueError('Migration requires its own transaction')
    connection.execute('PRAGMA foreign_keys=ON')
    connection.execute('BEGIN IMMEDIATE')
    try:
        version=connection.execute('PRAGMA user_version').fetchone()[0]
        owner=connection.execute('PRAGMA application_id').fetchone()[0]
        if (owner,version)==(APPLICATION_ID,VERSION):
            for name in ('ds_artifact','ds_dependency','ds_no_cycle','ds_immutable_edge'):
                if not connection.execute('SELECT 1 FROM sqlite_schema WHERE name=?',(name,)).fetchone():
                    raise ValueError('Incomplete staging schema')
        else:
            if owner or version or connection.execute('SELECT 1 FROM sqlite_schema LIMIT 1').fetchone():
                raise ValueError('Unrecognized staging database')
            for statement in DDL:
                connection.execute(statement)
            connection.execute(f'PRAGMA application_id={APPLICATION_ID}')
            connection.execute(f'PRAGMA user_version={VERSION}')
        if dry_run:
            connection.rollback()
        else:
            connection.commit()
    except BaseException:
        connection.rollback()
        raise


def fingerprint(world,kind,config,dependencies):
    if not world or not kind:
        raise ValueError('World and artifact kind required')
    normalized=set()
    for parent_world,parent_id,role in dependencies:
        if parent_world!=world or not parent_id or not role:
            raise ValueError('Invalid or cross-world dependency')
        normalized.add((parent_id,role))
    raw=json.dumps([world,kind,config,sorted(normalized)],sort_keys=True,allow_nan=False,
                   separators=(',',':'),ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()


def derive(connection,world,kind,config,dependencies):
    dependencies=tuple(dependencies)
    key=fingerprint(world,kind,config,dependencies)
    if not connection.execute('PRAGMA foreign_keys').fetchone()[0]:
        raise ValueError('Foreign-key enforcement is required')
    with connection:
        connection.execute('INSERT OR IGNORE INTO ds_artifact VALUES(?,?,?,?)',(world,key,kind,key))
        connection.executemany('INSERT OR IGNORE INTO ds_dependency VALUES(?,?,?,?)',
                               [(world,parent,key,role) for _,parent,role in dependencies])
    return key


def affected(connection,world,changed):
    return [r[0] for r in connection.execute("""WITH RECURSIVE stale(id) AS (
        SELECT child FROM ds_dependency WHERE world=? AND parent=? UNION
        SELECT d.child FROM ds_dependency d JOIN stale s ON d.parent=s.id WHERE d.world=?)
        SELECT id FROM stale ORDER BY id""",(world,changed,world))]
