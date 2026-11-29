"""Bind the fourth epoch 143 replay to the corrected native tools and both drained attempts."""
import ast
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "horizon_epoch170_checkpoint_suffix")]

from following_prepare import git, need, read, reference, save, seal
from stage_adjacent_hourly170 import frozen, persist_members
from fourth143_operator import BASE, once
from fourth143_registration import LOCK, STATIC, members
from fourth143_retry import DRAIN
from fourth143_retry_packages import OPERATOR as PREVIOUS

ATTEMPT = BASE / "retry-v3"
UNIT = "horizon-qualify-143-fourth-hourly-20261128-v3.service"
GUARD = "horizon-guard-143-fourth-hourly-20261128-v3"
OLD_UNIT = "horizon-qualify-143-fourth-hourly-20261128-v1.service"
OLD_GUARD = "horizon-guard-143-fourth-hourly-20261128-v1"
CONTRACT_PATH = ATTEMPT / "contract-v1/LAUNCH_PROFILE.json"
V2_DRAIN = {
    "path": str(BASE / "retry-v2/UNRELEASED_GUARD_SCOPE_DRAIN_67caa04ff0774cc5a845db0f61d7bc97.json"),
    "sha256": "9f2dc290a0f56c3bf91438cbf113c6031b578e5db1def4e8f339939b7f5c4fa5",
}
TOOLS = {
    "path": str(ATTEMPT / "tools-v1/deployment-seal-receipt.json"),
    "sha256": "0d0c8148fb537549f3c95b0d1d3aed0ef37e3b8fa2e7edd8d06339f782cfbb03",
}
STATIC_GUARD = {
    "path": str(BASE / "retry-v3-native-static-qa/VALIDATION.json"),
    "sha256": "1460bdc26167bb1085272aa03c3494e75c12b74f6e2b38eebece185aa5717a76",
}


def deployment():
    return read(frozen(ATTEMPT / "DEPLOYMENT.json"))


def source():
    name = str(Path(__file__).resolve().relative_to(REPO))
    commit = git(REPO, "log", "-1", "--format=%H", "--", name).decode().strip()
    git(REPO, "merge-base", "--is-ancestor", commit, "origin/account-updates")
    need(git(REPO, "show", f"{commit}:{name}") == Path(__file__).read_bytes(),
         "unpublished fourth 143 native retry source")
    return commit


def native_names(text):
    return text.replace(OLD_UNIT, UNIT).replace(OLD_GUARD, GUARD)


def telemetry(text, image):
    text = native_names(text)
    text = once(text, "RECEIPTS = BASE / 'retry-v2/guard-receipts'", "RECEIPTS = BASE / 'retry-v3/guard-receipts'")
    row, = [line for line in text.splitlines() if line.startswith("IMAGE = ")]
    return once(text, row, "IMAGE = " + repr(image))


def checked_failure():
    closed = read(V2_DRAIN)
    guard = read(closed["guard_plan"])
    need(closed["schema"] == "horizon-143-fourth-retry-v2-unreleased-drain-v1"
         and closed["unit"] == guard["unit"] == OLD_UNIT
         and closed["invocation"] == guard["invocation_id"]
         and closed["cgroup_drained"] and closed["permit_absent"] and closed["output_absent"]
         and closed["refusal"] == "invalid bounded checkpoint guard scope"
         and not closed["resource_credit_bytes"], "foreign native guard scope failure")
    return closed


def launcher(text):
    body = native_names(text)
    body = once(body, "BASE = ORIGINAL / 'retry-v2'", "BASE = ORIGINAL / 'retry-v3'\nV2_DRAIN = " + repr(V2_DRAIN))
    body = once(body, '    operator = ref(BASE / "operator-v2/deployment-seal-receipt.json")', '''    rejected = read(V2_DRAIN)
    prior_plan = read(rejected["guard_plan"])
    need(rejected["schema"] == "horizon-143-fourth-retry-v2-unreleased-drain-v1"
         and rejected["unit"] == prior_plan["unit"] and rejected["invocation"] == prior_plan["invocation_id"]
         and rejected["cgroup_drained"] and rejected["permit_absent"] and rejected["output_absent"]
         and not rejected["resource_credit_bytes"]
         and not (ORIGINAL / "retry-v2/barrier/allow").exists()
         and not (ORIGINAL / "retry-v2/HELD_OWNER.json").exists()
         and contract["unreleased_guard_scope_failure"] == V2_DRAIN,
         "missing drained native guard scope refusal")
    operator = contract["operator"]
    need(ref(BASE / "operator-v3/deployment-seal-receipt.json") == operator
         and guard_seal == ''' + repr(TOOLS) + ''', "different scoped guard tool package")''')
    body = once(body, 'str(ORIGINAL / "contract-v1/LAUNCH_PROFILE.json")', 'str(BASE / "contract-v1/LAUNCH_PROFILE.json")')
    body = once(body, 'str(BASE / "operator-v2/deployment-seal-receipt.json")',
                'str(BASE / "operator-v3/deployment-seal-receipt.json")')
    body = body.replace('member(ORIGINAL / "tools-v1",', 'member(BASE / "tools-v1",')
    body = body.replace('ready["fourth_hourly143_contract"]', 'ready["fourth_hourly143_v3_contract"]')
    body = once(body, '    booking["unreleased_predecessor"] = DRAIN',
                '    booking["unreleased_predecessor"] = DRAIN\n    booking["unreleased_guard_scope_failure"] = V2_DRAIN')
    body = once(body, '         and ready["fourth_hourly143_prefix"] == booking["closure"]',
                '''         and ready["fourth_hourly143_v3_drain"] == V2_DRAIN
         and ready["fourth_hourly143_prefix"] == booking["closure"]''')
    body = once(body, '    started = guarded = released = False', '''    def guard_plan_for(invocation):
        return dict(schema="jetstreamer-horizon-standalone-guard-plan-v1", unit=UNIT,
                    invocation_id=invocation, filesystem="/home/sol", minimum_free_bytes=floor,
                    worker_root=str(RUN), maximum_worker_vmas=3_500_000,
                    maximum_root_physical_bytes=TREE, receipt_directory=str(RECEIPTS))

    # Validate the exact static scope before creating the held producer. The real invocation
    # is assigned by PID 1 and independently validated before the guard is armed.
    trial = durable(BASE / "STATIC_GUARD_PLAN.json", guard_plan_for("a" * 32))
    trial_result = json.loads(run(guard["path"], trial["path"], "--plan-sha256", trial["sha256"],
                                  "--self-sha256", guard["sha256"], "--validate-plan-only"))
    need(trial_result["validated"] and trial_result["unit"] == UNIT
         and trial_result["plan_sha256"] == trial["sha256"] and not trial_result["producer_signaled"],
         "native guard refused the exact fourth 143 retry scope")
    durable(BASE / "STATIC_GUARD_VALIDATED.json", trial_result)
    enrollment(booking)
    started = guarded = released = False''')
    old_plan = '''        guard_plan = durable(GUARD_PLAN, dict(
            schema="jetstreamer-horizon-standalone-guard-plan-v1", unit=UNIT, invocation_id=iid,
            filesystem="/home/sol", minimum_free_bytes=floor, worker_root=str(RUN),
            maximum_worker_vmas=3_500_000, maximum_root_physical_bytes=TREE, receipt_directory=str(RECEIPTS)))'''
    return once(body, old_plan, '        guard_plan = durable(GUARD_PLAN, guard_plan_for(iid))')


