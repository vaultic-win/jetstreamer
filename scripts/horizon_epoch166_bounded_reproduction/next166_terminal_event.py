"""Collect epoch 166's terminal from its sealed owner after the exact PID 1 exit."""

import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
import capture_enrollment_runtime as sealed
from following_prepare import git, save

STATE = sealed.RUNTIME / "epoch166-from-72004310-20261202-v1"
UNIT = "horizon-qualify-166-from-72004310-20261202-v1.service"
INVOCATION = "b8a510e3f2b64e73ad451ae7616e9b9c"
PROVIDER = dict(
    path=str(sealed.RUNTIME / "epoch162-first-hourly-completion-20261127-v2/issued-price-v197/deployment-seal-receipt.json"),
    sha256="8bbe6e3e02d5d6f44369d71e53b1584c7d584266c2b77c54d5364dec8f045ad2",
)


def checked_route():
    source = Path(__file__).resolve()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    sealed.need(source.read_bytes() == git(repo, "show", f"{revision}:{source.relative_to(repo)}"),
                "unsigned terminal event source")
    grant, doc = sealed.document(STATE / "ACTUAL_ADMISSION_AND_PROTECTION.json")
    quote = sealed.read(doc["postguard"])
    sealed.need(quote["provider"] == PROVIDER and quote["candidate"]["invocation_id"] == INVOCATION,
                "different epoch 166 protected invocation")
    adapter = sealed.selected(PROVIDER, "next166_runtime.py")
    return adapter, grant, runpy.run_path(adapter["path"]), quote["candidate"]


def exit_event(actor):
    matches = ["/usr/bin/journalctl", "--quiet", "--no-pager", "--follow", "--lines=1", "--output=json",
               "_PID=1", "_UID=0", "_BOOT_ID=" + actor["boot_id"].replace("-", ""),
               "UNIT=" + UNIT, "INVOCATION_ID=" + INVOCATION,
               *("MESSAGE_ID=" + kind for kind in sorted(sealed.EXIT))]
    with subprocess.Popen(matches, stdout=subprocess.PIPE, text=True) as journal:
        try:
            for line in journal.stdout:
                event = json.loads(line)
                if event.get("MESSAGE_ID") in sealed.EXIT:
                    return event
        finally:
            journal.terminate()
            journal.wait(timeout=10)
    raise RuntimeError("PID 1 stopped reporting epoch 166 exit events")


def collect():
    adapter, grant, route, actor = checked_route()
    event = exit_event(actor)
    for _ in range(40):
        manager = [route["manager"](unit, periodic=unit == route["GUARD"])
                   for unit in (UNIT, route["TIMER"], route["GUARD"])]
        if all(route["drained"](row["Id"], row) for row in manager):
            break
        time.sleep(0.5)
    else:
        raise RuntimeError("epoch 166 producer and guard failed to drain")
    row = route["observe"]()
    terminal = row["terminal"]
    sealed.need(row["phase"] == "drained" and row["grant"] == grant and row["actor"] == actor
                and terminal["cursor"] == event["__CURSOR"] and terminal["result"] == event["MESSAGE_ID"],
                "different epoch 166 terminal owner")
    clean = terminal["code"] == "1" and terminal["status"] == "0" and terminal["result"] == sealed.SUCCESS
    return save(STATE / "CHECKPOINT_TERMINAL.json",
                dict(schema="horizon-166-checkpoint-terminal-event-v1", owner=row, pid1=event, adapter=adapter,
                     clean_exit=clean, independent_archive_verification_complete=False,
                     replay_launch_authorized=False, publication_authorized=False))


if __name__ == "__main__":
    sealed.need(os.geteuid() == 0 and __debug__, "use the exact terminal evidence owner")
    os.umask(0o077)
    print(json.dumps(collect(), sort_keys=True), flush=True)
