"""Reselect the ordinary uploader tests and rebuild against the current native roster."""

import argparse
from hashlib import file_digest
import importlib.util
import json
import os
from pathlib import Path

PRIVATE = Path("/home/sol/.jetstreamer-private")
ROOT = PRIVATE / "anza-146-uploader-current-relink-v10-20261203"
SOURCE, OUTPUT = ROOT / "source", ROOT / "output"
V9_ROOT = PRIVATE / "anza-146-uploader-current-relink-v9-20261203"
V9_DRIVER = {"path": str(V9_ROOT / "resume-link.py"),
             "sha256": "15348bfb5feeb6b81a245a3f9a10d4c189d9bc0c42c29d839241b366ccf5f93f"}
V9_PLAN = {"path": str(V9_ROOT / "RESUME_PLAN.json"),
           "sha256": "d900d66aba35867339fd31d7e962dbffd91e2e4c03a829103ffcf065e708c49e"}
REVISION = "0991789eb92fd0d84160ee6711a82c848a486b8d"
UNIT = "horizon-control-archive146-relink-20261203-v10.service"
FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
MAIN_DELTA = ("jetstreamer-r2/src/fleet/demotion229.rs", "jetstreamer-r2/src/fleet/focused_foundation.rs")
SINGLETON_DELTA = (
    "tools/singleton211-launch/src/native262/foundation_roster.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/delivery271.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/demotion229.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/focused.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/window266_next.rs",
)
FAILED_DEPFILES = {
    "horizon_singleton211_launch.d": "fc0769679b7d15ac26c5c2612aeb79eccccb4385abe3b042b8b50109efae3348",
    "reader-tests.d": "0a884da5303d6bc53ab024ed8beeb3e9ed1efb722ec41eff9151b8ea39e9d5c2",
    "jetstreamer-r2.d": "3b72e38e7ebeb3b86125bfbbc1486f39c3912d0354617a036db96fde708f7185",
}


def retained_recipe():
    driver = Path(V9_DRIVER["path"])
    with driver.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != V9_DRIVER["sha256"]:
            raise ValueError("retained v9 relink driver changed")
    spec = importlib.util.spec_from_file_location("retained146v9", driver)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


v9 = retained_recipe()
v7, v8, need = v9.v7, v9.v8, v9.need


def changes(previous, selected, scope):
    return tuple(v7.git(SOURCE, "diff", "--no-ext-diff", "--name-only",
                        previous, selected, "--", *scope).splitlines())


def make_plan():
    previous = v7.data(V9_PLAN)
    need(previous["revision"] == v9.REVISION and previous["publication_authorized"] is False
         and previous["check_filters"] == list(v9.FILTERS) and "retained_library" not in previous,
         "different retained v9 compiler plan")
    need(changes(v9.REVISION, REVISION, v8.SCOPE) == (*MAIN_DELTA, *SINGLETON_DELTA)
         and not changes(v9.REVISION, REVISION, v7.RESOLUTION),
         "unexpected current uploader closure or locked dependency change")
    for name, digest in FAILED_DEPFILES.items():
        path = V9_ROOT / "output" / name
        need(v7.ref(path)["sha256"] == digest, "changed v9 compiled-input evidence: " + name)
        files = v7.paths_from_depfile(path, V9_ROOT / "source")
        delta = SINGLETON_DELTA if name.startswith("horizon_singleton") else MAIN_DELTA
        need(changes(v9.REVISION, REVISION, files) == delta, "changed compiled-input set: " + name)
    commands = {action: [arg.replace(str(V9_ROOT), str(ROOT)) for arg in argv]
                for action, argv in previous["commands"].items()}
    library = OUTPUT / v8.LIBRARY[0]
    need(f"link={library}" in commands["library"][-1]
         and all(commands[action].count(f"horizon_singleton211_launch={library}") == 1
                 for action in ("test", "release")), "ordinary build does not bind the rebuilt singleton library")
    plan = dict(previous, revision=REVISION, unit=UNIT, prior=V9_PLAN, prior_driver=V9_DRIVER,
                failed_depfiles=FAILED_DEPFILES, singleton_delta=list(SINGLETON_DELTA),
                uploader_test_delta=list(MAIN_DELTA), commands=commands, check_filters=list(FILTERS))
    plan["observed_origin"] = v7.source_check(plan)
    return plan


def preflight(plan):
    actual = make_plan()
    actual["observed_origin"] = plan["observed_origin"]
    need(actual == plan, "changed ordinary uploader relink plan")
    v7.git(SOURCE, "merge-base", "--is-ancestor", REVISION, plan["observed_origin"])
    need(not changes(REVISION, plan["observed_origin"], v8.SCOPE), "changed recorded v10 build source")
    head = v9.retained_preflight(plan)
    if (OUTPUT / "jetstreamer-r2").exists():
        singleton = v7.paths_from_depfile(OUTPUT / v8.LIBRARY[1], SOURCE)
        need(set((*v9.SINGLETON_DELTA, *SINGLETON_DELTA)) <= set(singleton),
             "rebuilt singleton omitted a native roster input")
        for name in ("jetstreamer-r2.d", "reader-tests.d"):
            compiled = v7.paths_from_depfile(OUTPUT / name, SOURCE)
            need(set((*v8.RUST_DELTA, *MAIN_DELTA)) <= set(compiled), f"{name} omitted an uploader input")
    return head


v7.ROOT, v7.SOURCE, v7.OUTPUT, v7.TMP = ROOT, SOURCE, OUTPUT, ROOT / "tmp"
v7.OLD, v7.NEW_REVISION, v7.UNIT, v7.QUALIFY = v9.v8.V7, REVISION, UNIT, FILTERS
v7.preflight = preflight


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("stage", "check", "resume"))
    cli.add_argument("sha256", nargs="?")
    args = cli.parse_args()
    need(Path(__file__).resolve(strict=True) == ROOT / "resume-link.py", "use the staged v10 driver")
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
            need(all(os.statvfs(path).f_flag & os.ST_RDONLY for path in (V9_ROOT, v9.V8_ROOT)),
                 "previous relink recipes must be read-only")
            result = v7.resume(plan, pin)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
