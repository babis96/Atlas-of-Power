"""Build a case export from content-addressed Workstation objects and explicit rights decisions."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import zipfile


@dataclass(frozen=True)
class SourceGrant:
    digest: str
    permission: str
    citation: str
    rights_reference: str


def export_objects(data, grants, destination):
    """Write a new ZIP. Unknown rights, conflicting grants, unsafe paths and changed bytes abort."""
    import os
    import tempfile
    root=(Path(data)/'objects').resolve(strict=True)
    by_hash={}
    for grant in grants:
        if not re.fullmatch('[a-f0-9]{64}',grant.digest):
            raise ValueError('Invalid content identifier')
        if grant.permission!='redistribute' or not grant.citation.strip() or not grant.rights_reference.strip():
            raise PermissionError('Missing source redistribution grant or attribution')
        if grant.digest in by_hash and by_hash[grant.digest]!=grant:
            raise ValueError('Conflicting grants')
        by_hash[grant.digest]=grant
    if not by_hash:
        raise ValueError('Empty export')
    destination=Path(destination)
    with tempfile.NamedTemporaryFile(dir=destination.parent,delete=False) as handle:
        temp=Path(handle.name)
    try:
        manifest=[]
        with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for digest,grant in sorted(by_hash.items()):
                path=(root/digest[:2]/digest).resolve(strict=True)
                if not path.is_relative_to(root) or not path.is_file():
                    raise ValueError('Object outside content store')
                checksum=hashlib.sha256()
                with path.open('rb') as src,archive.open('objects/'+digest,'w') as dst:
                    while chunk:=src.read(1024*1024):
                        checksum.update(chunk)
                        dst.write(chunk)
                if checksum.hexdigest()!=digest:
                    raise ValueError('Object digest mismatch')
                manifest.append(dict(sha256=digest,citation=grant.citation,rights_reference=grant.rights_reference))
            archive.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False))
        os.link(temp,destination)
    finally:
        temp.unlink(missing_ok=True)
