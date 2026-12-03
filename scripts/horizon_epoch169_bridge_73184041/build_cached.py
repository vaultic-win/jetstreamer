"""Compile the bridge utilities from exact repository and cached library inputs."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent.relative_to(ROOT)
JOINT = Path("scripts/horizon_epoch168_joint_capacity_20261126_v1/joint-source-compare")
BRANCH = "refs/remotes/origin/account-updates"
TOOLCHAIN = "1.98.0"
RETAINED = Path("tools/horizon266-dense-prefix/src/bin")
TARGETS = ("verify_left_prefix", "probe_bridge_bank", "inspect_retained_bridge", "verify_retained_poh",
           "verify_repair_prefix")
SOURCE_FILES = (
    HERE / "build_cached.py",
    HERE / "cache_inputs.json",
    HERE / "verify_left_prefix.rs",
    HERE / "probe_bridge_bank.rs",
    HERE / "inspect_retained_bridge.rs",
    JOINT / "prefix_view.rs",
    JOINT / "selected_prefix.rs",
)
CACHE_SOURCE_PATHS = (
    "Cargo.toml",
    "Cargo.lock",
    "jetstreamer-horizon",
    "historical-runtime/protocol-current",
    "historical-runtime/protocol-schema",
    # The verifier example is a separate binary. The retained PoH target
    # binds its included PoH source directly in source_binding.
    ":(exclude)jetstreamer-horizon/examples/verify_archive.rs",
    ":(exclude)jetstreamer-horizon/examples/verify_archive/poh.rs",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode().strip()


def digest(path):
    with path.open("rb") as fd:
        return hashlib.file_digest(fd, "sha256").hexdigest()


def source_binding(commit, target):
    binding = {}
    sources = SOURCE_FILES
    if target == "probe_bridge_bank":
        sources += (HERE / "probe_predecessor.rs",)
    if target == "verify_repair_prefix":
        sources += (HERE / "verify_repair_prefix.rs",)
    if target == "verify_retained_poh":
        sources += (RETAINED / "verify_retained_poh.rs", RETAINED / "verify_retained_buckets.rs",
                    Path("jetstreamer-horizon/examples/verify_archive/poh.rs"),
                    Path("historical-runtime/v1_0_8/worker/src/poh_backend.rs"))
    for path in sources:
        command = ["git", "show", f"{commit}:{path}"]
        tracked = subprocess.check_output(command, cwd=ROOT)
        local = ROOT / path
        require(local.resolve(strict=True) == local, f"non-canonical source path: {path}")
        require(tracked == local.read_bytes(), f"source differs from {commit}: {path}")
        binding[str(path)] = hashlib.sha256(tracked).hexdigest()
    return binding


def cache_binding(cache, paths, lock):
    binding = {}
    for relative in sorted(paths):
        path = cache / relative
        require(path.resolve(strict=True) == path, f"non-canonical cache entry: {path}")
        sha = digest(path)
        require(sha == lock["sha256"][relative], f"cached artifact digest changed: {path}")
        binding[relative] = sha
    return binding


def build(args):
    commit = args.source_commit
    require(
        re.fullmatch("[0-9a-f]{40}", commit) and git("rev-parse", "HEAD") == commit,
        "use the exact full commit at this checkout's HEAD",
    )
    upstream = git("rev-parse", "--verify", BRANCH)
    if not args.fixture:
        subprocess.run(["git", "merge-base", "--is-ancestor", commit, upstream],
                       cwd=ROOT, check=True)
    source = source_binding(commit, args.target)
    lock = json.loads((ROOT / HERE / "cache_inputs.json").read_bytes())
    require(lock["schema"] == "horizon-169-bridge-cache-inputs-v1", "unexpected cache lock")
    subprocess.run(["git", "diff", "--quiet", lock["source_commit"], commit,
                    "--", *CACHE_SOURCE_PATHS], cwd=ROOT, check=True)

    cache = args.release_cache
    require(cache.is_absolute() and cache.resolve(strict=True) == cache,
            "give an absolute canonical release cache")
    out = args.output
    require(out.is_absolute() and out.parent.resolve(strict=True) == out.parent,
            "give a fresh absolute output path under an existing canonical directory")
    recipe = "verify_left_prefix" if args.target == "verify_repair_prefix" else args.target
    target = lock["targets"][recipe]
    cache_paths = set(target["extern"].values()) | set(target["native"])
    cached = cache_binding(cache, cache_paths, lock)
    extra = args.poh_cache
    extra_inputs = target.get("poh_cache", {})
    require(bool(extra) == bool(extra_inputs), "only retained PoH requires --poh-cache")
    if extra_inputs:
        require(extra.is_absolute() and extra.resolve(strict=True) == extra,
                "give an absolute canonical PoH cache")
        extra_lock = {"sha256": extra_inputs["sha256"]}
        extra_cached = cache_binding(extra, extra_lock["sha256"], extra_lock)
    rustc = ["rustup", "run", TOOLCHAIN, "rustc"]
    version = subprocess.check_output([*rustc, "--version"], cwd=ROOT, text=True).strip()
    require(version == lock["rustc_version"], "unexpected Rust compiler")

    out.mkdir(mode=0o700)
    artifact = out / args.target.replace("_", "-")
    command = [
        *rustc, "--edition=2024", "-O",
        "--remap-path-prefix", f"{ROOT}=/source/jetstreamer",
        "-L", f"dependency={cache / 'deps'}",
    ]
    if extra_inputs:
        command.extend(["-L", f"dependency={extra / 'deps'}", "-l", "stdc++",
                        "--extern", f"sha2_fast={extra / extra_inputs['sha2_fast']}"])
    for native in sorted({(cache / name).parent for name in target["native"]}):
        command.extend(["-L", f"native={native}"])
    for name, relative in sorted(target["extern"].items()):
        command.extend(["--extern", f"{name}={cache / relative}"])
    root = RETAINED if args.target == "verify_retained_poh" else HERE
    source_path = ROOT / root / f"{args.target}.rs"
    subprocess.run([*command, source_path, "-o", artifact], cwd=out, check=True)
    artifacts = {artifact.name: digest(artifact)}
    if args.fixture:
        fixtures = out / f"{artifact.name}-tests"
        subprocess.run([*command, "--test", source_path, "-o", fixtures],
                       cwd=out, check=True)
        fixture_env = dict(os.environ, RUST_MIN_STACK=str(64 << 20))
        subprocess.run([fixtures, "--test-threads=1"], cwd=ROOT, env=fixture_env, check=True)
        artifacts[fixtures.name] = digest(fixtures)

    require(source_binding(commit, args.target) == source, "source changed during compilation")
    require(cache_binding(cache, cache_paths, lock) == cached,
            "cached artifacts changed during compilation")
    if extra_inputs:
        require(cache_binding(extra, extra_lock["sha256"], extra_lock) == extra_cached,
                "PoH cache inputs changed during compilation")
    receipt = {
        "schema": "horizon-169-bridge-verifier-build-v1",
        "source_commit": commit,
        "observed_account_updates": upstream,
        "published_source_bound": not args.fixture,
        "fixture": args.fixture,
        "cache_source_commit": lock["source_commit"],
        "rustc": version,
        "source_sha256": source,
        "cached_sha256": cached,
        "artifacts": artifacts,
        "build_argv": [*command, str(source_path), "-o", str(artifact)],
    }
    if extra_inputs:
        receipt["poh_cache"] = {"path": str(extra), "sha256": extra_cached}
    with (out / "BUILD.json").open("x") as fd:
        json.dump(receipt, fd, indent=2, sort_keys=True)
        fd.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=TARGETS)
    parser.add_argument("source_commit")
    parser.add_argument("release_cache", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--poh-cache", type=Path,
                        help="release cache containing the locked SHA-2 compress build")
    parser.add_argument("--fixture", action="store_true",
                        help="run local fixture tests without declaring the build published")
    args = parser.parse_args()
    try:
        build(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"build_cached: {error}\n")


if __name__ == "__main__":
    main()
