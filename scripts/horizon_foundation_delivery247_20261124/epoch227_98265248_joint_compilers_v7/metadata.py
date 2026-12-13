"""Immutable receipt reads. Importing this module touches no live state."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat


def fingerprint(st):
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns,
            st.st_uid, st.st_gid, st.st_mode)


def checked(path, document=False):
    p = Path(path)
    assert p.is_absolute() and p.resolve(strict=True) == p
    a = p.lstat()
    before = fingerprint(a)
    if document:
        assert a.st_uid == 0 and not a.st_mode & 0o222 and a.st_size <= 32 << 20
        assert p.suffix == '.json'
    with os.fdopen(os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), 'rb') as stream:
        assert fingerprint(os.fstat(stream.fileno())) == before
        if document:
            raw = stream.read((32 << 20) + 1)
            assert len(raw) == a.st_size
            digest = hashlib.sha256(raw).hexdigest()
        else:
            raw = None
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        assert fingerprint(os.fstat(stream.fileno())) == before
    assert fingerprint(p.lstat()) == before
    return dict(path=str(p), sha256=digest), raw


def reference(path):
    return checked(path)[0]


def bound(r):
    assert set(r) == {'path', 'sha256'}
    assert re.fullmatch('[0-9a-f]{64}', r['sha256']) and int(r['sha256'], 16)
    actual, data = checked(r['path'], True)
    assert actual == r, r['path']
    return json.loads(data)
