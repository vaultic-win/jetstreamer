"""Relink the epoch 146 uploader for the Foundation epoch 266 roster change."""

import argparse
from hashlib import file_digest
import importlib.util
import json
import os
from pathlib import Path

PRIVATE = Path("/home/sol/.jetstreamer-private")
ROOT = PRIVATE / "anza-146-uploader-current-relink-v37-20261204"
SOURCE, OUTPUT = ROOT / "source", ROOT / "output"
PRIOR = PRIVATE / "anza-146-uploader-current-relink-v36-20261204"
PRIOR_PLAN = dict(path=str(PRIOR / "RESUME_PLAN.json"),
                  sha256="58a4ede4c5280334359211f33123edd9fd031084fd52af96d07c99d3063d2eae")
PRIOR_DRIVER = dict(path=str(PRIOR / "resume-link.py"),
                    sha256="924b4d13428a8b2ffe893353003f676de2c1d130b1d0e5f215f5c2a4343f31d9")
PRIOR_RESULT = dict(path=str(PRIOR / "output/LINK_RESULT.json"),
                    sha256="bc52a235820fa2ee4a0e7e99225a702a67551152e42ab699de2e6c4a1f4ad38e")
REVISION = "1bed1cedbd765a33415c9ad414843910d4ea1c73"
UNIT = "horizon-control-archive146-relink-20261204-v37.service"
ROSTER = "tools/singleton211-launch/src/native262"
SINGLETON_DELTA = [f"{ROSTER}/foundation_roster.rs"]
UPLOADER_DELTA = []
LIBRARY = "libhorizon_singleton211_launch.rlib"
SINGLETON_DEPFILE = "horizon_singleton211_launch.d"
UPLOADER_DEPFILES = ("jetstreamer-r2.d", "reader-tests.d")

driver = PRIVATE / "anza-146-uploader-current-relink-v14-20261203/resume-link.py"
with driver.open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != "aff4e29914f02f28f9f51467b06c69e6bcc2dd646f6b6f946adda98e6e54cbb4":
        raise ValueError("changed retained compiler driver")
spec = importlib.util.spec_from_file_location("retained146v14", driver)
retained = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retained)
v7, need, FILTERS = retained.v7, retained.need, retained.FILTERS
standard_preflight = retained.prior.v11.v10.v9.retained_preflight


def make_plan():
    prior, result = v7.data(PRIOR_PLAN), v7.data(PRIOR_RESULT)
    need(v7.ref(PRIOR / "resume-link.py")["sha256"] == PRIOR_DRIVER["sha256"]
         and result["plan"]["path"] == PRIOR_PLAN["path"] and result["plan"]["sha256"] == PRIOR_PLAN["sha256"]
         and result["source"] == prior["revision"] == "1bb2ee1a58cb540f7ff0c5d50b279ab9bf5e530a"
         and prior["check_filters"] == list(FILTERS) and set(result["focused_tests"]) == set(FILTERS)
         and result["production_started"] is result["publication_authorized"] is False,
         "different retained v36 compiler evidence")
    need(v7.changes(prior["revision"], REVISION, prior["source_scope"]) == UPLOADER_DELTA + SINGLETON_DELTA
         and not v7.changes(prior["revision"], REVISION, v7.RESOLUTION),
         "unexpected compiler closure or locked dependency change")
    for name in (SINGLETON_DEPFILE, *UPLOADER_DEPFILES):
        depfile = PRIOR / "output" / name
        need(v7.ref(depfile) == result["results"][name], "changed v36 depfile: " + name)
        compiled = v7.paths_from_depfile(depfile, PRIOR / "source")
        delta = SINGLETON_DELTA if name == SINGLETON_DEPFILE else UPLOADER_DELTA
        need(v7.changes(prior["revision"], REVISION, compiled) == delta,
             "different compiled-source delta in " + name)
    old_extern = f"horizon_singleton211_launch={PRIOR / 'output' / LIBRARY}"
    new_extern = f"horizon_singleton211_launch={OUTPUT / LIBRARY}"
    commands = {action: [arg.replace(str(PRIOR), str(ROOT)) for arg in argv]
                for action, argv in prior["commands"].items()}
    need(all([arg.replace(str(ROOT), str(PRIOR)) for arg in argv] == prior["commands"][action]
             for action, argv in commands.items()), "relink relocation changed the retained rustc arguments")
    need(all(prior["commands"][action].count(old_extern) == commands[action].count(new_extern) == 1
             for action in ("test", "release")) and f"link={OUTPUT / LIBRARY}" in commands["library"][-1],
         "ordinary compiles must use the freshly rebuilt singleton library")
    plan = dict(prior, revision=REVISION, unit=UNIT, commands=commands, prior=PRIOR_PLAN,
                prior_driver=PRIOR_DRIVER, prior_result=PRIOR_RESULT,
                singleton_delta=SINGLETON_DELTA, uploader_test_delta=UPLOADER_DELTA)
    plan["observed_origin"] = v7.source_check(plan)
    return plan


def preflight(plan):
    actual = make_plan()
    actual["observed_origin"] = plan["observed_origin"]
    need(actual == plan, "changed current uploader inputs")
    v7.git(SOURCE, "merge-base", "--is-ancestor", REVISION, plan["observed_origin"])
    need(not v7.changes(REVISION, plan["observed_origin"], plan["source_scope"]),
         "compiled inputs changed in the recorded branch")
    if (OUTPUT / "jetstreamer-r2").exists():
        compiled = v7.paths_from_depfile(OUTPUT / SINGLETON_DEPFILE, SOURCE)
        need(set(SINGLETON_DELTA) <= set(compiled), "rebuilt singleton omitted a changed Foundation roster input")
        for name in UPLOADER_DEPFILES:
            compiled = v7.paths_from_depfile(OUTPUT / name, SOURCE)
            need(set(UPLOADER_DELTA) <= set(compiled), f"{name} omitted a changed Foundation uploader input")
    return standard_preflight(plan)


v7.ROOT, v7.SOURCE, v7.OUTPUT, v7.TMP = ROOT, SOURCE, OUTPUT, ROOT / "tmp"
v7.NEW_REVISION, v7.UNIT, v7.QUALIFY, v7.preflight = REVISION, UNIT, FILTERS, preflight


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("stage", "check", "resume"))
    cli.add_argument("sha256", nargs="?")
    args = cli.parse_args()
    need(Path(__file__).resolve(strict=True) == ROOT / "resume-link.py", "use the staged v37 driver")
    need((args.action == "stage") == (args.sha256 is None), "pass the exact staged plan SHA-256")
    path = ROOT / "RESUME_PLAN.json"
    if args.action == "stage":
        result = v7.persisted(path, make_plan())
    else:
        pin = dict(path=str(path), sha256=args.sha256)
        plan = v7.data(pin)
        if args.action == "check":
            result = dict(current=preflight(plan), plan=pin, compiled=False, publication_authorized=False)
        else:
            v7.kernel_limits()
            need(os.statvfs(PRIOR).f_flag & os.ST_RDONLY, "retained v36 recipe must be read-only")
            result = v7.resume(plan, pin)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
