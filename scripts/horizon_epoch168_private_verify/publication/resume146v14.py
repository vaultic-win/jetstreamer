"""Refresh the epoch 146 uploader while retaining the unchanged singleton library."""

from hashlib import file_digest
import importlib.util
import os
from pathlib import Path

PRIVATE = Path("/home/sol/.jetstreamer-private")
ROOT = PRIVATE / "anza-146-uploader-current-relink-v14-20261203"
SOURCE, OUTPUT = ROOT / "source", ROOT / "output"
PRIOR = PRIVATE / "anza-146-uploader-current-relink-v13-20261203"
PRIOR_DRIVER_SHA = "324ebc07d1a4817194785e7665fc5c4f70846d053ba61890dfc17ba164272257"
PRIOR_PLAN = dict(path=str(PRIOR / "RESUME_PLAN.json"),
                  sha256="55c4a2535e9d5fef1d688bad2657e7e54706a5c7225f74be77442d0d251f7d14")
PRIOR_RESULT = dict(path=str(PRIOR / "output/LINK_RESULT.json"),
                    sha256="f617c9ff90fe718c4398465878ca23d1bed7aed9184c4f8ce51e49162bad3717")
REVISION = "2e3a1c91a502568b09fa26b1fb17fd620a4b551d"
UNIT = "horizon-control-archive146-relink-20261203-v14.service"
LIBRARY = ("libhorizon_singleton211_launch.rlib", "horizon_singleton211_launch.d")
MAIN_DELTA = (
    "jetstreamer-r2/src/holding_foundation_accounts288_retire.rs",
    "jetstreamer-r2/src/holding_foundation_archive266.rs",
    "jetstreamer-r2/src/holding_foundation_archive266_retire.rs",
    "jetstreamer-r2/src/holding_foundation_private_retire.rs",
)

driver = PRIOR / "resume-link.py"
with driver.open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != PRIOR_DRIVER_SHA:
        raise ValueError("changed retained v13 compiler recipe")
spec = importlib.util.spec_from_file_location("retained146v13", driver)
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
v7, v8, need = prior.v7, prior.v8, prior.need
FILTERS = prior.FILTERS


def make_plan():
    old = v7.data(PRIOR_PLAN)
    result = v7.data(PRIOR_RESULT)
    comparison = old["revision"], REVISION
    need(old["revision"] == prior.REVISION == result["source"]
         and result["plan"]["sha256"] == PRIOR_PLAN["sha256"]
         and result["production_started"] is False and result["publication_authorized"] is False,
         "changed retained v13 compiler result")
    need(v8.changes(*comparison, old["source_scope"]) == MAIN_DELTA
         and not v8.changes(*comparison, v7.RESOLUTION), "unexpected uploader or dependency change")
    retained = {name: result["results"][name] for name in LIBRARY}
    for name, pin in retained.items():
        need(v7.ref(PRIOR / "output" / name) == pin, "changed retained singleton member " + name)
    singleton_files = v7.paths_from_depfile(PRIOR / "output" / LIBRARY[1], PRIOR / "source")
    need(not v8.changes(*comparison, singleton_files), "changed retained singleton source")
    expected = tuple(path for path in MAIN_DELTA if not path.endswith("_archive266_retire.rs"))
    for name in ("jetstreamer-r2.d", "reader-tests.d"):
        path = PRIOR / "output" / name
        need(v7.ref(path) == result["results"][name], "changed retained relink manifest")
        files = v7.paths_from_depfile(path, PRIOR / "source")
        need(v8.changes(*comparison, files) == expected, "different exact v13 uploader dependencies")

    binding = "horizon_singleton211_launch=" + retained[LIBRARY[0]]["path"]
    commands = {}
    for action in ("test", "release"):
        earlier = old["commands"][action]
        need(earlier.count(binding) == 1, "prior relink did not use the exact singleton")
        commands[action] = [arg if arg == binding else arg.replace(str(PRIOR), str(ROOT))
                            for arg in earlier]
        need(commands[action].count(binding) == 1, "relink changed the singleton binding")
    plan = dict(old, revision=REVISION, unit=UNIT, prior=PRIOR_PLAN, prior_result=PRIOR_RESULT,
                retained_library=retained, singleton_delta=[], uploader_test_delta=list(MAIN_DELTA),
                commands=commands)
    plan["observed_origin"] = v7.source_check(plan)
    return plan


def preflight(plan):
    actual = make_plan()
    actual["observed_origin"] = plan["observed_origin"]
    need(actual == plan, "changed current exact uploader relink plan")
    v7.git(SOURCE, "merge-base", "--is-ancestor", REVISION, plan["observed_origin"])
    need(not v8.changes(REVISION, plan["observed_origin"], plan["source_scope"]),
         "compiled inputs changed in the recorded branch")
    return prior.v11.v10.v9.retained_preflight(plan)


v7.ROOT, v7.SOURCE, v7.OUTPUT, v7.TMP = ROOT, SOURCE, OUTPUT, ROOT / "tmp"
v7.OLD, v7.NEW_REVISION, v7.UNIT, v7.QUALIFY = PRIOR, REVISION, UNIT, FILTERS
v8.ROOT, v8.SOURCE, v8.OUTPUT, v8.V7, v8.UNIT = ROOT, SOURCE, OUTPUT, PRIOR, UNIT
v8.REVISION, v8.FILTERS, v8.RUST_DELTA, v8.preflight = REVISION, FILTERS, MAIN_DELTA, preflight

if __name__ == "__main__":
    v8.make_plan = make_plan
    v8.__file__ = __file__
    v8.main()
