"""Refresh the v8 ordinary uploader recipe with the current native singleton roster."""

import argparse
from hashlib import file_digest
import importlib.util
import json
import os
from pathlib import Path

PRIVATE = Path("/home/sol/.jetstreamer-private")
ROOT = PRIVATE / "anza-146-uploader-current-relink-v9-20261203"
SOURCE, OUTPUT = ROOT / "source", ROOT / "output"
V8_ROOT = PRIVATE / "anza-146-uploader-current-relink-v8-20261203"
V8_DRIVER = {"path": str(V8_ROOT / "resume-link.py"),
             "sha256": "ccebb84a6f0ca84bd30b8345e1b9fc82b1d2354efc301fbd95c177fff10e3923"}
V8_PLAN = {"path": str(V8_ROOT / "RESUME_PLAN.json"),
           "sha256": "ebe0a2acdba841e8624eceedde0f86efb44d420b228bae08c09f4cb2b41df1ea"}
REVISION = "dd76d331b7aa7ae5a2465522f7104d3247f8c69d"
UNIT = "horizon-control-archive146-relink-20261203-v9.service"
SINGLETON_DELTA = (
    "tools/singleton211-launch/src/native262/foundation_roster.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/overlap231.rs",
)
LOCKED_SCOPE = (".cargo", ":(glob)**/.cargo/**", ":(glob)**/Cargo.toml", ":(glob)**/Cargo.lock",
                ":(glob)**/rust-toolchain*")


def retained_recipe():
    driver = Path(V8_DRIVER["path"])
    with driver.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != V8_DRIVER["sha256"]:
            raise ValueError("retained v8 relink driver changed")
    spec = importlib.util.spec_from_file_location("retained146v8", driver)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


v8 = retained_recipe()
v7 = v8.v7
need = v7.need
FILTERS = v8.FILTERS


def changes(previous, scope):
    return tuple(v7.git(SOURCE, "diff", "--no-ext-diff", "--name-only",
                        previous, REVISION, "--", *scope).splitlines())


def refreshed_commands(previous, original):
    old_extern = "horizon_singleton211_launch=" + previous["retained_library"][v8.LIBRARY[0]]["path"]
    new_extern = "horizon_singleton211_launch=" + str(OUTPUT / v8.LIBRARY[0])
    library = [arg.replace(str(v8.V7), str(ROOT)) for arg in original["commands"]["library"]]
    need(str(SOURCE / "tools/singleton211-launch/src/lib.rs") in library
         and not any(arg.startswith("--cfg") for arg in library), "foreign native singleton compiler flags")
    result = {"library": library}
    for action in ("test", "release"):
        command = previous["commands"][action]
        need(command.count(old_extern) == 1, "different v8 singleton extern")
        updated = [(new_extern if arg == old_extern else arg.replace(str(V8_ROOT), str(ROOT))) for arg in command]
        need(updated.count(new_extern) == 1 and str(SOURCE / "jetstreamer-r2/src/main.rs") in updated
             and not any(str(v8.V7) in arg or str(V8_ROOT) in arg for arg in updated),
             "an uploader compile input still points to a previous recipe")
        result[action] = updated
    return result


def make_plan():
    previous, original = v7.data(V8_PLAN), v7.data(dict(path=str(v8.V7 / "RESUME_PLAN.json"),
                                                        sha256=v8.V7_INPUTS["RESUME_PLAN.json"]))
    need(previous["revision"] == v8.REVISION and original["revision"] == v8.V7_SOURCE
         and previous["check_filters"] == list(FILTERS) and previous["singleton_delta"] == []
         and previous["publication_authorized"] is False and original["publication_authorized"] is False,
         "different retained ordinary uploader plans")
    previous_depfile = previous["retained_library"][v8.LIBRARY[1]]
    need(v7.ref(Path(previous_depfile["path"])) == previous_depfile, "changed v7 singleton depfile")
    old_files = v7.paths_from_depfile(Path(previous_depfile["path"]), v8.V7 / "source")
    need(changes(v8.REVISION, v8.SCOPE) == SINGLETON_DELTA
         and changes(v8.V7_SOURCE, old_files) == SINGLETON_DELTA
         and not changes(v8.REVISION, LOCKED_SCOPE),
         "unexpected compiled native roster or locked dependency change")
    plan = {key: value for key, value in previous.items() if key != "retained_library"}
    plan.update(revision=REVISION, unit=UNIT, prior=V8_PLAN, prior_driver=V8_DRIVER,
                singleton_delta=list(SINGLETON_DELTA), locked_delta=[], commands=refreshed_commands(previous, original))
    plan["observed_origin"] = v7.source_check(plan)
    return plan


def preflight(plan):
    actual = make_plan()
    actual["observed_origin"] = plan["observed_origin"]
    need(actual == plan, "changed current-roster relink plan")
    v7.git(SOURCE, "merge-base", "--is-ancestor", REVISION, plan["observed_origin"])
    need(not changes_from_selected(plan["observed_origin"]), "changed recorded v9 build source")
    head = retained_preflight(plan)
    if (OUTPUT / "jetstreamer-r2").exists():
        compiled = v7.paths_from_depfile(OUTPUT / v8.LIBRARY[1], SOURCE)
        need(set(SINGLETON_DELTA) <= set(compiled), "rebuilt singleton omitted a native roster input")
        for name in ("jetstreamer-r2.d", "reader-tests.d"):
            compiled = v7.paths_from_depfile(OUTPUT / name, SOURCE)
            need(set(v8.RUST_DELTA) <= set(compiled), f"{name} omitted an ordinary uploader input")
    return head


def changes_from_selected(observed):
    return v7.git(SOURCE, "diff", "--no-ext-diff", "--name-only", REVISION, observed, "--", *v8.SCOPE)


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("stage", "check", "resume"))
    cli.add_argument("sha256", nargs="?")
    args = cli.parse_args()
    need(Path(__file__).resolve(strict=True) == ROOT / "resume-link.py", "use the staged v9 driver")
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
            need(os.statvfs(V8_ROOT).f_flag & os.ST_RDONLY, "retained v8 recipe must be read-only")
            result = v7.resume(plan, pin)
    print(json.dumps(result, sort_keys=True), flush=True)


retained_preflight = v7.preflight
v7.ROOT, v7.SOURCE, v7.OUTPUT, v7.TMP = ROOT, SOURCE, OUTPUT, ROOT / "tmp"
v7.OLD, v7.NEW_REVISION, v7.UNIT, v7.QUALIFY = v8.V7, REVISION, UNIT, FILTERS
v7.preflight = preflight

if __name__ == "__main__":
    main()
