"""Stage the private epoch 166 gate, guard and owner through slot 72,064,215."""

import argparse
from functools import partial
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import stage_72057246 as prior
from capture_enrollment_runtime import RUNTIME
from following_prepare import git, need, read, reference, save
from next166_bootstrap import SCOPES
from next_checkpoint166_72057246_inputs import PREVIEW, proposal
from next_checkpoint166_72057246_restore import BOOT, END, UNIT, WORKER_CAP

WORKSPACE = HERE.parents[1]
BASE = prior.PRIVATE / "anza-epoch166-72064215-controller-build-v1"
OLD_BASE = prior.PRIVATE / "anza-epoch166-72057246-controller-build-v1"
STATE = RUNTIME / "epoch166-from-72057246-20261204-v1"
GUARD_STATE = RUNTIME / "epoch166-from-72057246-guard-20261204-v1"
TREE = SCOPES[BOOT].staging.with_name("bounded-from-72057246-20261204-v1")
GUARD_SOURCE = Path("scripts/horizon_cold166_20261120_v1/guard")
PLAN_PATH = BASE / "NATIVE_PLAN.json"
PREVIOUS_UNIT = "horizon-qualify-166-from-72050466-20261203-v1.service"
PREVIOUS_GUARD = RUNTIME / "epoch166-from-72050466-guard-20261203-236g-v1/GUARD_QUALIFIED.json"
PREVIOUS_GUARD_SHA = "6e899194d0879403998925632728fb667246a00d5bc044729ead7075f542a3d1"
BUILDS = {
    "gate": (OLD_BASE / "gate/GATE_BUILD.json",
             "07a2202d1ed90135f9aa24302910ff92609ef3a9fb9a1b605c2f913ca51903cd"),
    "guard": (OLD_BASE.with_name(OLD_BASE.name + "-236g-v1") / "guard/GUARD_BUILD.json",
              "451b5a009ea514f2bd94bc04af454f0a1f9763de3cdba6eaa099fbb03ff03815"),
    "owner": (OLD_BASE.with_name(OLD_BASE.name + "-236g-v1") / "owner/OWNER_BUILD.json",
              "e0733a17aecd6a5946a2762d5a827a098904f69f6e24cfbe513569733c945bf5"),
}
CHANGED = {
    "scripts/horizon_epoch166_bounded_reproduction/admission.rs",
    "scripts/horizon_epoch166_bounded_reproduction/gate.rs",
    "scripts/horizon_epoch166_bounded_reproduction/next_checkpoint.rs",
    "scripts/horizon_epoch166_guard_recovery_20261121_v1/incident_guard.rs",
}
DIGEST_PATHS = {
    "HORIZON166_CAPTURE_ROOT_SHA256": STATE / "SUCCESSOR_ROOT.json",
    "HORIZON166_CAPTURE_INPUT_SHA256": STATE / "sealed/deployment-seal-receipt.json",
    "HORIZON166_CAPTURE_GUARD_SHA256": GUARD_STATE / "GUARD_QUALIFIED.json",
    "HORIZON166_CAPTURE_LOG_SHA256": STATE / "OBSERVER_LOG_PREPARED.json",
    "HORIZON166_NEXT_ADMISSION_INPUTS_SHA256": STATE / "ADMISSION_INPUTS.json",
}


