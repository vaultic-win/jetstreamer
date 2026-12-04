"""Verify the twentieth epoch 143 replay and restore the next checkpoint input."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_prefix as previous
import twentieth143_registration as registration
from seventh143_inputs import check_directory

prefix, shared = previous.prefix, previous.shared
need, read, reference, save = previous.need, previous.read, previous.reference, previous.save
PARENT, UNIT = registration.SCOPE.base, registration.SCOPE.unit
BASE = shared.RT / "epoch143-twentyfirst-input-20261204-v1"
PREVIEW = dict(path=str(shared.RT / "epoch143-twentyfirst-static-preview-20261204-v1/NEXT_INTERVAL.json"),
               sha256="8be0c90435b3540e841273f3f7e59d7054398f25493d018e6d20634de4071571")
ACTOR = dict(path=str(PARENT / "HELD_OWNER.json"),
             sha256="71da7d01be65360998f919e2f32b53d90220e2cd0b89a6e7c17e281c6ca4502a")
ARMED = dict(path=str(PARENT / "terminal-capture-v1/ARMED.json"),
             sha256="11363233475f2db9774cb5547786795273299b071de8be5835240959c828e92c")
READER = prefix.Reader("twentieth", BASE, 61_898_774, 61_906_103,
                       "b1b3781d84c645489aa5d99af687c67d", runtime_seconds=360, cpu_micros=250_000)
PLAN = BASE / "TWENTIETH_PREFIX_READER_PLAN.json"
GCS_ACCOUNT = "gce-ci@principal-lane-200702.iam.gserviceaccount.com"


def plan():
    preview, actor, armed = map(read, (PREVIEW, ACTOR, ARMED))
    need(preview["predecessor"] == ACTOR and actor["unit"] == UNIT
         and actor["producer_invocation_id"] == READER.invocation
         and preview["preceding_interface"] == actor["contract"]
         and (preview["first"], preview["last"], preview["positions"]) == (READER.last + 1, 61_913_346, 7_243)
         and preview["predecessor_progress"] == armed["bindings"]["progress"]
         and armed["producer_restarted"] is False and not preview["publication_authorized"],
         "different twentieth replay or twenty-first successor interval")
    signed = read(preview["signed_source"])
    terminal = read(signed["terminal_vote"])
    need(signed["bootstrap"] == preview["bootstrap"] and signed["terminal"] == preview["terminal"]
         and terminal["slot"] == preview["last"]
         and terminal["bank_hash"] == "3cBX5ggb7i2eqcMr64knsU7gF3ntxLvLt8ZYugU5ucWv"
         and terminal["last_blockhash"] == "HgbpYcCBNoM5SEQsJ7Y94nhQdtNn8o7U7inbPQbN78V4",
         "different signed next Bank or blockhash")
    pair = dict(preceding_interface=actor["contract"], preceding_owner=ACTOR)
    return prefix.bound_plan(READER, PREVIEW, pair, read(preview["bootstrap"]), ARMED)


def require_owner(roster, closure):
    previous.require_owner(roster, closure, reader=READER, actor_ref=ACTOR, unit=UNIT)


def quote(api, disk, ram, cpu, **kwargs):
    intake = shared.Intake("twentyfirst", READER.last, BASE, previous.PRIVATE / BASE.name, PREVIEW, READER.invocation)
    return shared.quote(api, disk, ram, cpu, owner_check=require_owner, intake=intake, **kwargs)


def prepare(scope):
    previous.published_source(__file__, previous.__file__, prefix.__file__, shared.__file__)
    check_directory(BASE, 0, 0)
    save(PLAN, scope)
    previous.settle(scope, shared.adapter(), reader=READER, plan_path=PLAN)
    accepted = prefix.verify(scope, READER, quote, wait_for_lock=True)
    return previous.restore(scope, accepted, reader=READER, preview_ref=PREVIEW,
                            next_name="twentyfirst", quote_fn=quote, cpu_micros=READER.cpu_micros,
                            runtime_seconds=360, gcloud_account=GCS_ACCOUNT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "prepare"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the private checkpoint operator")
    scope = plan()
    print(json.dumps(prepare(scope) if args.mode == "prepare" else scope, sort_keys=True), flush=True)
