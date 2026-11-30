"""Specialize the qualified fourth-interval operator for the fifth private Bank."""
import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fourth143_operator import once, section

RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
FOURTH = RT / "epoch143-fourth-hourly-20261128-v1"
BASE = RT / "epoch143-fifth-hourly-20261129-v1"
RUN = Path("/home/sol/.jetstreamer-private") / BASE.name
ALIAS = Path("/run/horizon143-fifth-hourly-v1")
UNIT = "horizon-qualify-143-fifth-hourly-20261129-v1.service"
GUARD = "horizon-guard-143-fifth-hourly-20261129-v1"
PREVIOUS = "379ae43bb99f4d03bdd925547a831ab5"
FIRST, LAST = 61_808_487, 61_818_362
GUARD_SHA = "e24c1d89e7aafa8b600481fc535d41317b9fbab1633f2da45e191f8d5a5f5b66"
GATE_SHA = "77ae89d5467be466610df602f71e7295480e279f9efd56a98c29018beb66f19a"
ACCEPTED = dict(path=str(RT/"epoch143-fifth-bootstrap-20261129-v1/FIFTH_VERIFIED_INPUTS.json"),
                sha256="1f2b52d6335b494a5b7884b9e0afbca100b43f00457dc99933f161bd8b2593cf")
PHYSICAL = dict(path=str(BASE/"physical-guard-v1/deployment-seal-receipt.json"),
                sha256="9a67841739182039b130dc83ef8b9c0daa47cfaebb6aa0a3139135002a6006e9")
GATE_PROOF = dict(path=str(BASE/"native-build-1795977134654785721/STATIC_SCOPE_QUALIFICATION.json"),
                  sha256="a5916eca004ec05e367f475aefad563d866201b149abcc3b67ddb9e991f1801f")
OLD_OPERATOR = dict(path=str(FOURTH/"operator-v1/deployment-seal-receipt.json"),
                    sha256="cd028244b4846d3e5b613a62144f1ebb7f010c35b990b3c35c9d3f5510104bc1")


def rename(source):
    return (source.replace("fourth", "fifth").replace("FOURTH", "FIFTH")
            .replace("fifth-hourly-20261128", "fifth-hourly-20261129"))


def members(prior):
    launcher = rename(prior["launch_fourth_hourly143.py"])
    launcher = once(launcher, 'entry = "whole_roster" if held else "fifth143_roster"',
                    'entry = "fifth143_held_quote" if held else "fifth143_roster"')
    launcher = once(launcher, 'and guard_seal == contract["tools_seal"]',
                    'and guard_seal == contract["guard_seal"]')
    launcher = once(launcher, 'guard = member(BASE / "tools-v1", "guard", guard_seal)',
                    'guard = member(BASE / "physical-guard-v1", "guard", guard_seal)')
    launcher = section(launcher, '    minimum = route["minimum_sibling_floor"]', '    booking_ref = durable',
                       '''    physical = quote["fifth143_physical"]
    floor = physical["inventory"]["minimum"]
    need(floor == physical["guard_floor"] and physical["candidate"] == runway + EVIDENCE
         and 0 < occupied < TREE and runway == TREE - occupied and quote["required_home"] == physical["required"],
         "the fifth runtime is not priced from its own inventory and remaining tree")
    booking["archive_inventory"] = physical["inventory"]["inventory"]
    booking["prestart_tree_physical_bytes"] = occupied
    booking["guard_floor_buffer_bytes"] = 0
''')
    launcher = once(launcher, 'filesystem="/home/sol", minimum_free_bytes=floor, worker_root=str(RUN),',
                    'filesystem="/home/sol", minimum_free_bytes=floor, archive_inventory=booking["archive_inventory"], worker_root=str(RUN),')
    launcher = once(launcher,'paid["owner"]["floor"] == floor and paid["minimum_sibling_floor"] <= floor',
                    'paid["owner"]["floor"] == floor == held["fifth143_physical"]["guard_floor"]\n'
                    '             and held["fifth143_physical"]["inventory"] == physical_budget["inventory"]')
    launcher = once(launcher,'    physical = quote["fifth143_physical"]','    physical_budget = quote["fifth143_physical"]')
    for expression in ('physical["inventory"]["minimum"]', 'physical["guard_floor"]', 'physical["candidate"]',
                       'physical["required"]', 'physical["inventory"]["inventory"]'):
        launcher = once(launcher, expression, expression.replace('physical[','physical_budget['))
    # Explicitly validate the accepted plan against the real guard before opening a producer.
    before = '    BARRIER.mkdir(mode=0o755)'
    trial = '''    fixture_plan = dict(schema="jetstreamer-horizon-standalone-guard-plan-v1", unit=UNIT,
        invocation_id="a"*32, filesystem="/home/sol", minimum_free_bytes=floor, archive_inventory=booking["archive_inventory"],
        worker_root=str(RUN), maximum_worker_vmas=3_500_000, maximum_root_physical_bytes=TREE, receipt_directory=str(RECEIPTS))
    trial = durable(BASE / "STATIC_GUARD_PLAN.json", fixture_plan)
    result = json.loads(run(guard["path"],trial["path"],"--plan-sha256",trial["sha256"],"--self-sha256",guard["sha256"],"--validate-plan-only"))
    need(result["validated"] and result["unit"]==UNIT and result["plan_sha256"]==trial["sha256"]
         and result["self_sha256"]==guard["sha256"] and not result["resource_samples_taken"], "wrong fifth guard")
    durable(BASE / "STATIC_GUARD_VALIDATED.json",result)
'''
    launcher = once(launcher, before, trial+before)
    telemetry = rename(prior["fourth143_guard.py"])
    line, = [s for s in telemetry.splitlines() if s.startswith('IMAGE = ')]
    telemetry = once(telemetry, line, "IMAGE = "+repr(GUARD_SHA))
    recorder = rename(prior["capture_fourth_hourly143.py"])
    recorder = once(recorder, "START = 61_801_663\nEND = 61_808_486", "START = 61_808_487\nEND = 61_818_362")
    recorder = once(recorder, "at slot 61801662 before replay entries", "at slot 61808486 before replay entries")
    result = {"launch_fifth_hourly143.py":launcher,"capture_fifth_hourly143.py":recorder,"fifth143_guard.py":telemetry}
    for name, body in result.items():
        ast.parse(body,filename=name)
    return result
