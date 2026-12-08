"""Build the two exact Foundation controls inside the admitted transient unit."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

KIT = Path(__file__).resolve().parent
OUTPUT = KIT / "output"
SCRATCH = Path("/tmp")
UNIT = "qa-foundation-229-98977566-trace-linked-controls-v2.service"
SCHEMA = "foundation-epoch229-98977566-trace-linked-controls"
ARTIFACTS = ("horizon-native262-foundation-roster", "jetstreamer-r2")
CPU_SET = {24, 25}
MEMORY = 28 << 30
HOME = 256 << 20
TMPFS = 4 << 30


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def ref(path):
    return {"path": str(path), "sha256": digest(path)}


def sealed(reference):
    path = Path(reference["path"])
    metadata = path.stat()
    assert path == path.resolve() and metadata.st_uid == 0 and not metadata.st_mode & 0o222, path
    assert ref(path) == reference, path
    return json.loads(path.read_bytes())


def validate_recipe(recipe, profile):
    assert recipe["schema"] == SCHEMA + "-recipe-v1"
    assert recipe["publication_authorized"] is recipe["replay_admitted"] is False
    assert recipe["qualified_profile"] is not None
    assert recipe["env"][recipe["profile_env"]] == recipe["qualified_profile"]["sha256"]
    predecessor = recipe["successor_to_266"]
    assert recipe["env"]["JETSTREAMER_EPOCH266_115114663_PROFILE_SHA256"] == predecessor["profile"]["sha256"]
    assert ref(predecessor["profile"]["path"]) == predecessor["profile"]
    for role in ("roster", "fleet", "build_drain"):
        assert ref(predecessor[role]["path"]) == predecessor[role]
    assert profile["schema"] == "foundation-epoch229-98977566-disk-trace-runtime-preparation-v1"
    assert profile["publication_authorized"] is False
    assert profile["runner_plan_candidate"]["unit"] == "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service"
    assert profile["bootstrap_slot"] == 98_939_266 and profile["slots"] == [98_939_267, 98_978_468]
    assert recipe["env"]["JETSTREAMER_EPOCH229_TRACE98977566_NODE_SHA256"] == profile["node"]["sha256"]
    assert recipe["env"]["JETSTREAMER_EPOCH229_TRACE98977566_WORKER_SHA256"] == profile["worker"]["sha256"]
    assert len(recipe["commands"]) == 5
    assert all(argv[0] == recipe["rustc"]["path"] for argv in recipe["commands"])


def main():
    assert os.geteuid() == 0 and __debug__ and len(sys.argv) == 3
    os.umask(0o077)
    admission_ref = {"path": sys.argv[1], "sha256": sys.argv[2]}
    assert Path(admission_ref["path"]) == KIT / "admission.json"
    admission = sealed(admission_ref)
    recipe_ref = admission["recipe"]
    assert Path(recipe_ref["path"]) == KIT / "recipe.json"
    recipe = sealed(recipe_ref)
    validate_recipe(recipe, sealed(recipe["qualified_profile"]))
    assert admission["schema"] == SCHEMA + "-admission-v1" and admission["unit"] == UNIT
    assert admission["builder"] == ref(Path(__file__).resolve())
    assert admission["revision"] == recipe["revision"] and admission["qualified_profile"] == recipe["qualified_profile"]
    assert admission["admission_issued"] is True
    assert admission["publication_authorized"] is admission["replay_admitted"] is False
    assert admission["cpus"] == sorted(CPU_SET) and os.sched_getaffinity(0) == CPU_SET
    assert admission["memory_bytes"] == MEMORY and admission["home_bytes"] == HOME and admission["scratch_bytes"] == TMPFS
    assert min(admission["margins"].values()) >= 0
    invocation = os.environ["INVOCATION_ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", invocation)
    group = Path("/sys/fs/cgroup/system.slice") / UNIT
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    assert int((group / "memory.max").read_text()) == MEMORY
    assert int((group / "memory.swap.max").read_text()) == 0
    scratch = os.statvfs(SCRATCH)
    assert scratch.f_frsize * scratch.f_blocks == TMPFS
    mounts = Path("/proc/self/mountinfo").read_text().splitlines()
    [mount] = [line for line in mounts if line.split()[4] == "/tmp"]
    fs, _, options = mount.split(" - ", 1)[1].split()
    assert fs == "tmpfs" and "noswap" in options.split(",")
    assert not list(OUTPUT.iterdir())
    assert ref(recipe["rustc"]["path"]) == recipe["rustc"]

    tree = Path(recipe["tree"])
    environment = {
        "PATH": "/usr/bin:/bin", "HOME": "/root", **recipe["env"],
        "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory",
        "GIT_CONFIG_VALUE_0": str(tree), "GIT_OPTIONAL_LOCKS": "0",
    }

    def git(*args):
        return subprocess.check_output(["/usr/bin/git", *args], cwd=tree, env=environment, timeout=15)

    assert git("rev-parse", "HEAD").decode().strip() == recipe["revision"]
    assert not git("status", "--porcelain")
    for name, expected in recipe["source"].items():
        assert digest(tree / name) == expected, name
    for path, expected in recipe["dependency_hashes"].items():
        assert digest(path) == expected, path
    for argv in recipe["commands"]:
        print("Compiling", argv[argv.index("-o") + 1], flush=True)
        subprocess.run(argv, cwd=tree, env=environment, check=True, timeout=220)

    tests = (
        ("roster-tests", "disk_trace_keeps_private_stderr_and_reserves_guard_sampling_growth", 1),
        ("roster-tests", "retained98233224::tests::", 2),
        ("roster-tests", "adjacent_98225281_uses_a_disjoint_cpu_group", 1),
        ("roster-tests", "keeper_mount_accepts_both_copy_and_readonly_states", 1),
        ("roster-tests", "fails_on_new_pid_cpu_or_invocation_even_with_the_same_image", 1),
        ("reader-tests", "outside_quote_requires_a_ready_226_pair_and_no_pending_or_live_work", 1),
    )
    for binary, pattern, count in tests:
        report = subprocess.check_output([SCRATCH / binary, pattern], cwd=tree, env=environment, text=True, timeout=45)
        print(report, flush=True)
        assert f"{count} passed;" in report and "0 failed;" in report, report

    loaded = {}
    depfiles = sorted(SCRATCH.glob("*.d"))
    assert len(depfiles) >= len(recipe["commands"])
    generated = SCRATCH / "libhorizon_singleton211_launch.rlib"
    for depfile in depfiles:
        for row in depfile.read_text().splitlines():
            _, separator, names = row.partition(": ")
            if not separator:
                continue
            for name in names.split():
                path = (tree / name).resolve()
                if path.is_relative_to(tree):
                    relative = str(path.relative_to(tree))
                    assert relative in recipe["source"], relative
                    assert digest(path) == recipe["source"][relative], relative
                    assert path.read_bytes() == git("show", f"{recipe['revision']}:{relative}"), relative
                    loaded[relative] = recipe["source"][relative]
                else:
                    assert str(path) in recipe["dependency_hashes"] or path == generated, path
    assert set(recipe["required_sources"]).issubset(loaded)

    artifact_bytes = sum((SCRATCH / name).stat().st_size for name in ARTIFACTS)
    assert artifact_bytes < HOME - (1 << 20), "linked outputs exceed admitted HOME space"
    artifacts = {}
    for name in ARTIFACTS:
        destination = OUTPUT / name
        with (SCRATCH / name).open("rb") as source, destination.open("xb") as target:
            shutil.copyfileobj(source, target)
            os.fchmod(target.fileno(), 0o500)
            target.flush()
            os.fsync(target.fileno())
        artifacts[name] = ref(destination)
    result_file = OUTPUT / "build.json"
    with result_file.open("x") as stream:
        os.fchmod(stream.fileno(), 0o400)
        json.dump({
            "schema": SCHEMA + "-result-v1", "invocation_id": invocation,
            "admission": admission_ref, "recipe": recipe_ref, "revision": recipe["revision"],
            "qualified_profile": recipe["qualified_profile"], "artifacts": artifacts,
            "compiled_sources": loaded, "publication_authorized": False, "replay_admitted": False,
        }, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(OUTPUT, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    print(json.dumps(ref(result_file)), flush=True)


if __name__ == "__main__":
    main()
