"""Verify the sealed inputs and the admitted namespace before the worker build."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

UNIT = "qa-foundation-230-99633916-retained-worker-build-v1.service"
CGROUP = f"/system.slice/{UNIT}"
ADMISSION = "foundation-epoch230-99633916-retained-worker-build-admission-v1"
RECIPE = "foundation-epoch230-99633916-retained-worker-recipe-v1"
KIT = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def bound(path, expected):
    assert digest(path) == expected, path
    return path


def prop(path, group):
    return (group / path).read_text().strip()


def findmount(path, fields):
    return subprocess.check_output(
        ["/usr/bin/findmnt", "-T", str(path), "-no", fields], text=True,
    ).strip()


def inputs():
    recipe = json.loads((KIT / "recipe.json").read_bytes())
    assert recipe["schema"] == RECIPE and recipe["publication_authorized"] is False
    assert recipe["worker_qualified"] is False
    tree = Path(recipe["tree"])
    assert tree.is_absolute()
    assert recipe["build_switch"] == "JETSTREAMER_EPOCH230_99633916_RETAINED"
    for filename, sha in recipe["files"].items():
        bound(KIT / filename, sha)
    subprocess.run(
        ["/usr/bin/sha256sum", "--strict", "--status", "-c", str(KIT / "source.SHA256SUMS")],
        cwd=tree, check=True,
    )
    for kind in ("toolchain_files", "registry_archives"):
        for file, sha in recipe["dependencies"][kind].items():
            bound(Path(file), sha)
    git_env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")
    for directory, revision in recipe["dependencies"]["git_checkouts"].items():
        cmd = ["/usr/bin/git", "-C", directory]
        result = subprocess.check_output(cmd + ["rev-parse", "HEAD", "HEAD^{tree}"], text=True, env=git_env)
        assert result.splitlines() == [revision["commit"], revision["tree"]]
        status = subprocess.check_output(cmd + ["status", "--porcelain", "--untracked-files=all"], text=True, env=git_env)
        assert set(status.splitlines()) <= {"?? .cargo-ok"}, directory
    return recipe


def admitted(recipe):
    assert __debug__ and os.geteuid() == os.getegid() == 1000
    assert Path("/proc/self/cgroup").read_text().splitlines() == [f"0::{CGROUP}"]
    invocation = os.environ["INVOCATION_ID"]
    assert len(invocation) == 32 and all(ch in "0123456789abcdef" for ch in invocation)
    assert {name for _, name in socket.if_nameindex()} == {"lo"}

    credential = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "admission.json"
    caps = json.loads(credential.read_bytes())
    terms = recipe["admission_terms"]
    assert caps["schema"] == ADMISSION
    assert caps["revision"] == recipe["revision"]
    assert caps["recipe"]["sha256"] == digest(KIT / "recipe.json")
    assert caps["actor"]["sha256"] == recipe["files"]["build.sh"]
    assert caps["preflight"]["sha256"] == recipe["files"]["preflight.py"]
    assert caps["publication_authorized"] is caps["replay_admitted"] is False
    assert caps["ram_bytes"] == terms["ram_bytes"] and caps["home_bytes"] == terms["home_bytes"]
    cpus = caps["cpus"]
    assert len(set(cpus)) == terms["logical_cpus"] and os.sched_getaffinity(0) == set(cpus)
    group = Path("/sys/fs/cgroup" + CGROUP)
    assert prop("memory.max", group) == str(terms["ram_bytes"])
    assert prop("memory.swap.max", group) == "0"
    effective = set()
    for cpu_range in prop("cpuset.cpus.effective", group).split(","):
        first, *last = map(int, cpu_range.split("-"))
        effective.update(range(first, (last[0] if last else first) + 1))
    assert effective == set(cpus)

    for directory in (recipe["tree"], recipe["cache"], recipe["toolchain"]):
        assert "ro" in findmount(directory, "OPTIONS").split(","), directory
    fstype, options = findmount("/tmp", "FSTYPE,OPTIONS").split()
    assert fstype == "tmpfs" and {"noswap", "rw", "nodev", "nosuid"} <= set(options.split(","))
    scratch = os.statvfs("/tmp")
    assert scratch.f_blocks * scratch.f_frsize == terms["scratch_bytes"]
    assert not list((KIT / "output").iterdir())


if __name__ == "__main__":
    assert __debug__
    assert sys.argv[1:] in ([], ["--check-static"])
    recipe = inputs()
    if not sys.argv[1:]:
        admitted(recipe)
    print(recipe["tree"], recipe["revision"])
