"""Seal the measured namespace helper on the epoch 227 compiler roster."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
base = runpy.run_path(str(HERE / "prepare_helper.py"))
TREE, METADATA = base["TREE"], base["M"]
KIT = base["KIT"].with_name("horizon231-99950049-namespace-helper-build-dec12-v2")
PRICING = HERE.parent / "epoch212_91671049_parent"


def members(revision, release_ref):
    runtime = (TREE / base["REL"]).read_bytes()
    result = base["render"](revision, runtime, release_ref)
    old_name = "231-99950049-namespace-helper-build-dec12-v1"
    new_name = "231-99950049-namespace-helper-build-dec12-v2"
    for name in ("admit.py", "build.py", "verify-drain.py", "sources.json"):
        assert old_name.encode() in result[name], name
        result[name] = result[name].replace(old_name.encode(), new_name.encode())
    old_mask = b"os.sched_getaffinity(0)=={30,31}"
    assert result["build.py"].count(old_mask) == 1
    result["build.py"] = result["build.py"].replace(old_mask, b"os.sched_getaffinity(0)=={38,39}")
    actor = result["admit.py"].decode()
    assert actor.count("CPUS={30,31}") == 1 and actor.count("30-31") == 3
    old_fit = "['live'](basis,kit,cpus,ram,disk)"
    assert actor.count(old_fit) == 1
    actor = actor.replace(old_fit, "['live'](basis,kit,cpus,ram,disk,ref(RELEASE))")
    actor = actor.replace("CPUS={30,31}", "CPUS={38,39}").replace("30-31", "38-39")
    result["admit.py"] = actor.encode()
    for name in ("fit.py", "controller227_next.py"):
        result[name] = (PRICING / name).read_bytes()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--native-release", nargs=2, required=True)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    assert os.geteuid() == 0 and __debug__
    git = ["git", "-c", "safe.directory=" + str(TREE), "-C", str(TREE)]
    assert subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() == args.revision
    assert not subprocess.check_output(git + ["status", "--porcelain"])
    subprocess.run(git + ["merge-base", "--is-ancestor", args.revision, "origin/account-updates"], check=True)
    for path in (Path(__file__), HERE / "prepare_helper.py", TREE / base["REL"], PRICING / "fit.py", PRICING / "controller227_next.py", PRICING / "qualified_release.py"):
        assert subprocess.check_output(git + ["show", "origin/account-updates:" + str(path.relative_to(TREE))]) == path.read_bytes()
    accepted = METADATA["bound"]({"path": str(base["OLD"] / "accepted-build.json"), "sha256": "e68d7b4cce7a39b357f7534efff433b276ec47db4ab21c6ac25be78d682b3892"})
    assert accepted["normal_tests_passed"] == 10 and accepted["cgroup_drained"]
    release_ref = dict(zip(("path", "sha256"), args.native_release, strict=True))
    qualify = runpy.run_path(str(PRICING / "qualified_release.py"))
    assert qualify["generation"](release_ref) == qualify["NEXT227"]
    release = qualify["native"](release_ref, METADATA["bound"], lambda p: METADATA["reference"](Path(p), 512 << 20), METADATA["closed"])
    build = METADATA["bound"](release["build"])
    assert build["artifact"] == release["roster"]
    METADATA["artifact"](build["artifact"])
    qualify["current_sources"](TREE, build)
    assert args.stage.is_absolute() and not KIT.exists()
    contents = members(args.revision, release_ref)
    for name, body in contents.items():
        if name.endswith(".py"):
            ast.parse(body)
    args.stage.mkdir(mode=0o700)
    rows = []
    for name, body in contents.items():
        item = METADATA["write"](args.stage / name, body)
        rows.append(dict(name=name, source=item["path"], sha256=item["sha256"], mode=0o444))
    plan = METADATA["write"](args.stage / "deployment-plan.json", dict(schema="jetstreamer-sealed-deployment-plan-v1", destination=str(KIT), members=rows))
    if args.seal:
        sealer = base["V"] / "horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment"
        digest = "2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853"
        assert hashlib.sha256(sealer.read_bytes()).hexdigest() == digest
        subprocess.run([sealer, plan["path"], "--plan-sha256", plan["sha256"], "--self-sha256", digest], check=True)
        (KIT / "output").mkdir(mode=0o700)
    print(json.dumps(plan))


if __name__ == "__main__":
    main()
