"""Reuse verified digests of unchanged sealed files within one cadence process."""

import os
from pathlib import Path
import stat


def identity(path):
    metadata = path.lstat()
    if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != 0
            or metadata.st_mode & 0o222 or metadata.st_nlink != 1):
        return None
    if path.resolve(strict=True) != path:
        return None
    return fingerprint(metadata)


def fingerprint(metadata):
    return (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_mode,
            metadata.st_uid, metadata.st_gid, metadata.st_nlink,
            metadata.st_mtime_ns, metadata.st_ctime_ns)


def install():
    import epoch258_retry_cadence
    import publication_handoff

    original_sealed = epoch258_retry_cadence.sealed
    original_image = publication_handoff.checked_image
    digests = {}

    def sealed(path, sha=None):
        file_id = identity(path)
        prior = digests.get(path)
        if file_id is not None and prior is not None and prior[0] == file_id:
            with path.open("rb") as stream:
                assert fingerprint(os.fstat(stream.fileno())) == file_id, path
            digest = prior[1]
            assert sha is None or sha == digest, path
            return {"path": str(path), "sha256": digest}
        result = original_sealed(path, sha)
        if file_id is not None and identity(path) == file_id:
            digests[path] = (file_id, result["sha256"])
        return result

    def checked_image(binding):
        path = Path(binding["path"])
        if identity(path) is None:
            return original_image(binding)
        return sealed(path, binding["sha256"])["path"]

    epoch258_retry_cadence.sealed = sealed
    publication_handoff.checked_image = checked_image
