"""Verify the nineteenth epoch 143 replay and restore the next checkpoint input."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_prefix as previous
import nineteenth143_registration as registration
from seventh143_inputs import check_directory

prefix, shared = previous.prefix, previous.shared
need, read, reference, save = previous.need, previous.read, previous.reference, previous.save
PARENT, UNIT = registration.SCOPE.base, registration.SCOPE.unit
BASE = shared.RT / "epoch143-twentieth-input-20261203-v1"
PREVIEW = dict(path=str(shared.RT / "epoch143-twentieth-static-preview-20261203.2je956y4/NEXT_INTERVAL.json"),
               sha256="904648ae8014c8e2e4eee411f1f25fb6ab2920d48d793017e1bbfe7211e228e0")
ACTOR = dict(path=str(PARENT / "HELD_OWNER.json"),
             sha256="e8b70f34de2c2c4c4da513afd0a7cee5fc83a3e363964bfe8ec2c3cd5bc410ea")
ARMED = dict(path=str(PARENT / "terminal-capture-v1/ARMED.json"),
             sha256="3c3eafd2136f0985024fd74281c5f929b2b7e740b0d9dec7eccbda83d3a8212e")
READER = prefix.Reader("nineteenth", BASE, 61_891_315, 61_898_774,
                       "8274fb939f2f440daf0df7b84400c1b4", runtime_seconds=360, cpu_micros=250_000)
PLAN = BASE / "NINETEENTH_PREFIX_READER_PLAN.json"
GCS_ACCOUNT = "gce-ci@principal-lane-200702.iam.gserviceaccount.com"


def plan():
    preview, actor, armed = map(read, (PREVIEW, ACTOR, ARMED))
    need(preview["predecessor"] == ACTOR and actor["unit"] == UNIT
         and actor["producer_invocation_id"] == READER.invocation
         and preview["preceding_interface"] == actor["contract"]
         and (preview["first"], preview["last"], preview["positions"]) == (READER.last + 1, 61_906_103, 7_329)
         and preview["predecessor_progress"] == armed["bindings"]["progress"]
         and armed["producer_restarted"] is False and not preview["publication_authorized"],
         "different nineteenth replay or twentieth successor interval")
    pair = dict(preceding_interface=actor["contract"], preceding_owner=ACTOR)
    return prefix.bound_plan(READER, PREVIEW, pair, read(preview["bootstrap"]), ARMED)


def require_owner(roster, closure):
    previous.require_owner(roster, closure, reader=READER, actor_ref=ACTOR, unit=UNIT)


def quote(api, disk, ram, cpu, **kwargs):
    intake = shared.Intake("twentieth", READER.last, BASE, previous.PRIVATE / BASE.name, PREVIEW, READER.invocation)
    return shared.quote(api, disk, ram, cpu, owner_check=require_owner, intake=intake, **kwargs)


def prepare(scope):
    previous.published_source(__file__, previous.__file__, prefix.__file__, shared.__file__)
    check_directory(BASE, 0, 0)
    save(PLAN, scope)
    previous.settle(scope, shared.adapter(), reader=READER, plan_path=PLAN)
    accepted = prefix.verify(scope, READER, quote, wait_for_lock=True)
    return previous.restore(scope, accepted, reader=READER, preview_ref=PREVIEW,
                            next_name="twentieth", quote_fn=quote, cpu_micros=READER.cpu_micros,
                            runtime_seconds=360, gcloud_account=GCS_ACCOUNT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "prepare"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the private checkpoint operator")
    scope = plan()
    print(json.dumps(prepare(scope) if args.mode == "prepare" else scope, sort_keys=True), flush=True)
