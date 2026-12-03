"""Verify the eighteenth epoch 143 replay and restore the next checkpoint input."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_prefix as previous
import eighteenth143_registration as registration
from seventh143_inputs import check_directory

prefix, shared = previous.prefix, previous.shared
need, read, reference, save = previous.need, previous.read, previous.reference, previous.save
PARENT, UNIT = registration.SCOPE.base, registration.SCOPE.unit
BASE = shared.RT / "epoch143-nineteenth-input-20261203-v1"
PREVIEW = dict(path=str(shared.RT / "epoch143-nineteenth-static-preview-20261203.0k82a8vv/NEXT_INTERVAL.json"),
               sha256="c2ec1d1aed09f7aece2513d7359d567713a11fa5f8c9855c73531216ad9d4c48")
ACTOR = dict(path=str(PARENT / "HELD_OWNER.json"),
             sha256="985dd728fde4be7fa931dfc4ad35a421ee13e0ab8e5f210b306db3b588ca1dce")
ARMED = dict(path=str(PARENT / "terminal-capture-v1/ARMED.json"),
             sha256="e77c6d2732ba8a2fabb04d8d44ea41e57450b1d6e6230a4fcaa9699f0fa3014d")
READER = prefix.Reader("eighteenth", BASE, 61_884_019, 61_891_315,
                       "9378e9d5ef9647fe9e3f6f346377f4d3", runtime_seconds=360, cpu_micros=250_000)
PLAN = BASE / "EIGHTEENTH_PREFIX_READER_PLAN.json"
GCS_ACCOUNT = "gce-ci@principal-lane-200702.iam.gserviceaccount.com"


def plan():
    preview, actor, armed = map(read, (PREVIEW, ACTOR, ARMED))
    need(preview["predecessor"] == ACTOR and actor["unit"] == UNIT
         and actor["producer_invocation_id"] == READER.invocation
         and preview["preceding_interface"] == actor["contract"]
         and (preview["first"], preview["last"], preview["positions"]) == (READER.last + 1, 61_898_774, 7_459)
         and preview["predecessor_progress"] == armed["bindings"]["progress"]
         and armed["producer_restarted"] is False and not preview["publication_authorized"],
         "different eighteenth replay or nineteenth successor interval")
    pair = dict(preceding_interface=actor["contract"], preceding_owner=ACTOR)
    return prefix.bound_plan(READER, PREVIEW, pair, read(preview["bootstrap"]), ARMED)


def require_owner(roster, closure):
    previous.require_owner(roster, closure, reader=READER, actor_ref=ACTOR, unit=UNIT)


def quote(api, disk, ram, cpu, **kwargs):
    intake = shared.Intake("nineteenth", READER.last, BASE, previous.PRIVATE / BASE.name, PREVIEW, READER.invocation)
    return shared.quote(api, disk, ram, cpu, owner_check=require_owner, intake=intake, **kwargs)


def prepare(scope):
    previous.published_source(__file__, previous.__file__, prefix.__file__, shared.__file__)
    check_directory(BASE, 0, 0)
    save(PLAN, scope)
    previous.settle(scope, shared.adapter(), reader=READER, plan_path=PLAN)
    accepted = prefix.verify(scope, READER, quote, wait_for_lock=True)
    return previous.restore(scope, accepted, reader=READER, preview_ref=PREVIEW,
                            next_name="nineteenth", quote_fn=quote, cpu_micros=READER.cpu_micros,
                            runtime_seconds=360, gcloud_account=GCS_ACCOUNT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "prepare"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the private checkpoint operator")
    scope = plan()
    print(json.dumps(prepare(scope) if args.mode == "prepare" else scope, sort_keys=True), flush=True)