def checked_role(role, template, revision, names, changed):
    path, digest = BUILDS[role]
    evidence = dict(path=str(path), sha256=digest)
    build = read(evidence)
    booking = read(build["booking"])
    old_output, output = path.parent, BASE / role
    old_source = prior.REPO if role == "gate" else prior.PRIVATE / "anza-166-72057246-236g-source-20261203"
    member = Path(template["entry"]["path"]).relative_to(prior.REPO)
    old_entry, entry = old_source / member, WORKSPACE / member
    old_cfg = prior.ROLE_CFG[role]
    cfg = old_cfg.replace("72050466", str(BOOT))
    expected_inputs = {str(Path(pin["path"]).relative_to(prior.REPO)) for pin in template["sources"]}
    prior_inputs = {str(Path(name).relative_to(old_source))
                    for name in prior.compiled_sources(old_output / (role + ".d"))}
    need(prior_inputs == expected_inputs, "different retained " + role + " compiler depfile")
    prior_revision = prior.NATIVE_REVISION if role == "gate" else booking["compiled_revision"]
    need(build["pid1"]["MESSAGE_ID"] == prior.SUCCESS and build["pid1"]["INVOCATION_ID"] == build["invocation"]
         and build["pid1"]["UNIT"] == booking["unit"] and prior_revision == build["source"]
         and booking["plan"] == prior.PLAN and booking["role"] == role and booking["compilation_only"]
         and not build["replay_started"] and build["product"] == reference(build["product"]["path"])
         and build["worker"] == template["worker"] == reference(template["worker"]["path"])
         and f"{template['expected_passes']} passed; 0 failed" in build["tests"],
         "different successful predecessor " + role + " build")
    sources = []
    for name in sorted(prior_inputs):
        old, new = old_source / name, WORKSPACE / name
        old_bytes, new_bytes = old.read_bytes(), new.read_bytes()
        need(old_bytes == git(WORKSPACE, "show", f"{build['source']}:{name}"),
             "changed retained compiler input " + name)
        if revision is not None:
            need(new_bytes == git(WORKSPACE, "show", f"{revision}:{name}"),
                 "different published compiler input " + name)
        if old_bytes != new_bytes:
            need(name in CHANGED, "unreviewed compiled source change " + name)
            changed.add(name)
        sources.append(reference(new))

    dependencies = {pin["path"]: pin for pin in template["native_inputs"]}
    commands = []
    for argv in build["commands"]:
        externs = {value.split("=", 1)[1] for flag, value in zip(argv, argv[1:]) if flag == "--extern"}
        need(argv.count(str(old_entry)) == 1 and old_cfg in argv and cfg not in argv
             and {argv[0], *externs} == set(dependencies), "different retained compiler flags or bindings")
        command = [value.replace(str(old_output) + "/", str(output) + "/") for value in argv]
        index = command.index(str(old_entry))
        command[index:index + 1] = ["--cfg", cfg, str(entry)]
        commands.append(command)
    need(len(commands) == 2 and "--test" in commands[0] and "--test" not in commands[1]
         and all(reference(path) == pin for path, pin in dependencies.items()),
         "different compiler or native libraries")
    need(booking["dynamic"].keys() == template["required_fresh_digest_files"].keys(),
         "different predecessor compiler digest inputs")
    test_command = [value.replace(template["output"] + "/", str(output) + "/")
                    for value in template["test_command"]]
    return dict(
        commands=commands, sources=sources, output=str(output), test_command=test_command,
        unit=f"horizon-control-native-checkpoint-{role}-72057246-20261204-v1.service",
        qualified_compiler=evidence, worker=build["worker"], native_inputs=template["native_inputs"],
        product=template["product"], expected_passes=template["expected_passes"],
        canonical_snapshot_names=names, environment=dict(template["environment"], TMPDIR=str(output / "tmp")),
        required_fresh_digest_files={key: str(DIGEST_PATHS[key]) for key in booking["dynamic"]},
    )


def guard_fixtures():
    old = read(dict(path=str(PREVIOUS_GUARD), sha256=PREVIOUS_GUARD_SHA))
    accepted = old["cases"]["exact"]
    template = read(accepted["plan"])
    need(accepted["result"]["validated"] and accepted["result"]["unit"] == PREVIOUS_UNIT
         and template["unit"] == PREVIOUS_UNIT and template["maximum_root_physical_bytes"] == WORKER_CAP,
         "different qualified predecessor guard cap or scope")
    exact = dict(template, unit=UNIT, receipt_directory=str(STATE / "guard-receipts"))
    alternatives = {
        "exact": {},
        "prior-unit": {"unit": PREVIOUS_UNIT},
        "wrong-receipt-root": {"receipt_directory": str(STATE / "invalid-receipts")},
        "below-raw-floor": {"minimum_free_bytes": template["minimum_free_bytes"] - 1},
        "over-cap": {"maximum_root_physical_bytes": WORKER_CAP + 1},
        "legacy-cap": {"maximum_root_physical_bytes": 288 << 30},
    }
    result = {}
    for name, overrides in alternatives.items():
        path = BASE / "guard-qualification" / f"STATIC_{name}.json"
        result[name] = dict(
            expected_exit=int(name != "exact"), plan=exact | overrides, path=str(path),
            argv=[str(GUARD_STATE / "tools/guard"), str(path), "--plan-sha256", "{plan_sha256}",
                  "--self-sha256", "{guard_sha256}", "--validate-plan-only"],
        )
    return result


