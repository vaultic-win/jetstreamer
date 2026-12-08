"""Build and test the exact fleet, roster and terminal controls for retained epoch 231."""

from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

kit = Path(__file__).resolve().parent
output = kit / "output"
recipe_path = kit / "recipe.json"

def digest(path):
    with Path(path).open("rb") as source:
        return file_digest(source, "sha256").hexdigest()

def seal(path, value):
    with path.open("x") as stream:
        os.fchmod(stream.fileno(), 0o400)
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    return {"path": str(path), "sha256": digest(path)}

admission = json.loads((kit / "admission.json").read_bytes())
recipe = json.loads(recipe_path.read_bytes())
assert admission["recipe"]["sha256"] == digest(recipe_path)
assert admission["builder"]["sha256"] == digest(Path(__file__).resolve())
assert admission["schema"] == "foundation-epoch231-99934488-retained-linked-controls-build-admission-v1"
assert admission["revision"] == recipe["revision"] == "cf5f316509017befc30118bef985b24e5b489fc3"
assert admission["cpus"] == [28, 29] and admission["memory_bytes"] == 28 << 30
assert admission["home_bytes"] == 512 << 20
assert admission["replay_admitted"] is admission["publication_authorized"] is False
assert recipe["schema"] == "foundation-epoch231-99934488-retained-linked-controls-recipe-v1"
assert os.sched_getaffinity(0) == {28, 29}
group = Path("/sys/fs/cgroup/system.slice/qa-foundation-231-99934488-retained-linked-controls-v2.service")
assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{group.name}"
assert int((group / "memory.max").read_text()) == 28 << 30
assert int((group / "memory.swap.max").read_text()) == 0
scratch = os.statvfs("/tmp")
assert scratch.f_frsize * scratch.f_blocks == 3 << 30
assert not list(output.iterdir())
profile = recipe["qualified_profile"]
assert digest(profile["path"]) == profile["sha256"]
assert recipe["env"]["JETSTREAMER_EPOCH231_99934488_PROFILE_SHA256"] == profile["sha256"]
preflight = recipe["qualified_preflight"]
assert preflight["sha256"] == digest(preflight["path"])
assert recipe["env"]["JETSTREAMER_EPOCH231_99934488_PREFLIGHT_SHA256"] == preflight["sha256"]
assert json.loads(Path(preflight["path"]).read_bytes())["profile"] == profile
tree = Path(recipe["tree"])
env = dict(os.environ, **recipe["env"], GIT_CONFIG_COUNT="1",
           GIT_CONFIG_KEY_0="safe.directory", GIT_CONFIG_VALUE_0=str(tree), GIT_OPTIONAL_LOCKS="0")

def git(*args):
    return subprocess.check_output(["/usr/bin/git", *args], cwd=tree, env=env, timeout=15)

assert git("rev-parse", "HEAD").decode().strip() == recipe["revision"]
assert not git("status", "--porcelain", "--untracked-files=no")
for path, expected in recipe["dependencies"].items():
    assert digest(path) == expected, path
for path, expected in recipe["source"].items():
    assert digest(tree / path) == expected, path
for command in recipe["commands"]:
    print("Compiling", command[command.index("-o") + 1], flush=True)
    subprocess.run(command, cwd=tree, env=env, check=True, timeout=220)
def test_run(command):
    result = subprocess.run(command, cwd=tree, env=env, capture_output=True, text=True, timeout=60)
    print(result.stdout + result.stderr, flush=True)
    result.check_returncode()
    return result.stdout

for test in recipe["tests"]:
    report = test_run(["/tmp/roster-tests", test])
    assert "running 0 tests" not in report and "test result: ok." in report and "0 failed" in report, report

for test in ("outside_quote_requires_a_ready_226_pair_and_no_pending_or_live_work",
             "retained_epoch264_requires_its_exact_home_and_scratch_caps"):
    report = test_run(["/tmp/reader-tests", test])
    assert "1 passed" in report and "0 failed" in report, report

terminal = recipe["terminal"]
assert digest(terminal["path"]) == terminal["sha256"]
terminal_out = Path("/tmp/terminal-output")
terminal_out.mkdir()
subprocess.run(["/usr/bin/bash", terminal["path"], terminal_out], cwd=tree, env=env, check=True, timeout=210)

loaded = {}
depfiles = sorted(Path("/tmp").glob("*.d"))
assert len(depfiles) >= 4, depfiles
for depfile in depfiles:
    for line in depfile.read_text().splitlines():
        _, separator, dependencies = line.partition(": ")
        if not separator:
            continue
        for name in dependencies.split():
            path = (tree / name).resolve()
            if path.is_relative_to(tree):
                relative = str(path.relative_to(tree))
                assert path.read_bytes() == git("show", f"{recipe['revision']}:{relative}"), relative
                loaded[relative] = digest(path)
            else:
                assert str(path) in recipe["dependencies"] or path == Path("/tmp/normalized.rs"), path
assert "tools/singleton211-launch/src/native262/foundation_roster/overlap227.rs" in loaded
assert "jetstreamer-r2/src/main.rs" in loaded
assert "jetstreamer-r2/src/holding_foundation_failed296_prefix_poh.rs" in loaded
assert "jetstreamer-r2/src/holding_foundation_failed296_prefix_restore.rs" in loaded
assert "tools/singleton211-launch/src/native262/foundation_roster/holding296_prefix_poh.rs" in loaded

artifacts = {}
for name in ("horizon-native262-foundation-roster", "jetstreamer-r2", "horizon266-overlap-compare"):
    path = output / name
    parent = terminal_out if name == "horizon266-overlap-compare" else Path("/tmp")
    with (parent / name).open("rb") as source, path.open("xb") as target:
        shutil.copyfileobj(source, target)
        os.fchmod(target.fileno(), 0o500)
        target.flush()
        os.fsync(target.fileno())
    artifacts[name] = {"path": str(path), "sha256": digest(path)}
assert all(path in loaded for path in (
    "tools/horizon266-overlap-compare/src/terminal/hourly231.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/focused.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/allocation.rs",
    "tools/singleton211-launch/src/native262/foundation_roster/overlap231.rs",
    "jetstreamer-r2/src/fleet/focused_foundation.rs",
))
source = seal(output / "loaded-source.json", {"revision": recipe["revision"], "sources": loaded})
receipt = seal(output / "build.json", {
    "schema": "foundation-epoch231-99934488-retained-linked-controls-build-v1",
    "invocation_id": os.environ["INVOCATION_ID"],
    "recipe_sha256": digest(recipe_path),
    "revision": recipe["revision"],
    "artifacts": artifacts, "sources": source, "profile": profile, "preflight": preflight,
    "replay_admitted": False, "publication_authorized": False,
})
directory = os.open(output, os.O_DIRECTORY)
try:
    os.fsync(directory)
finally:
    os.close(directory)
print(json.dumps(receipt), flush=True)
