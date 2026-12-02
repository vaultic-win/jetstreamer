"""Exercise the registered retry observer against the accepted unarmed terminal."""
import argparse
import copy
import importlib
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import retry73868047_receiver as receiver
from following_prepare import need, read, reference

BASE = receiver.ROOT.parent
WRITERS = BASE / "survivor172-cadence-20261122-v1"
PARENT = WRITERS / "tools-cold168-retry5-failed166-v177-entry146"
SAMPLE = BASE / "root001808-live166167170-20261202-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"


def refused(check, message):
    try:
        check()
    except ValueError as error:
        need(message in str(error), f"unexpected refusal: {error}")
        return
    raise ValueError("invalid input passed: "+message)


def exercise(route, fleet):
    layout = route.interface()
    contract = route.contract
    old = fleet[route.FIELD]
    config = read(fleet["sole_next_observer"])
    need(layout["first_new_slot"] == 73_868_048 and layout["last"] == 73_871_796
         and contract.checkpoint(layout) == layout["retained_comparison"]
         and contract.require_failed(old) == old and route.INTERFACE == receiver.SCOPE
         and route.gap.ACTOR == Path(layout["actor_path"])
         and route.gap.ENROLLMENT == Path(layout["enrollment_path"])
         and route.gap.RELEASE == Path(layout["release_path"])
         and route.retained_population(fleet, config) == old and route.history_config(fleet, config) == config
         and route.legacy_fleet(fleet) == fleet, "incorrect pre-registration projection")
    for key, value in (("interface", receiver.SCOPE), ("phase", "worker"), ("release", receiver.DRAIN),
                       ("native_terminal", {}), ("actor_ref", {}), ("observer_config", {}), ("transaction_replay_claimed", True)):
        refused(lambda: contract.require_failed(dict(old, **{key:value})), "lost the exact unarmed")

    # Model the first observation after admission, then read that retry row on the next cycle.
    new = dict(old, phase="held", actor_ref={"path":layout["actor_path"],"sha256":"1"*64},
               interface=receiver.SCOPE, transaction_replay_claimed=False)
    next_fleet = copy.deepcopy(fleet)
    context = SimpleNamespace(fleet=fleet)
    with patch.object(route.gap, "ACTOR") as actor_path, patch.object(route.gap,"observe",return_value=new) as observe:
        actor_path.exists.return_value = True
        need(route.observe(context,old,None) == new and context.retry73868047_previous == old,
             "first retry observation did not preserve original")
        observe.assert_called_once_with(context,None,None)
    route.install(next_fleet,new,context.retry73868047_previous)
    need(next_fleet[route.FAILED_FIELD] == old and next_fleet[route.FIELD] == new
         and next_fleet["actual_active_private_diagnostics"] == fleet["actual_active_private_diagnostics"]+[new]
         and next_fleet["active_producer_count"] == fleet["active_producer_count"]+1
         and route.legacy_fleet(next_fleet)[route.FIELD] == old, "duplicate or lost retry assignment")
    refused(lambda: route.install(next_fleet,new,old), "duplicate private epoch 170 owner")
    bad = dict(next_fleet, **{route.FAILED_FIELD: dict(old, release=receiver.DRAIN)})
    refused(lambda:route.legacy_fleet(bad), "lost the exact unarmed")
    # The native actor reader must reject the original invocation even with the new interface.
    with patch.object(route.gap, "bound", return_value=new["actor_ref"]), \
         patch.object(route.gap, "checked", return_value=dict(old["actor"],interface=receiver.SCOPE)):
        refused(route.gap.read_actor,"foreign bounded epoch 170 actor")
    return dict(interface=receiver.SCOPE, drain=receiver.DRAIN, first=layout["first_new_slot"], last=layout["last"],
                original_invocation=old["actor"]["producer_invocation_id"], separate_retry_actor=True,
                retained_terminal=True, single_counted_retry=True, foreign_refusals=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fleet", type=Path, default=SAMPLE)
    args=parser.parse_args()
    need(__debug__ and os.geteuid()==0,"use the evidence owner")
    runpy.run_path(str(PARENT/"status_cycle.py"))
    with tempfile.TemporaryDirectory() as temp:
        for name,(body,_) in receiver.members().items():
            (Path(temp)/name).write_bytes(body)
        sys.path.insert(0,temp)
        try:
            module = importlib.import_module("retry73868047_status")
            need(Path(module.__file__).parent == Path(temp) and Path(module.contract.__file__).parent == Path(temp)
                 and Path(module.gap.__file__).parent == Path(temp), "foreign fixture observer")
            head=reference(args.fleet)
            print(json.dumps(dict(exercise(module, read(head)), fleet=head),sort_keys=True))
        finally:
            del sys.path[0]


if __name__ == "__main__":
    main()
