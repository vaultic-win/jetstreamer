"""Verify the closed thirteenth epoch 143 segment and restore its successor input."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_prefix as previous
import thirteenth143_registration as registration
from seventh143_inputs import check_directory

prefix, shared = previous.prefix, previous.shared
need, read, reference, save = previous.need, previous.read, previous.reference, previous.save
PARENT, UNIT = registration.BASE, registration.UNIT
BASE = shared.RT / "epoch143-fourteenth-input-20261201-v1"
PREVIEW = dict(path=str(shared.RT / "epoch143-fourteenth-preview-20261201-v1/NEXT_INTERVAL.json"),
               sha256="0673a76367c62fdf5ea5900718e824680e739f937513144b6a6abdaa71653364")
READER = prefix.Reader("thirteenth", BASE, 61_848_377, 61_855_654,
                       "60377bad1727454a85377fc9915c2e0d", runtime_seconds=360, cpu_micros=250_000)
ACTOR = dict(path=str(PARENT / "HELD_OWNER.json"),
             sha256="094b1eb51dae8116ad9a15e2d6de1d0624cdf9579c06cf4fb037c821c76f9a6a")
PLAN = BASE / "THIRTEENTH_PREFIX_READER_PLAN.json"


def plan():
    preview = read(PREVIEW)
    actor = read(ACTOR)
    hook = reference(PARENT / "terminal-capture-v1/ARMED.json")
    armed = read(hook)
    need(preview["predecessor"] == ACTOR and actor["unit"] == UNIT
         and actor["producer_invocation_id"] == READER.invocation
         and preview["preceding_interface"] == actor["contract"]
         and (preview["first"], preview["last"], preview["positions"]) == (READER.last + 1, 61_862_719, 7_065)
         and preview["predecessor_progress"] == armed["bindings"]["progress"]
         and armed["producer_restarted"] is False and not preview["publication_authorized"],
         "different thirteenth replay or fourteenth successor interval")
    pair = dict(preceding_interface=actor["contract"], preceding_owner=ACTOR)
    return prefix.bound_plan(READER, PREVIEW, pair, read(preview["bootstrap"]), hook)


def require_owner(roster, closure):
    previous.require_owner(roster, closure, reader=READER, actor_ref=ACTOR, unit=UNIT)


def quote(api, disk, ram, cpu, **kwargs):
    intake = shared.Intake("fourteenth", READER.last, BASE, previous.PRIVATE / BASE.name, PREVIEW, READER.invocation)
    return shared.quote(api, disk, ram, cpu, owner_check=require_owner, intake=intake, **kwargs)


def prepare(scope):
    previous.published_source(__file__, previous.__file__, prefix.__file__, shared.__file__)
    check_directory(BASE, 0, 0)
    save(PLAN, scope)
    previous.settle(scope, shared.adapter(), reader=READER, plan_path=PLAN)
    accepted = prefix.verify(scope, READER, quote, wait_for_lock=True)
    return previous.restore(scope, accepted, reader=READER, preview_ref=PREVIEW,
                            next_name="fourteenth", quote_fn=quote, cpu_micros=READER.cpu_micros,
                            runtime_seconds=360)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "prepare"))
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the private checkpoint operator")
    scope = plan()
    result = prepare(scope) if args.mode == "prepare" else scope
    print(json.dumps(result, sort_keys=True), flush=True)
