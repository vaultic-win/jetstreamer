"""Bind a canonical real native acceptance and its compiled input maps at the current shared revision."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

V = Path("/var/lib/jetstreamer")

def checked(r, limit):
    path=Path(r["path"])
    meta=path.lstat()
    assert path.resolve()==path and path.is_file() and meta.st_uid==0 and meta.st_nlink==1
    assert not meta.st_mode&0o222 and meta.st_size<=limit and re.fullmatch("[0-9a-f]{64}",r["sha256"])
    with path.open("rb") as f:
        body=f.read()
        assert identity(os.fstat(f.fileno()))==identity(meta)
    assert identity(path.lstat())==identity(meta) and hashlib.sha256(body).hexdigest()==r["sha256"]
    return body

def identity(s):
    return s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_uid,s.st_gid,s.st_mtime_ns,s.st_ctime_ns

def verify_native(ref,tree):
    path=Path(ref["path"])
    assert path.parent.parent==V and path.name=="native-roster-release.json"
    document=json.loads(checked(ref,1<<20))
    assert document["build"]["path"]==str(path.with_name("accepted-build.json"))
    build=json.loads(checked(document["build"],32<<20))
    assert build["tests_passed"] is True and re.fullmatch("[0-9a-f]{32}",build["invocation_id"]) and int(build["invocation_id"],16)
    assert build["pid1_success"].startswith("s=") and ";b=" in build["pid1_success"]
    assert build["source_revision"]==document["source_revision"] and build["artifact"]==document["roster"]
    checked(build["artifact"],256<<20)
    git=["git","-c","safe.directory="+str(tree),"-C",str(tree)]
    tip=subprocess.check_output([*git,"rev-parse","origin/account-updates"],text=True).strip()
    subprocess.run([*git,"merge-base","--is-ancestor",build["source_revision"],tip],check=True)
    hashes=build["source_hashes"]
    assert "tools/singleton211-launch/src/native262/foundation_roster.rs" in hashes
    for rel,digest in hashes.items():
        assert hashlib.sha256(subprocess.check_output([*git,"show",tip+":"+rel])).hexdigest()==digest,rel
    return build
