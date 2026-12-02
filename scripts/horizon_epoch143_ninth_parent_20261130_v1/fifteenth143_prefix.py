"""Verify the closed fourteenth epoch 143 segment and restore its successor input."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_prefix as previous
import fourteenth143_registration as registration
from seventh143_inputs import check_directory

prefix, shared = previous.prefix, previous.shared
need, read, reference, save = previous.need, previous.read, previous.reference, previous.save
PARENT, UNIT = registration.BASE, registration.UNIT
BASE = shared.RT / "epoch143-fifteenth-input-20261202-v1"
PREVIEW = dict(path=str(shared.RT / "epoch143-fifteenth-preview-20261202-v1/NEXT_INTERVAL.json"),
               sha256="e33f9acf353ab25324f43ab489364f442ed55db84868ec58f543f7a70ef6a8ad")
READER = prefix.Reader("fourteenth", BASE, 61_855_654, 61_862_719,
                       "fce105014f814f18bf81058b1ddb211f", runtime_seconds=360, cpu_micros=250_000)
ACTOR = dict(path=str(PARENT / "HELD_OWNER.json"),
             sha256="72b4e15c3269ca2124cf38dde02cbc333dbc7344751cc11b2e82db2d8f290638")
PLAN = BASE / "FOURTEENTH_PREFIX_READER_PLAN.json"


def plan():
    preview = read(PREVIEW)
    actor = read(ACTOR)
    hook = reference(PARENT / "terminal-capture-v1/ARMED.json")
    armed = read(hook)
    need(preview["predecessor"] == ACTOR and actor["unit"] == UNIT
         and actor["producer_invocation_id"] == READER.invocation
         and preview["preceding_interface"] == actor["contract"]
         and (preview["first"], preview["last"], preview["positions"]) == (READER.last + 1, 61_869_844, 7_125)
         and preview["predecessor_progress"] == armed["bindings"]["progress"]
         and armed["producer_restarted"] is False and not preview["publication_authorized"],
         "different fourteenth replay or fifteenth successor interval")
    pair = dict(preceding_interface=actor["contract"], preceding_owner=ACTOR)
    return prefix.bound_plan(READER, PREVIEW, pair, read(preview["bootstrap"]), hook)


def require_owner(roster, closure):
    previous.require_owner(roster, closure, reader=READER, actor_ref=ACTOR, unit=UNIT)


def quote(api, disk, ram, cpu, **kwargs):
    intake = shared.Intake("fifteenth", READER.last, BASE, previous.PRIVATE / BASE.name, PREVIEW, READER.invocation)
    return shared.quote(api, disk, ram, cpu, owner_check=require_owner, intake=intake, **kwargs)


def prepare(scope):
    previous.published_source(__file__, previous.__file__, prefix.__file__, shared.__file__)
    check_directory(BASE, 0, 0)
    save(PLAN, scope)
    previous.settle(scope, shared.adapter(), reader=READER, plan_path=PLAN)
    accepted = prefix.verify(scope, READER, quote, wait_for_lock=True)
    return previous.restore(scope, accepted, reader=READER, preview_ref=PREVIEW,
                            next_name="fifteenth", quote_fn=quote, cpu_micros=READER.cpu_micros,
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
