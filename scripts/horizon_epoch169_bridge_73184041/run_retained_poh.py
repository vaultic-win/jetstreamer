"""Pin the retained epoch 169 file and run its footerless full PoH verifier."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

ARCHIVE = Path("/home/sol/.jetstreamer-private/epoch169-bridge-73184041-20261202-v1/v158/epoch-169-through-73238440.jet")
BUNDLE = Path(__file__).resolve().parent
VERIFIER = BUNDLE / "verify-retained-poh"
EXPECTED = (64512, 119490871, 14834148507, 1796266129727643870, 1796266129727643870, 1001, 1003, 0o600, 1)
VERIFIER_SHA = "c02179e1dd9c07d6ee887994a80778b467096717b22f065c840c631b89e83aab"

def sha(source):
    with source.open("rb") as fd:
        return hashlib.file_digest(fd,"sha256").hexdigest()

def stamp(meta):
    if not stat.S_ISREG(meta.st_mode):
        raise ValueError("archive is not a regular file")
    return (meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns,meta.st_ctime_ns,
            meta.st_uid,meta.st_gid,stat.S_IMODE(meta.st_mode),meta.st_nlink)

def require_pin(archive):
    if stamp(os.fstat(archive.fileno())) != EXPECTED or stamp(ARCHIVE.lstat()) != EXPECTED:
        raise ValueError("retained archive identity changed")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads",required=True,type=int)
    parser.add_argument("--check-only",action="store_true")
    args = parser.parse_args()
    if args.threads < 1:
        raise ValueError("threads must be positive")
    handoff = json.loads((BUNDLE/"HANDOFF.json").read_bytes())
    template = BUNDLE/"RETAINED_POH_REQUEST_TEMPLATE.json"
    if sha(template) != handoff["evidence"][template.name]["sha256"] or sha(VERIFIER) != VERIFIER_SHA:
        raise ValueError("request template or verifier digest changed")
    request = json.loads(template.read_bytes())
    if ARCHIVE.resolve(strict=True) != ARCHIVE or request["plaintext_sha256"] != "PENDING_BOOKED_PINNED_READ":
        raise ValueError("indirect archive or incompatible request template")
    flags = os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK
    with os.fdopen(os.open(ARCHIVE,os.O_RDONLY|flags),"rb",buffering=0) as archive:
        require_pin(archive)
        if args.check_only:
            print(json.dumps({"mode":"check-only","archive":str(ARCHIVE),"bytes":EXPECTED[2],
                              "verifier_sha256":VERIFIER_SHA,"threads":args.threads}))
            return
        request["plaintext_sha256"] = hashlib.file_digest(archive,"sha256").hexdigest()
        require_pin(archive)
        archive.seek(0)
        with tempfile.NamedTemporaryFile(mode="w",prefix="retained-poh-request-",suffix=".json",dir=Path.cwd()) as req:
            json.dump(request,req)
            req.flush()
            report = subprocess.check_output([str(VERIFIER),req.name],stdin=archive,
                       env=dict(os.environ,RAYON_NUM_THREADS=str(args.threads),RUST_MIN_STACK=str(64<<20)))
        require_pin(archive)
        result = json.loads(report)
        if (result["schema"] != "horizon-retained-buckets-full-poh-v1"
                or result["plaintext_sha256"] != request["plaintext_sha256"]
                or result["retained_end_slot"] != request["retained_end"]["slot"]
                or result["poh_recomputed_blocks"] != result["produced_blocks"]):
            raise ValueError("unexpected retained PoH result")
        print(json.dumps({"request":request,"result":result,"verifier_sha256":VERIFIER_SHA,
                          "archive_stamp":EXPECTED,"threads":args.threads}))

if __name__ == "__main__":
    main()
