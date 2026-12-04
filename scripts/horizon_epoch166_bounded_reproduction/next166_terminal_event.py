"""Collect epoch 166's terminal from its sealed owner after the exact PID 1 exit."""

import argparse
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
FOLLOWING = (
    sealed.RUNTIME / "epoch166-from-72010490-20261202-v1",
    "horizon-qualify-166-from-72010490-20261202-v1.service",
    "5d5fc4bd010949a4a39235582da04d9c",
    dict(path=str(sealed.RUNTIME / "epoch162-first-hourly-completion-20261127-v2/issued-price-v202/deployment-seal-receipt.json"),
         sha256="53684fb5e77c29c945d3a300bcee7a2e3744c23f96ef801cee8c518e0d50dada"),
    "following166_runtime.py",
)


def verified_route(checkpoint=None):
    if checkpoint is None:
        from next166_enrollment import VERIFIED
        checkpoint = VERIFIED

    _, grant = sealed.document(checkpoint.state / "ACTUAL_ADMISSION_AND_PROTECTION.json")
    postguard = sealed.read(grant["postguard"])
    actor = postguard["candidate"]
    sealed.need(postguard["phase"] == "post-guard" and postguard["fits"]
                and actor["unit"] == checkpoint.unit and grant["start_intent"] == actor["start_intent"]
                and grant["resource_credit_bytes"] == 0
                and actor["producer_invocation_id"] == actor["invocation_id"],
                "different guarded epoch 166 checkpoint")
    return checkpoint.state, checkpoint.unit, actor["invocation_id"], postguard["provider"], checkpoint.member


def checked_route(state, unit, invocation, provider, member):
    source = Path(__file__).resolve()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    sealed.need(source.read_bytes() == git(repo, "show", f"{revision}:{source.relative_to(repo)}"),
                "unsigned terminal event source")
    grant, doc = sealed.document(state / "ACTUAL_ADMISSION_AND_PROTECTION.json")
    quote = sealed.read(doc["postguard"])
    actor = quote["candidate"]
    sealed.need(quote["provider"] == provider and actor["invocation_id"] == invocation and actor["unit"] == unit,
                "different epoch 166 protected invocation")
    adapter = sealed.selected(provider, member)
    route = runpy.run_path(adapter["path"])
    sealed.need(route["STATE"] == state and route["UNIT"] == unit, "different epoch 166 terminal route")
    return adapter, grant, route, actor


def exit_event(actor, unit, invocation):
    matches = ["/usr/bin/journalctl", "--quiet", "--no-pager", "--follow", "--lines=1", "--output=json",
               "_PID=1", "_UID=0", "_BOOT_ID=" + actor["boot_id"].replace("-", ""),
               "UNIT=" + unit, "INVOCATION_ID=" + invocation,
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


def collect(state, unit, invocation, provider, member):
    adapter, grant, route, actor = checked_route(state, unit, invocation, provider, member)
    event = exit_event(actor, unit, invocation)
    for _ in range(40):
        manager = [route["manager"](name, periodic=name == route["GUARD"])
                   for name in (unit, route["TIMER"], route["GUARD"])]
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
    return save(state / "CHECKPOINT_TERMINAL.json",
                dict(schema="horizon-166-checkpoint-terminal-event-v1", owner=row, pid1=event, adapter=adapter,
                     clean_exit=clean, independent_archive_verification_complete=False,
                     replay_launch_authorized=False, publication_authorized=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    routes = parser.add_mutually_exclusive_group()
    routes.add_argument("--following-checkpoint", action="store_true")
    routes.add_argument("--verified-checkpoint", action="store_true")
    routes.add_argument("--after-72022913", action="store_true")
    routes.add_argument("--after-72029823", action="store_true")
    routes.add_argument("--after-72050466", action="store_true")
    routes.add_argument("--after-72057246", action="store_true")
    routes.add_argument("--after-72064215", action="store_true")
    args = parser.parse_args()
    sealed.need(os.geteuid() == 0 and __debug__, "use the exact terminal evidence owner")
    os.umask(0o077)
    if args.after_72064215:
        from next166_enrollment import AFTER_72064215
        scope = verified_route(AFTER_72064215)
    elif args.after_72050466 or args.after_72057246:
        from next166_enrollment import AFTER_72050466, AFTER_72057246
        scope = verified_route(AFTER_72057246 if args.after_72057246 else AFTER_72050466)
    elif args.after_72022913 or args.after_72029823:
        from next166_enrollment import AFTER_72029823, AFTER_VERIFIED
        scope = verified_route(AFTER_72029823 if args.after_72029823 else AFTER_VERIFIED)
    else:
        scope = (verified_route() if args.verified_checkpoint else FOLLOWING if args.following_checkpoint
                 else (STATE, UNIT, INVOCATION, PROVIDER, "next166_runtime.py"))
    print(json.dumps(collect(*scope), sort_keys=True), flush=True)