def native_plan(revision=None):
    _, objects = proposal()
    names = [Path(obj["name"]).name for obj in objects]
    old = read(prior.PLAN)
    changed = set()
    roles = {role: checked_role(role, template, revision, names, changed)
             for role, template in old["roles"].items()}
    need(changed == CHANGED, "different compiled scope for the successor")
    guard_revision = read(roles["guard"]["qualified_compiler"])["source"]
    manifest = GUARD_SOURCE / "Cargo.toml"
    locked = GUARD_SOURCE / "Cargo.lock"
    old_manifest = git(WORKSPACE, "show", f"{guard_revision}:{manifest}")
    inherited = b'epoch166-after-72050466=["epoch166-after-72043593"]\n'
    successor = b'epoch166-after-72057246=["epoch166-after-72050466"]\n'
    need(old_manifest.count(inherited) == 1
         and (WORKSPACE / manifest).read_bytes() == old_manifest.replace(inherited, inherited + successor)
         and (WORKSPACE / locked).read_bytes() == git(WORKSPACE, "show", f"{guard_revision}:{locked}"),
         "the guard feature inheritance or locked dependencies differ")
    member = HERE / UNIT
    if revision is not None:
        need(member.read_bytes() == git(WORKSPACE, "show", f"{revision}:{member.relative_to(WORKSPACE)}"),
             "different published successor producer unit")
    guard = UNIT.replace("-qualify-", "-guard-", 1)
    return dict(source=revision, producer=UNIT, producer_member=reference(member),
                preview=PREVIEW, root=str(STATE), guard_runtime=str(GUARD_STATE), intake=str(SCOPES[BOOT].state),
                guard_service=guard, guard_timer=guard.removesuffix(".service") + ".timer",
                roles=roles, guard_fixture_cases=guard_fixtures(), booked_build=old["booked_build"])


def published_operator():
    revision = prior.require_published_operator()
    for module in ("stage_72064215.py", "next166_bootstrap.py", "next166_preflight.py",
                   "next166_capacity.py", "next_checkpoint166_72057246_inputs.py",
                   "next_checkpoint166_72057246_restore.py"):
        path = HERE / module
        need(path.read_bytes() == git(WORKSPACE, "show", f"{revision}:{path.relative_to(WORKSPACE)}"),
             "unpublished epoch 166 stage input " + module)
    return revision


def stage():
    revision = published_operator()
    scope = SCOPES[BOOT]
    plan = native_plan(revision)
    source, signed, restored, names = prior.check_scoped_restore(plan, scope, END, PREVIEW)
    for unit in (UNIT, plan["guard_service"], plan["guard_timer"]):
        status = prior.unit_state(unit)
        need(status["ActiveState"] == "inactive" and not status["Job"] and not status.get("ControlGroup")
             and status.get("MainPID", "0") in ("", "0") and status.get("ControlPID", "0") in ("", "0"),
             "epoch 166 successor unit is occupied: " + unit)
    need(not any(path.exists() for path in (BASE, STATE, GUARD_STATE, TREE)),
         "epoch 166 successor stage already exists")
    BASE.mkdir(mode=0o700)
    plan_ref = save(PLAN_PATH, plan)
    build_role = partial(prior.compile_role, plan_ref=plan_ref, child_script=__file__)
    gate = build_role("gate", plan)
    need(prior.check_scoped_restore(plan, scope, END, PREVIEW) == (source, signed, restored, names),
         "bootstrap changed during gate qualification")
    need(gate["worker"] == reference(gate["worker"]["path"])
         and plan["producer_member"] == reference(plan["producer_member"]["path"]),
         "the qualified stage member changed during the gate build")
    root, deployment, tree = prior.stage_root(plan, signed, source, restored, names, gate, tree=TREE)
    guard = prior.qualify_guard(plan, root, deployment, build_role=build_role)
    result = prior.prepare_owner(plan, source, restored, root, deployment, tree, guard,
                                 scope=scope, build_role=build_role)
    owner = STATE / "owner-tools-v1/horizon-epoch166-reproduction-admission"
    actual = json.loads(subprocess.check_output([owner, "scope"], text=True, timeout=20))
    need(actual["successor_admission_inputs"] == result["admission"]
         and actual["guard_qualification"] == guard and actual["successor_root"] == root,
         "different native successor owner scope")
    return dict(result, plan=plan_ref, operator_revision=revision, replay_started=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    sub.add_parser("stage")
    native = sub.add_parser("child")
    native.add_argument("role", choices=BUILDS)
    native.add_argument("booking_digest")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 campaign identity")
    os.umask(0o077)
    if args.action == "child":
        plan_ref = reference(PLAN_PATH)
        prior.run_booked_child(args.role, args.booking_digest, read(plan_ref), plan_ref)
        return
    result = native_plan() if args.action == "check" else stage()
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
