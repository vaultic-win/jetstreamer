"""Relink the current ordinary uploader for epoch 146 inside a measured 6 GiB cap."""

import argparse
from hashlib import file_digest
import importlib.util
import json
import os
from pathlib import Path

PRIVATE = Path("/home/sol/.jetstreamer-private")
ROOT = PRIVATE / "anza-146-uploader-current-relink-v13-20261203"
SOURCE, OUTPUT = ROOT / "source", ROOT / "output"
V11_ROOT = PRIVATE / "anza-146-uploader-current-relink-v11-20261203"
V11_DRIVER = {"path": str(V11_ROOT / "resume-link.py"),
             "sha256": "529a6d7966b5bcaac49ae10b6a56a8c4085b158cc966b11e9652faea24961716"}
V11_PLAN = {"path": str(V11_ROOT / "RESUME_PLAN.json"),
           "sha256": "54b1876e634b3716f6bdbc2147ca4878e4e882c2f71137da39fa32d5c90028e0"}
REVISION = "633ad97c77c97cce046275e4a46f448304350058"
MEMORY = 6 << 30
UNIT = "horizon-control-archive146-relink-20261203-v13.service"
FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
MAIN_DELTA = ("jetstreamer-r2/src/holding_foundation_private.rs",)
ADDED_MAIN = "jetstreamer-r2/src/holding_foundation_archive266.rs"
ADDED_SINGLETON = "tools/singleton211-launch/src/native262/foundation_roster/holding266.rs"
SINGLETON_DELTA = (
    "tools/singleton211-launch/src/native262/foundation_roster.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/allocation.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/focused.rs",
)
PRIOR_DEPFILES = {
    "horizon_singleton211_launch.d": "26a0ad1df5311bdd0afb491401195a2ff2c872ce18cadc242b4ad2e47a77b7ec",
    "reader-tests.d": "86438c6da6a5421af0ac37090e2f2baf76d94ae7080c906780072115fed05b29",
    "jetstreamer-r2.d": "645e728d6f00b56fcfcab794da89b016023a826cf4c91b2400557470239f0685",
}


def retained_recipe():
    driver = Path(V11_DRIVER["path"])
    with driver.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != V11_DRIVER["sha256"]:
            raise ValueError("retained v11 relink driver changed")
    spec = importlib.util.spec_from_file_location("retained146v11", driver)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


v11 = retained_recipe()
v7, v8, need = v11.v7, v11.v8, v11.need


def changes(previous, selected, scope):
    return tuple(v7.git(SOURCE, "diff", "--no-ext-diff", "--name-only",
                        previous, selected, "--", *scope).splitlines())


def make_plan():
    previous = v7.data(V11_PLAN)
    need(previous["revision"] == v11.REVISION and previous["publication_authorized"] is False
         and previous["check_filters"] == list(v11.FILTERS) and "retained_library" not in previous,
         "different retained v11 compiler plan")
    need(changes(v11.REVISION, REVISION, v8.SCOPE) == (ADDED_MAIN, *MAIN_DELTA, *SINGLETON_DELTA, ADDED_SINGLETON)
         and not changes(v11.REVISION, REVISION, v7.RESOLUTION),
         "unexpected current uploader closure or locked dependency change")
    for name, digest in PRIOR_DEPFILES.items():
        path = V11_ROOT / "output" / name
        need(v7.ref(path)["sha256"] == digest, "changed v11 compiled-input evidence: " + name)
        files = v7.paths_from_depfile(path, V11_ROOT / "source")
        delta = SINGLETON_DELTA if name.startswith("horizon_singleton") else MAIN_DELTA
        need(changes(v11.REVISION, REVISION, files) == delta, "changed compiled-input set: " + name)
    commands = {action: [arg.replace(str(V11_ROOT), str(ROOT)) for arg in argv]
                for action, argv in previous["commands"].items()}
    library = OUTPUT / v8.LIBRARY[0]
    need(f"link={library}" in commands["library"][-1]
         and all(commands[action].count(f"horizon_singleton211_launch={library}") == 1
                 for action in ("test", "release")), "ordinary build does not bind the rebuilt singleton library")
    plan = dict(previous, revision=REVISION, unit=UNIT, memory_bytes=MEMORY,
                prior=V11_PLAN, prior_driver=V11_DRIVER,
                prior_depfiles=PRIOR_DEPFILES, singleton_delta=[*SINGLETON_DELTA, ADDED_SINGLETON],
                uploader_test_delta=[ADDED_MAIN, *MAIN_DELTA], commands=commands, check_filters=list(FILTERS))
    plan["observed_origin"] = v7.source_check(plan)
    return plan


def preflight(plan):
    actual = make_plan()
    actual["observed_origin"] = plan["observed_origin"]
    need(actual == plan, "changed ordinary uploader relink plan")
    v7.git(SOURCE, "merge-base", "--is-ancestor", REVISION, plan["observed_origin"])
    need(not changes(REVISION, plan["observed_origin"], v8.SCOPE), "changed recorded v13 build source")
    head = v11.v10.v9.retained_preflight(plan)
    if (OUTPUT / "jetstreamer-r2").exists():
        singleton = v7.paths_from_depfile(OUTPUT / v8.LIBRARY[1], SOURCE)
        need(set((*v11.SINGLETON_DELTA, *SINGLETON_DELTA, ADDED_SINGLETON)) <= set(singleton),
             "rebuilt singleton omitted a native roster input")
        for name in ("jetstreamer-r2.d", "reader-tests.d"):
            compiled = v7.paths_from_depfile(OUTPUT / name, SOURCE)
            need(set((*v8.RUST_DELTA, *MAIN_DELTA, ADDED_MAIN)) <= set(compiled), f"{name} omitted an uploader input")
    return head


v7.ROOT, v7.SOURCE, v7.OUTPUT, v7.TMP = ROOT, SOURCE, OUTPUT, ROOT / "tmp"
v7.OLD, v7.NEW_REVISION, v7.UNIT, v7.QUALIFY = v8.V7, REVISION, UNIT, FILTERS
v7.MEMORY = MEMORY
v7.preflight = preflight


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("stage", "check", "resume"))
    cli.add_argument("sha256", nargs="?")
    args = cli.parse_args()
    need(Path(__file__).resolve(strict=True) == ROOT / "resume-link.py", "use the staged v13 driver")
    need((args.action == "stage") == (args.sha256 is None), "pass the exact plan digest to check or resume")
    path = ROOT / "RESUME_PLAN.json"
    if args.action == "stage":
        result = v7.persisted(path, make_plan())
    else:
        pin = dict(path=str(path), sha256=args.sha256)
        plan = v7.data(pin)
        if args.action == "check":
            result = dict(plan=pin, current=preflight(plan), compiled=False, publication_authorized=False)
        else:
            v7.kernel_limits()
            need(all(os.statvfs(path).f_flag & os.ST_RDONLY for path in (V11_ROOT, v11.V10_ROOT, v11.v10.V9_ROOT, v11.v10.v9.V8_ROOT)),
                 "previous relink recipes must be read-only")
            result = v7.resume(plan, pin)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
