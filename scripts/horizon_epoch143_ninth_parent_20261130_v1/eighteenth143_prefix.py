"""Verify the seventeenth epoch 143 replay and restore the next checkpoint input."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_prefix as previous
import seventeenth143_registration as registration
from seventh143_inputs import check_directory

prefix, shared = previous.prefix, previous.shared
need, read, reference, save = previous.need, previous.read, previous.reference, previous.save
PARENT, UNIT = registration.SCOPE.base, registration.SCOPE.unit
BASE = shared.RT / "epoch143-eighteenth-input-20261203-v1"
PREVIEW = dict(path=str(shared.RT / "epoch143-eighteenth-preview-20261203-v1/NEXT_INTERVAL.json"),
               sha256="40033138bd15e87c7574ec5ed987283f28c2d4ad47583b51ea53d33c3ef02fe8")
ACTOR = dict(path=str(PARENT / "HELD_OWNER.json"),
             sha256="27910a17c05902ca9bf863fb9786b16cfd776a6a6cb1def86189f4e4185c0b48")
ARMED = dict(path=str(PARENT / "terminal-capture-v1/ARMED.json"),
             sha256="d0603746612bd60ed08de30b1887f6f4529d51bf98504e381f82710aa9977213")
READER = prefix.Reader("seventeenth", BASE, 61_877_090, 61_884_019,
                       "51480f87c8ab488abd70d6eb566ce2d1", runtime_seconds=360, cpu_micros=250_000)
PLAN = BASE / "SEVENTEENTH_PREFIX_READER_PLAN.json"
GCS_ACCOUNT = "gce-ci@principal-lane-200702.iam.gserviceaccount.com"


def plan():
    preview, actor, armed = map(read, (PREVIEW, ACTOR, ARMED))
    need(preview["predecessor"] == ACTOR and actor["unit"] == UNIT
         and actor["producer_invocation_id"] == READER.invocation
         and preview["preceding_interface"] == actor["contract"]
         and (preview["first"], preview["last"], preview["positions"]) == (READER.last + 1, 61_891_315, 7_296)
         and preview["predecessor_progress"] == armed["bindings"]["progress"]
         and armed["producer_restarted"] is False and not preview["publication_authorized"],
         "different seventeenth replay or eighteenth successor interval")
    pair = dict(preceding_interface=actor["contract"], preceding_owner=ACTOR)
    return prefix.bound_plan(READER, PREVIEW, pair, read(preview["bootstrap"]), ARMED)


def require_owner(roster, closure):
    previous.require_owner(roster, closure, reader=READER, actor_ref=ACTOR, unit=UNIT)


def quote(api, disk, ram, cpu, **kwargs):
    intake = shared.Intake("eighteenth", READER.last, BASE, previous.PRIVATE / BASE.name, PREVIEW, READER.invocation)
    return shared.quote(api, disk, ram, cpu, owner_check=require_owner, intake=intake, **kwargs)


def prepare(scope):
    previous.published_source(__file__, previous.__file__, prefix.__file__, shared.__file__)
    check_directory(BASE, 0, 0)
    save(PLAN, scope)
    previous.settle(scope, shared.adapter(), reader=READER, plan_path=PLAN)
    accepted = prefix.verify(scope, READER, quote, wait_for_lock=True)
    return previous.restore(scope, accepted, reader=READER, preview_ref=PREVIEW,
                            next_name="eighteenth", quote_fn=quote, cpu_micros=READER.cpu_micros,
                            runtime_seconds=360, gcloud_account=GCS_ACCOUNT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "prepare"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the private checkpoint operator")
    scope = plan()
    print(json.dumps(prepare(scope) if args.mode == "prepare" else scope, sort_keys=True), flush=True)
