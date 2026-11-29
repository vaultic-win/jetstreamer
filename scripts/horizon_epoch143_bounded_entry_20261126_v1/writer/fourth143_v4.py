"""Prepare the fourth epoch 143 retry with the unit authenticated by its sealed replay node."""
import ast
import fcntl
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fourth143_v3 as prior
from following_prepare import git, need, read, save, seal
from stage_adjacent_hourly170 import frozen, persist_members
from fourth143_operator import once

ATTEMPT = prior.BASE / "retry-v4"
UNIT = prior.OLD_UNIT
GUARD = "horizon-guard-143-fourth-hourly-20261128-v4"
V3_DRAIN = {
    "path": str(prior.ATTEMPT / "NODE_SCOPE_DRAIN_28bfd1fde58e41deb67aaa72831dbfc3.json"),
    "sha256": "0021ab67e1d13126519a3025b2968a3d8e685a361a87b87677771383cc14905a",
}
TOOLS = {
    "path": str(ATTEMPT / "tools-v1/deployment-seal-receipt.json"),
    "sha256": "bc40cfda1ea84fb8b3da1c53f50ed3c15a54f9c74133ca956476a4ec5ded131e",
}
OPERATOR_PATH = ATTEMPT / "operator-v4/deployment-seal-receipt.json"
DEPLOYMENT_PATH = ATTEMPT / "DEPLOYMENT.json"


def check_drain():
    ended = read(V3_DRAIN)
    held = read(ended["held"])
    need(ended["schema"] == "horizon-143-fourth-retry-v3-node-scope-drain-v1"
         and ended["unit"] == prior.UNIT == held["unit"]
         and ended["invocation"] == held["producer_invocation_id"]
         and ended["guard_plan"] == held["guard_plan"] and ended["cgroups_drained"]
         and ended["output_absent"] and not ended["worker_progress"] and not ended["resource_credit_bytes"],
         "different drained fourth 143 node-scope failure")
    return ended


def launcher(text):
    body = text.replace(prior.UNIT, UNIT).replace(prior.GUARD, GUARD)
    body = once(body, "BASE = ORIGINAL / 'retry-v3'", "BASE = ORIGINAL / 'retry-v4'\nV3_DRAIN = " + repr(V3_DRAIN))
    body = body.replace("operator-v3/deployment-seal-receipt.json", "operator-v4/deployment-seal-receipt.json")
    body = once(body, repr(prior.TOOLS), repr(TOOLS))
    body = body.replace('ready["fourth_hourly143_v3_contract"]', 'ready["fourth_hourly143_v4_contract"]')
    body = once(body, '         and ready["fourth_hourly143_v3_drain"] == V2_DRAIN',
                '         and ready["fourth_hourly143_v4_drain"] == V3_DRAIN')
    body = once(body, '    operator = contract["operator"]', '''    stopped = read(V3_DRAIN)
    owner = read(stopped["held"])
    need(stopped["schema"] == "horizon-143-fourth-retry-v3-node-scope-drain-v1"
         and stopped["unit"] == owner["unit"] and stopped["invocation"] == owner["producer_invocation_id"]
         and stopped["guard_plan"] == owner["guard_plan"] and stopped["cgroups_drained"]
         and stopped["output_absent"] and not stopped["worker_progress"] and not stopped["resource_credit_bytes"]
         and contract["node_scope_failure"] == V3_DRAIN
         and read(contract["node_scope_contract"])["unit"] == UNIT,
         "missing exact prior native node refusal or node scope")
    operator = contract["operator"]''')
    return once(body, '    booking["unreleased_guard_scope_failure"] = V2_DRAIN',
                '    booking["unreleased_guard_scope_failure"] = V2_DRAIN\n    booking["node_scope_failure"] = V3_DRAIN')


