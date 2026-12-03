"""Relink epoch 146 v8 against the verified v7 compiler closure and singleton library."""

import argparse
from hashlib import file_digest
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import time
import tomllib

PRIVATE = Path("/home/sol/.jetstreamer-private")
ROOT = PRIVATE / "anza-146-uploader-current-relink-v8-20261203"
SOURCE = ROOT / "source"
OUTPUT = ROOT / "output"
V7 = PRIVATE / "anza-146-uploader-current-relink-20261203-v10.1MpnMqUb"
V7_SOURCE = "a066c5f204534410ab3ac9d4ce702e8a4ca2bf1a"
V7_INPUTS = {
    "resume-link.py": "8712a2aac1aa002f8e02f1e63a5dc43fac7d88c2f539cfa7af238a547256f260",
    "RESUME_PLAN.json": "44603b2dcb30ba4c738dd45f866ceb7de7e04460dff24ba6ed4ac7e22b6192a6",
    "output/LINK_RESULT.json": "0ed236819788a284598d54e15fa2c67ecc323300023debbefbf082c836f88b85",
}
REVISION = "06fef8fefaaad67e243ea16d5c16788b3287c799"
UNIT = "horizon-control-archive146-relink-20261203-v8.service"
FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::", "current_reader::staged263::tests::")
RUST_DELTA = (
    "jetstreamer-r2/src/current_reader.rs",
    "jetstreamer-r2/src/current_reader/staged258.rs",
    "jetstreamer-r2/src/current_reader/staged263.rs",
    "jetstreamer-r2/src/main.rs",
    "jetstreamer-r2/src/status_fallback_ready.rs",
)
MANIFEST = "jetstreamer-r2/Cargo.toml"
DELTA = (MANIFEST, *RUST_DELTA)
SCOPE = (
    "jetstreamer-r2", "jetstreamer-horizon-observe", "tools/singleton211-launch",
    "tools/horizon247_recovery_delivery.rs", "tools/horizon266_entry_registration.rs",
    "scripts/horizon_epoch167_ancestor_accounts_20261122_v1/profiles166.json",
    "scripts/horizon_epoch167_ancestor_accounts_20261122_v1/profiles168.json",
    "scripts/horizon_standard_backfill_scratch_retirement_20261110_v1/source/stopped_tree.rs",
    ".cargo", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml",
    ":(exclude)jetstreamer-horizon-observe/src/main.rs",
    ":(exclude)jetstreamer-horizon-observe/src/delivery247_resource.rs",
)
LIBRARY = ("libhorizon_singleton211_launch.rlib", "horizon_singleton211_launch.d")


def retained_recipe():
    driver = V7 / "resume-link.py"
    with driver.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != V7_INPUTS[driver.name]:
            raise ValueError("retained v7 relink driver changed")
    spec = importlib.util.spec_from_file_location("retained146v7", driver)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def commands(previous, library):
    result = {}
    for action in ("test", "release"):
        original = previous["commands"][action]
        extern = "horizon_singleton211_launch=" + library["path"]
        need(original.count(extern) == 1, "v7 command does not bind the retained singleton library")
        updated = []
        for arg in original:
            if arg.startswith(str(V7 / "source") + "/"):
                arg = str(SOURCE / Path(arg).relative_to(V7 / "source"))
            elif arg == str(V7 / "output"):
                arg = str(OUTPUT)
            elif arg.startswith("--emit=dep-info="):
                arg = arg.replace(str(V7 / "output"), str(OUTPUT))
            updated.append(arg)
        need(updated.count(extern) == 1 and str(SOURCE / "jetstreamer-r2/src/main.rs") in updated
             and all("epoch170-status-retirement" not in arg for arg in updated)
             and sum(arg.startswith("--emit=dep-info=" + str(OUTPUT) + "/") for arg in updated) == 1
             and not any(str(V7 / "output") in arg for arg in updated if arg != extern),
             "v8 command changed its executable closure")
        result[action] = updated
    return result


def changes(start, end, scope):
    return tuple(v7.git(SOURCE, "diff", "--no-ext-diff", "--name-only", start, end, "--", *scope).splitlines())


def check_source():
    current = v7.git(SOURCE, "rev-parse", "refs/remotes/origin/account-updates")
    need(v7.git(SOURCE, "rev-parse", "HEAD") == REVISION, "different v8 uploader checkout")
    v7.git(SOURCE, "merge-base", "--is-ancestor", REVISION, current)
    need(changes(V7_SOURCE, REVISION, SCOPE) == DELTA and not changes(REVISION, current, SCOPE),
         "compiled uploader or dependency inputs moved beyond the exact v8 delta")
    previous = tomllib.loads(v7.git(SOURCE, "show", f"{V7_SOURCE}:{MANIFEST}"))
    selected = tomllib.loads((SOURCE / MANIFEST).read_text())
    need(selected["features"].pop("epoch170-status-retirement") == [] and selected == previous,
         "uploader manifest changed the locked dependency resolution")
    worktree = subprocess.run(["/usr/bin/git", "--no-optional-locks", "-C", str(SOURCE),
                               "diff", "--quiet", REVISION, "--", *SCOPE], check=False)
    need(worktree.returncode == 0 and not v7.git(SOURCE, "ls-files", "--others", "--exclude-standard",
                                               "--", *SCOPE), "v8 compiled source worktree changed")
    return current


