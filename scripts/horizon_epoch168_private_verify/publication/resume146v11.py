"""Rebuild the ordinary uploader for the refreshed Foundation fleet scope."""

import argparse
from hashlib import file_digest
import importlib.util
import json
import os
from pathlib import Path

PRIVATE = Path("/home/sol/.jetstreamer-private")
ROOT = PRIVATE / "anza-146-uploader-current-relink-v11-20261203"
SOURCE, OUTPUT = ROOT / "source", ROOT / "output"
V10_ROOT = PRIVATE / "anza-146-uploader-current-relink-v10-20261203"
V10_DRIVER = {"path": str(V10_ROOT / "resume-link.py"),
             "sha256": "858cc0ea640024ec4ef2e3c8121a0d19c9e0b4e4a90db19a8e9f7543a5b866ee"}
V10_PLAN = {"path": str(V10_ROOT / "RESUME_PLAN.json"),
           "sha256": "581b43b39ce38f3e4c9413b086022236dd033c432888eb797e19786f8ef6187d"}
REVISION = "354599df3cc94f3b9121f92f06651866441bf1bd"
UNIT = "horizon-control-archive146-relink-20261203-v11.service"
FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
MAIN_DELTA = ("jetstreamer-r2/src/fleet/focused_foundation.rs",)
SINGLETON_DELTA = (
    "tools/singleton211-launch/src/native262/foundation_roster.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/focused.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/window266_next.rs",
)
PRIOR_DEPFILES = {
    "horizon_singleton211_launch.d": "7d8cfae7eaa5b4f0405f55e1be987cdd17e5df11e99c68aae334028be7bc241d",
    "reader-tests.d": "b9f7d1886ece9f1bc474465935567fdb05553e2c63f8ca0ec753df696e2b5fbe",
    "jetstreamer-r2.d": "d43ee2a505f71e567d65e50b2c09a71cc37fe6173a5325099023993e4e9dfa59",
}


def retained_recipe():
    driver = Path(V10_DRIVER["path"])
    with driver.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != V10_DRIVER["sha256"]:
            raise ValueError("retained v10 relink driver changed")
    spec = importlib.util.spec_from_file_location("retained146v10", driver)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


v10 = retained_recipe()
v7, v8, need = v10.v7, v10.v8, v10.need


def changes(previous, selected, scope):
    return tuple(v7.git(SOURCE, "diff", "--no-ext-diff", "--name-only",
                        previous, selected, "--", *scope).splitlines())


def make_plan():
    previous = v7.data(V10_PLAN)
    need(previous["revision"] == v10.REVISION and previous["publication_authorized"] is False
         and previous["check_filters"] == list(v10.FILTERS) and "retained_library" not in previous,
         "different retained v10 compiler plan")
    need(changes(v10.REVISION, REVISION, v8.SCOPE) == (*MAIN_DELTA, *SINGLETON_DELTA)
         and not changes(v10.REVISION, REVISION, v7.RESOLUTION),
         "unexpected current uploader closure or locked dependency change")
    for name, digest in PRIOR_DEPFILES.items():
        path = V10_ROOT / "output" / name
        need(v7.ref(path)["sha256"] == digest, "changed v10 compiled-input evidence: " + name)
        files = v7.paths_from_depfile(path, V10_ROOT / "source")
        delta = SINGLETON_DELTA if name.startswith("horizon_singleton") else MAIN_DELTA
        need(changes(v10.REVISION, REVISION, files) == delta, "changed compiled-input set: " + name)
    commands = {action: [arg.replace(str(V10_ROOT), str(ROOT)) for arg in argv]
                for action, argv in previous["commands"].items()}
    library = OUTPUT / v8.LIBRARY[0]
    need(f"link={library}" in commands["library"][-1]
         and all(commands[action].count(f"horizon_singleton211_launch={library}") == 1
                 for action in ("test", "release")), "ordinary build does not bind the rebuilt singleton library")
    plan = dict(previous, revision=REVISION, unit=UNIT, prior=V10_PLAN, prior_driver=V10_DRIVER,
                prior_depfiles=PRIOR_DEPFILES, singleton_delta=list(SINGLETON_DELTA),
                uploader_test_delta=list(MAIN_DELTA), commands=commands, check_filters=list(FILTERS))
    plan["observed_origin"] = v7.source_check(plan)
    return plan


def preflight(plan):
    actual = make_plan()
    actual["observed_origin"] = plan["observed_origin"]
    need(actual == plan, "changed ordinary uploader relink plan")
    v7.git(SOURCE, "merge-base", "--is-ancestor", REVISION, plan["observed_origin"])
    need(not changes(REVISION, plan["observed_origin"], v8.SCOPE), "changed recorded v11 build source")
    head = v10.v9.retained_preflight(plan)
    if (OUTPUT / "jetstreamer-r2").exists():
        singleton = v7.paths_from_depfile(OUTPUT / v8.LIBRARY[1], SOURCE)
        need(set((*v10.SINGLETON_DELTA, *SINGLETON_DELTA)) <= set(singleton),
             "rebuilt singleton omitted a native roster input")
        for name in ("jetstreamer-r2.d", "reader-tests.d"):
            compiled = v7.paths_from_depfile(OUTPUT / name, SOURCE)
            need(set((*v8.RUST_DELTA, *MAIN_DELTA)) <= set(compiled), f"{name} omitted an uploader input")
    return head


v7.ROOT, v7.SOURCE, v7.OUTPUT, v7.TMP = ROOT, SOURCE, OUTPUT, ROOT / "tmp"
v7.OLD, v7.NEW_REVISION, v7.UNIT, v7.QUALIFY = v8.V7, REVISION, UNIT, FILTERS
v7.preflight = preflight


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("stage", "check", "resume"))
    cli.add_argument("sha256", nargs="?")
    args = cli.parse_args()
    need(Path(__file__).resolve(strict=True) == ROOT / "resume-link.py", "use the staged v11 driver")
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
            need(all(os.statvfs(path).f_flag & os.ST_RDONLY for path in (V10_ROOT, v10.V9_ROOT, v10.v9.V8_ROOT)),
                 "previous relink recipes must be read-only")
            result = v7.resume(plan, pin)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