def stage(commit):
    stopped = check_drain()
    old = prior.deployment()
    native = prior.members(TOOLS)
    info = json.loads(native["NATIVE_BUILD.json"][0])
    programs = {item["name"]: {"path": str(ATTEMPT / "tools-v1" / item["name"]), "sha256": item["sha256"]}
                for item in read(TOOLS)["members"]}
    accepted = info["validation"]["exact-retry"]
    need(accepted["accepted"] and accepted["result"]["self_sha256"] == programs["guard"]["sha256"]
         and accepted["result"]["unit"] == UNIT and not info["producer_started"]
         and all(not row["accepted"] for key, row in info["validation"].items() if key != "exact-retry"),
         "unqualified native retry guard")
    previous = prior.members(old["operator"])
    current = read(old["contract"])
    original = read(old["prior_contract"])
    need(stopped["held"]["path"] == str(prior.ATTEMPT / "HELD_OWNER.json")
         and read(stopped["held"])["contract"] == old["contract"]
         and current["node"] == original["node"] and current["node_seal"] == original["node_seal"]
         and info["original_gate"] == original["gate"] and programs["hold-143"]["sha256"] == original["gate"]["sha256"]
         and original["unit"] == UNIT and not current["archive_publication_authorized"],
         "original replay node, gate or predecessor changed")
    guard = previous["fourth143_guard.py"][0].decode().replace(prior.UNIT, UNIT).replace(prior.GUARD, GUARD)
    guard = once(guard, "RECEIPTS = BASE / 'retry-v3/guard-receipts'", "RECEIPTS = BASE / 'retry-v4/guard-receipts'")
    image, = [s for s in guard.splitlines() if s.startswith("IMAGE = ")]
    guard = once(guard, image, "IMAGE = " + repr(programs["guard"]["sha256"]))
    changes = {"launch_fourth_hourly143.py": launcher(previous["launch_fourth_hourly143.py"][0].decode()),
               "fourth143_guard.py": guard}
    names = (*changes, "capture_fourth_hourly143.py")
    files = {}
    for name in names:
        body = changes[name].encode() if name in changes else previous[name][0]
        ast.parse(body, filename=name)
        files[name] = (body, previous[name][1])
    inputs = persist_members(ATTEMPT / "operator-source-v4", files, Path(old["operator"]["path"]).parent)
    source = save(ATTEMPT / "OPERATOR_V4_SOURCE.json", dict(source=commit, native=TOOLS,
                  prior_operator=old["operator"], original_contract=old["prior_contract"], prior_drain=V3_DRAIN))
    inputs["SOURCE.json"] = (Path(source["path"]), 0o444)
    operator = seal(OPERATOR_PATH.parent, inputs, ATTEMPT / "OPERATOR_V4_PLAN.json")
    mounts = dict(current["read_only_bind_map"])
    alias = mounts.pop(current["gate"]["path"])
    need(alias == "/run/horizon143-fourth-hourly-v1/hold-143", "wrong native alias")
    mounts[programs["hold-143"]["path"]] = alias
    contract = dict(current, unit=UNIT, guard_timer=GUARD+".timer", guard_receipts=str(ATTEMPT/"guard-receipts"),
                    gate=programs["hold-143"], guard=programs["guard"], tools_seal=TOOLS, operator=operator,
                    read_only_bind_map=mounts, node_scope_contract=old["prior_contract"], node_scope_failure=V3_DRAIN)
    staging = ATTEMPT / "contract-source-v4"
    staging.mkdir(mode=0o700, exist_ok=True)
    binding = save(staging / "LAUNCH_PROFILE.json", contract)
    package = seal(ATTEMPT / "contract-v1", {"LAUNCH_PROFILE.json": (Path(binding["path"]), 0o444)},
                   ATTEMPT / "CONTRACT_V4_PLAN.json")
    sealed = frozen(ATTEMPT / "contract-v1/LAUNCH_PROFILE.json")
    need(sealed["sha256"] == binding["sha256"] and read(sealed) == contract, "sealed node-scope contract differs")
    return save(DEPLOYMENT_PATH, dict(source=commit, operator=operator, native=TOOLS, contract=sealed,
                contract_seal=package, original_contract=old["prior_contract"], prior_contract=old["contract"],
                drain=V3_DRAIN, producer_started=False))


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__ and len(sys.argv) == 1, "run the exact root deployment controller")
    os.umask(0o077)
    script = Path(__file__).resolve()
    path = str(script.relative_to(prior.REPO))
    revision = git(prior.REPO, "log", "-1", "--format=%H", "--", path).decode().strip()
    git(prior.REPO, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(git(prior.REPO, "show", f"{revision}:{path}") == script.read_bytes(), "unpublished native retry source")
    with prior.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        print(json.dumps(stage(revision)))