def stage(commit):
    rejected = checked_failure()
    old = read(STATIC)
    saved = members(PREVIOUS)
    native = read(TOOLS)
    checks = read(STATIC_GUARD)
    programs = {row["name"]: {"path": str(ATTEMPT / "tools-v1" / row["name"]), "sha256": row["sha256"]}
                for row in native["members"]}
    members(TOOLS)
    need(native["destination"] == str(ATTEMPT / "tools-v1")
         and checks["guard_sha256"] == programs["guard"]["sha256"]
         and {item["case"]:item["accepted"] for item in checks["cases"]} ==
         {"new-exact":True, "new-foreign-receipts":False, "old-attempt-refused":False, "original-contract":True}
         and not checks["live_launch"], "missing native retry scope fixture")
    templates = {
        "launch_fourth_hourly143.py": launcher(saved["launch_fourth_hourly143.py"][0].decode()),
        "capture_fourth_hourly143.py": saved["capture_fourth_hourly143.py"][0].decode(),
        "fourth143_guard.py": telemetry(saved["fourth143_guard.py"][0].decode(), programs["guard"]["sha256"]),
    }
    entries = {}
    for name, body in templates.items():
        ast.parse(body, filename=name)
        entries[name] = (body.encode(), saved[name][1])
    staging = ATTEMPT / "operator-source-v3"
    files = persist_members(staging, entries, Path(PREVIOUS["path"]).parent)
    provenance = save(ATTEMPT / "OPERATOR_V3_SOURCE.json",
                      dict(source=commit, previous=PREVIOUS, native=TOOLS, static_guard=STATIC_GUARD,
                           first_drain=DRAIN, native_scope_drain=V2_DRAIN, prior_invocation=rejected["invocation"]))
    files["SOURCE.json"] = (Path(provenance["path"]), 0o444)
    operator = seal(ATTEMPT / "operator-v3", files, ATTEMPT / "OPERATOR_V3_PLAN.json")
    original = read(old["contract"])
    need(original["unit"] == OLD_UNIT and original["guard_timer"] == OLD_GUARD + ".timer"
         and original["start_slot"] == 61_801_663 and original["last_slot"] == 61_808_486
         and not original["replay_dispatch_authorized"] and not original["archive_publication_authorized"],
         "different retained fourth interval")
    mounts = dict(original["read_only_bind_map"])
    alias = mounts.pop(original["gate"]["path"])
    need(alias == "/run/horizon143-fourth-hourly-v1/hold-143", "changed native gate alias")
    mounts[programs["hold-143"]["path"]] = alias
    contract = dict(original, unit=UNIT, guard_timer=GUARD+".timer", guard_receipts=str(ATTEMPT/"guard-receipts"),
                    gate=programs["hold-143"], guard=programs["guard"], tools_seal=TOOLS, operator=operator,
                    read_only_bind_map=mounts, unreleased_guard_scope_failure=V2_DRAIN)
    inputs = ATTEMPT / "contract-source-v3"
    inputs.mkdir(mode=0o700, exist_ok=True)
    artifact = save(inputs / CONTRACT_PATH.name, contract)
    package = seal(CONTRACT_PATH.parent, {CONTRACT_PATH.name:(Path(artifact["path"]), 0o444)},
                   ATTEMPT / "CONTRACT_V3_PLAN.json")
    bound = frozen(CONTRACT_PATH)
    need(bound["sha256"] == artifact["sha256"] and read(bound) == contract, "sealed retry contract changed")
    return save(ATTEMPT / "DEPLOYMENT.json", dict(source=commit, operator=operator, native=TOOLS,
                contract=bound, contract_seal=package, prior_contract=old["contract"], drain=V2_DRAIN,
                static_guard=STATIC_GUARD, producer_started=False))


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__ and len(sys.argv) == 1, "use the sealed deployment controller")
    os.umask(0o077)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        print(json.dumps(stage(source())))