def inputs():
    previous = {name: dict(path=str(V7 / name), sha256=digest) for name, digest in V7_INPUTS.items()}
    plan = v7.data(previous["RESUME_PLAN.json"])
    result = v7.data(previous["output/LINK_RESULT.json"])
    need(plan["revision"] == result["source"] == V7_SOURCE and
         result["plan"]["sha256"] == previous["RESUME_PLAN.json"]["sha256"]
         and result["publication_authorized"] is False and result["production_started"] is False,
         "different successfully sealed v7 compiler evidence")
    library = {name: result["results"][name] for name in LIBRARY}
    for name, pin in library.items():
        need(v7.ref(V7 / "output" / name) == pin, "changed retained v7 singleton member: " + name)
    files = v7.paths_from_depfile(Path(library[LIBRARY[1]]["path"]), V7 / "source")
    need(not changes(V7_SOURCE, REVISION, files), "retained singleton source changed")
    return previous, plan, library


def make_plan():
    head = check_source()
    previous, retained, library = inputs()
    return dict(
        schema="horizon-146-uploader-relink-resume-v1", revision=REVISION, observed_origin=head,
        old=retained["old"], v7=previous, source_scope=SCOPE, uploader_test_delta=DELTA,
        retained_library=library, singleton_delta=[], commands=commands(retained, library[LIBRARY[0]]),
        cached_revision=retained["cached_revision"], cached_members=retained["cached_members"],
        tool_inputs=retained["tool_inputs"], observed_cache_bytes=retained["observed_cache_bytes"],
        package_version=retained["package_version"], check_filters=FILTERS, unit=UNIT,
        memory_bytes=v7.MEMORY, cpu_cgroup=v7.CPU, runtime_seconds=v7.RUNTIME,
        publication_authorized=False,
    )


def preflight(plan):
    actual = make_plan()
    head = actual.pop("observed_origin")
    recorded = plan["observed_origin"]
    v7.git(SOURCE, "merge-base", "--is-ancestor", REVISION, recorded)
    need(not changes(REVISION, recorded, SCOPE)
         and json.loads(json.dumps(actual)) == {k: val for k, val in plan.items() if k != "observed_origin"},
         "changed v8 relink plan or original account-updates observation")
    old = {k: v7.ref(Path(pin["path"]))["sha256"] for k, pin in actual["old"].items()}
    need(all(old[k] == pin["sha256"] for k, pin in actual["old"].items()), "changed original compiler evidence")
    need([str(path) for path in v7.cache_members(plan["commands"]["test"])] ==
         [pin["path"] for pin in plan["cached_members"]], "cached artifact set changed")
    for pin in (*plan["cached_members"], *plan["tool_inputs"]):
        need(v7.ref(Path(pin["path"]))["sha256"] == pin["sha256"], "changed compiler input: " + pin["path"])
    return head


def resume(plan, pin):
    v7.UNIT, v7.SOURCE, v7.OLD = UNIT, SOURCE, V7
    v7.kernel_limits()
    before = preflight(plan)
    OUTPUT.mkdir(mode=0o700)
    temporary = ROOT / "tmp"
    temporary.mkdir(mode=0o700)
    env = dict(HOME=str(PRIVATE.parent), PATH="/usr/bin:/bin", TMPDIR=str(temporary),
               CARGO_MANIFEST_DIR=str(SOURCE / "jetstreamer-r2"), CARGO_PKG_VERSION=plan["package_version"])
    results = dict(plan["retained_library"])
    for action, name, depfile in (("test", "reader-tests", "reader-tests.d"),
                                  ("release", "jetstreamer-r2", "jetstreamer-r2.d")):
        subprocess.run(plan["commands"][action], cwd=OUTPUT, env=env, check=True)
        compiled = v7.paths_from_depfile(OUTPUT / depfile, SOURCE)
        need(set(RUST_DELTA) <= set(compiled), f"{action} omitted a v8 source input")
        results.update({item: v7.ref(OUTPUT / item) for item in (name, depfile)})
    checked = {}
    for scope in FILTERS:
        log = subprocess.check_output([str(OUTPUT / "reader-tests"), scope, "--test-threads=1"],
                                      cwd=OUTPUT, env=env, text=True, timeout=180)
        need(re.search(r"(?m)^test result: ok\. [1-9][0-9]* passed; 0 failed", log),
             "focused uploader test failed: " + scope)
        checked[scope] = log
    after = preflight(plan)
    return v7.persisted(OUTPUT / "LINK_RESULT.json", dict(
        schema="horizon-146-uploader-relink-result-v1", plan=pin, source=REVISION,
        origin_before=before, origin_after=after, results=results, focused_tests=checked,
        production_started=False, publication_authorized=False, recorded_unix_seconds=int(time.time()),
    ))


def main():
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("stage", "check", "resume"))
    cli.add_argument("sha256", nargs="?")
    args = cli.parse_args()
    path = ROOT / "RESUME_PLAN.json"
    need((args.action == "stage") == (args.sha256 is None), "pass the exact plan digest to check or resume")
    if args.action == "stage":
        need(Path(__file__).resolve(strict=True) == ROOT / "resume-link.py", "use the staged v8 driver")
        result = v7.persisted(path, make_plan())
    else:
        pin = dict(path=str(path), sha256=args.sha256)
        plan = v7.data(pin)
        if args.action == "check":
            result = dict(plan=pin, current=preflight(plan), compiled=False, publication_authorized=False)
        else:
            result = resume(plan, pin)
    print(json.dumps(result, sort_keys=True), flush=True)


v7 = retained_recipe()
need = v7.need

if __name__ == "__main__":
    main()
