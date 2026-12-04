"""Qualify the private epoch 166 native tools through slot 72,070,826."""

import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import stage_72064215 as previous
from following_prepare import git, need, read, reference
from next166_bootstrap import SCOPES
from next_checkpoint166_72064215_inputs import PREVIEW, proposal
from next_checkpoint166_72064215_restore import BOOT, END, STATE as INTAKE, UNIT, WORKER_CAP

WORKSPACE = HERE.parents[1]
SCOPE = SCOPES[BOOT]
BASE = previous.prior.PRIVATE / "anza-epoch166-72070826-controller-build-v1"
STATE = previous.RUNTIME / "epoch166-from-72064215-20261204-v1"
GUARD_STATE = previous.RUNTIME / "epoch166-from-72064215-guard-20261204-v1"
TREE = SCOPE.staging.with_name("bounded-from-72064215-20261204-v1")
OLD_SOURCE = previous.prior.PRIVATE / "anza-166-72064215-stage-20261204"
OLD_REVISION = "2e5c046de68b7ba996b558f8519dfe17a5c22ac7"
GUARD_BASELINE = "36fcc404d"
OLD_PLAN = dict(path=str(previous.PLAN_PATH),
                sha256="217c1bfe8bf26181125872b9df40d24aee28880ef760b9bf956ef9a2ede14678")
OLD_GUARD = dict(path=str(previous.GUARD_STATE / "GUARD_QUALIFIED.json"),
                 sha256="fe8c924cb37cb8ba026004ba87066b3f44e8bae50ea601848c4dcba989e1a0cc")
OLD_BUILDS = {
    "gate": "8f14bab62b632429e0e35cebb52ef2d83e727aa0a213b27d8ded13ca6900429c",
    "guard": "7ea38801000e3026cca6debc5c295bcdc286f5e4072d2b0b9c33831ac78d7421",
    "owner": "99411cecc022f237b9f32964f82108ddbc40c2872384cc1b6160fa6d0ea78550",
}
ENTRIES = {
    "gate": "scripts/horizon_epoch166_bounded_reproduction/gate.rs",
    "guard": "scripts/horizon_cold166_20261120_v1/guard/guard_main.rs",
    "owner": "scripts/horizon_epoch166_bounded_reproduction/admission.rs",
}
DIGEST_PATHS = {
    key: (GUARD_STATE if key == "HORIZON166_CAPTURE_GUARD_SHA256" else STATE) / path.name
    for key, path in previous.DIGEST_PATHS.items()
}


def native_plan(revision=None):
    _, objects = proposal()
    names = [Path(obj["name"]).name for obj in objects]
    old = read(OLD_PLAN)
    need(old["source"] == OLD_REVISION and old["producer"] == previous.UNIT,
         "different previous epoch 166 native plan")
    changed = set()
    guard_entry = ENTRIES["guard"]
    need((WORKSPACE / guard_entry).read_bytes() == git(WORKSPACE, "show", f"{GUARD_BASELINE}:{guard_entry}"),
         "different shared guard after the epoch 143 route update")
    expected_changes = previous.CHANGED | {guard_entry}
    roles = {}
    for role, template in old["roles"].items():
        receipt = dict(path=str(previous.BASE / role / f"{role.upper()}_BUILD.json"), sha256=OLD_BUILDS[role])
        old_cfg = 'feature="epoch166-after-72057246"' if role == "guard" else "epoch166_after_72057246"
        predecessor = previous.CompilerPredecessor(receipt, OLD_PLAN, OLD_REVISION,
                                                   OLD_SOURCE, OLD_SOURCE, old_cfg)
        roles[role] = previous.rebind_role(role, dict(template, entry=reference(OLD_SOURCE / ENTRIES[role])),
                                           predecessor, revision, names, changed,
                                           boot=BOOT, base=BASE, digest_paths=DIGEST_PATHS,
                                           allowed_changes=expected_changes)
    need(changed == expected_changes, "different compiled epoch 166 successor scope")
    manifest = previous.GUARD_SOURCE / "Cargo.toml"
    lock = previous.GUARD_SOURCE / "Cargo.lock"
    old_manifest = git(WORKSPACE, "show", f"{GUARD_BASELINE}:{manifest}")
    inherited = b'epoch166-after-72057246=["epoch166-after-72050466"]\n'
    successor = b'epoch166-after-72064215=["epoch166-after-72057246"]\n'
    need(old_manifest.count(inherited) == 1
         and (WORKSPACE / manifest).read_bytes() == old_manifest.replace(inherited, inherited + successor)
         and (WORKSPACE / lock).read_bytes() == git(WORKSPACE, "show", f"{OLD_REVISION}:{lock}"),
         "different guard feature or locked dependencies")
    unit_file = HERE / UNIT
    if revision is not None:
        need(unit_file.read_bytes() == git(WORKSPACE, "show", f"{revision}:{unit_file.relative_to(WORKSPACE)}"),
             "different published successor unit")
    guard = UNIT.replace("-qualify-", "-guard-", 1)
    cases = previous.scoped_guard_fixtures(OLD_GUARD, previous.UNIT, UNIT, STATE, GUARD_STATE, BASE, WORKER_CAP)
    return dict(source=revision, producer=UNIT, producer_member=reference(unit_file), preview=PREVIEW,
                root=str(STATE), guard_runtime=str(GUARD_STATE), intake=str(INTAKE), guard_service=guard,
                guard_timer=guard.removesuffix(".service") + ".timer", roles=roles, guard_fixture_cases=cases,
                booked_build=old["booked_build"])


def stage():
    revision = previous.published_operator()
    for path in (Path(__file__).resolve(), HERE / "next_checkpoint166_72064215_inputs.py", Path(SCOPE.pricing.__file__)):
        need(path.read_bytes() == git(WORKSPACE, "show", f"{revision}:{path.relative_to(WORKSPACE)}"),
             "unpublished epoch 166 successor stage source " + path.name)
    return previous.stage_plan(native_plan(revision), SCOPE, END, PREVIEW, BASE, TREE, __file__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    sub.add_parser("stage")
    child = sub.add_parser("child")
    child.add_argument("role", choices=OLD_BUILDS)
    child.add_argument("booking_digest")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact epoch 166 campaign identity")
    os.umask(0o077)
    if args.action == "child":
        pin = reference(BASE / "NATIVE_PLAN.json")
        previous.prior.run_booked_child(args.role, args.booking_digest, read(pin), pin)
        return
    print(json.dumps(native_plan() if args.action == "check" else stage(), sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
