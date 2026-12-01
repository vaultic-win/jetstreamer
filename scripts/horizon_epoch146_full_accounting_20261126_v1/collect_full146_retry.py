"""Collect anchored full PoH and exact PID 1 terminal evidence for epoch 146."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from retry_full146_verifier import RETRY, UNIT, git, need, read, reference, save

DISPATCH = dict(path=str(RETRY / "DISPATCH.json"),
                sha256="c674fd9de89011c03e2870e690f7ee2ed8859c2d7dedcd3b642f593b17ecdff1")
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
FAILURE = "98e322203f7a4ed290d09fe03c09fe15"
INVOCATION = "0930d9b84a194d44aeea961c9a4cffef"


def scope():
    dispatch = read(DISPATCH)
    intent = read(dispatch["intent"])
    candidate = read(intent["candidate"])
    owner = dispatch["native"]
    archive = candidate["archive"]
    status = Path(archive["path"]).lstat()
    need(owner["Id"] == intent["unit"] == candidate["unit"] == UNIT and owner["InvocationID"] == INVOCATION
         and candidate["required_positions"] == 432_000 and candidate["preserved_boundary"]
         == dict(previous_slot=63_071_999, terminal_slot=63_503_999)
         and candidate["reader"] == reference(candidate["reader"]["path"])
         and (status.st_dev, status.st_ino, status.st_size, status.st_mtime_ns, status.st_ctime_ns)
         == tuple(archive[field] for field in ("device", "inode", "bytes", "mtime_ns", "ctime_ns"))
         and Path(archive["sidecar"]).read_text() == f"{archive['sha256']}  {Path(archive['path']).name}\n",
         "changed epoch 146 verifier, archive, or anchor")
    return candidate


def collect(candidate, event):
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    need((event["_PID"], event["_UID"], event["UNIT"], event["INVOCATION_ID"], event["_BOOT_ID"])
         == ("1", "0", UNIT, INVOCATION, boot), "different terminal manager event")
    need(event["MESSAGE_ID"] == SUCCESS, "the exact epoch 146 verifier did not exit successfully")
    group = Path("/sys/fs/cgroup/system.slice") / UNIT
    deadline = time.monotonic() + 20
    while group.exists() and time.monotonic() < deadline:
        time.sleep(0.25)
    need(not group.exists(), "the full verifier is still draining")
    stdout = RETRY / "full.stdout"
    body = stdout.read_text()
    argv = candidate["argv"]
    anchor = argv[argv.index("--anchor")+1:argv.index("--anchor")+3]
    terminal = argv[argv.index("--expected-terminal")+1:argv.index("--expected-terminal")+3]
    need(re.findall(r"(?m)^  slot frames visited: ([0-9,]+)$", body) == ["432,000"]
         and re.findall(r"(?m)^  slots \(blk\+skipped\): ([0-9,]+)$", body) == ["432,000"]
         and "RESULT: OK: every block's PoH recomputes to its stored blockhash and the chain links cleanly from the anchor." in body
         and f"chain anchor:        slot={anchor[0]} blockhash={anchor[1]}" in body
         and f"CANONICAL TERMINAL OK: expected slot={terminal[0]} blockhash={terminal[1]}," in body,
         "full coverage, anchored PoH, or canonical terminal was not proved")
    need(scope() == candidate, "the archive or reader changed during terminal collection")
    return save(RETRY / "FULL_POH_COMPLETE.json", dict(epoch=146, dispatch=DISPATCH, pid1=event,
                archive=candidate["archive"], reader=candidate["reader"], qualification=candidate["qualification"],
                verified_positions=432_000, anchor=anchor, terminal=terminal, stdout=reference(stdout),
                stderr=reference(RETRY / "full.stderr"), archive_publication_authorized=False))


def wait(candidate):
    args = ["journalctl", "--quiet", "--no-pager", "--follow", "--lines=1", "--output=json",
            "_PID=1", "_UID=0", "UNIT="+UNIT, "INVOCATION_ID="+INVOCATION,
            "MESSAGE_ID="+SUCCESS, "MESSAGE_ID="+FAILURE]
    with subprocess.Popen(args, text=True, stdout=subprocess.PIPE) as journal:
        try:
            raw = journal.stdout.readline()
            need(raw, "no terminal event for the exact verifier")
        finally:
            journal.terminate()
    return collect(candidate, json.loads(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "wait"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the terminal receipt owner")
    os.umask(0o077)
    candidate = scope()
    if args.mode == "wait":
        repo = HERE.parents[1]
        revision = git(repo, "rev-parse", "HEAD").decode().strip()
        git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
        path = Path(__file__).resolve()
        need(path.read_bytes() == git(repo, "show", f"{revision}:{path.relative_to(repo)}"), "unpublished terminal collector")
        result = wait(candidate)
    else:
        result = dict(unit=UNIT, invocation=INVOCATION, dispatch=DISPATCH, required_positions=candidate["required_positions"])
    print(json.dumps(result, sort_keys=True), flush=True)
