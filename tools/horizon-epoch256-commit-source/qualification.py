"""Render E256 offline compiler and test vectors. Never execute a vector."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tomllib

HERE = Path(__file__).resolve().parent
DONOR = HERE.parent / "horizon-epoch257-commit-source"
ROOT = HERE.parent.parent
TOOLCHAIN = Path("/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu")
TARGET = Path("/home/ubuntu/.jetstreamer-private/epoch263-commit-source-v2.HaCVvise")
DEPS = TARGET / "debug/deps"
DEFAULT_OUT = Path("/var/lib/jetstreamer/horizon256-terminal-build-dec12-v1/output")
BASE = "9ca62b97de9a263f2ebc4acdbd1e5e61447ab4be"
ORIGINAL = "01d618ae5638fffafcf7527d8312b4323fa55913"
EXTERNS = {
    "anyhow": "57cee97fa7b587ba",
    "base64": "ee100958bdc4c744",
    "bs58": "8458dfb76ca426f9",
    "libc": "4c7c0b896c3df688",
    "serde_json": "c36e60f6107d63ed",
    "sha2": "71ab3698e33ef019",
}
BINS = ("horizon-epoch257-commit-source", "horizon-epoch256-commit-source")
PROD, TEST = "2ad18250df41791b", "f09945cbfb9fd7de"
RETAINED = "f5c4ec79935c0270afbb1ab6a9a3fd1b06aefdc54d6d0828f9c613b3ddf9b088"
OLD_FIXTURE = "hourly230::tests::first_7871_reads_the_accepted_source_and_predecessor"
NEW_FIXTURE = "tests::actual_static_custody_rejects_changed_guard_admission_and_checkpoint"


def ref(path):
    before = path.lstat()
    assert path.is_file() and path.resolve(strict=True) == path
    data = path.read_bytes()
    after = path.lstat()
    assert before.st_size == len(data) == after.st_size
    assert (before.st_dev, before.st_ino, before.st_mtime_ns, before.st_ctime_ns) == (
        after.st_dev, after.st_ino, after.st_mtime_ns, after.st_ctime_ns)
    return dict(path=str(path), sha256=hashlib.sha256(data).hexdigest(), size=len(data))


def selectors(folder):
    result = {}
    for path in sorted((folder / "src").rglob("*.rs")):
        prefix = "" if path.stem in ("main", "tests") else f"{path.stem}::"
        matches = re.findall(r'#\[test\]\s*(#\[ignore[^\n]*\]\s*)?fn\s+(\w+)\(', path.read_text())
        for ignored, name in matches:
            selector = prefix + "tests::" + name
            assert selector not in result
            result[selector] = bool(ignored)
    return result


def command(folder, binary, is_test, out):
    dest = out / (binary + ("-tests" if is_test else ""))
    argv = [str(TOOLCHAIN / "bin/rustc"), "--crate-name", binary.replace("-", "_"),
            "--edition=2024", str(folder / "src/main.rs")]
    argv += ["--test"] if is_test else ["--crate-type", "bin"]
    argv += [f"--emit=dep-info={dest}.d,link={dest}",
             "-C", "embed-bitcode=no", "-C", "debuginfo=2",
             "--check-cfg", "cfg(docsrs,test)", "--check-cfg", "cfg(feature, values())",
             "-L", f"dependency={DEPS}"]
    for name, tag in EXTERNS.items():
        argv += ["--extern", f"{name}={DEPS}/lib{name}-{tag}.rlib"]
    return argv


def plan(out):
    assert __debug__ and out.is_absolute() and ".." not in out.parts and "," not in str(out)
    pins = json.loads((HERE / "src/custody.json").read_bytes())
    locked = tomllib.loads((DONOR / "Cargo.lock").read_text())["package"]
    for name in ("Cargo.toml", "Cargo.lock"):
        assert (DONOR / name).read_bytes().replace(BINS[0].encode(), BINS[1].encode()) == (HERE / name).read_bytes()
    direct = tomllib.loads((DONOR / "Cargo.toml").read_text())["dependencies"]
    assert set(direct) == EXTERNS.keys()
    evidence = [ref(TARGET / ".rustc_info.json")]
    roots = []
    for tag, kind in ((PROD, "bin"), (TEST, "test-bin")):
        file = TARGET / "debug/.fingerprint" / (BINS[0] + "-" + tag) / (kind + "-" + BINS[0] + ".json")
        meta = json.loads(file.read_bytes())
        assert meta["features"] == meta["declared_features"] == "[]" and meta["rustflags"] == []
        assert {dep[1] for dep in meta["deps"]} == set(direct)
        binary = DEPS / ("horizon_epoch257_commit_source-" + tag)
        depfile = binary.with_suffix(".d")
        deps = depfile.read_text().splitlines()[0].split(": ", 1)[1].split()
        assert set(deps) == {str(p.relative_to(DONOR)) for p in (DONOR / "src").rglob("*.rs")}
        if tag == PROD:
            assert ref(binary)["sha256"] == RETAINED
        evidence.extend([ref(file), ref(depfile), ref(binary)])
        roots.append({"profile": meta["profile"], "deps": meta["deps"], "sources": deps})
    assert roots[0]["deps"] == roots[1]["deps"]
    libraries = sorted([*DEPS.glob("*.rlib"), *DEPS.glob("*.rmeta")])
    assert len(libraries) == 36
    for name, tag in EXTERNS.items():
        assert DEPS / f"lib{name}-{tag}.rlib" in libraries
    commands, normal, fixtures, sources = [], {}, {}, {}
    for directory, binary, count, fixture in (
            (DONOR, BINS[0], 7, OLD_FIXTURE), (HERE, BINS[1], 12, NEW_FIXTURE)):
        suite = selectors(directory)
        assert sum(suite.values()) == 1 and suite[fixture] and len(suite) == count + 1
        commands.extend([command(directory, binary, flag, out) for flag in (False, True)])
        test = str(out / (binary + "-tests"))
        normal[binary] = {"command": [test, "--test-threads=1"],
                          "must_pass": sorted(key for key in suite if not suite[key])}
        fixtures[binary] = {"command": [test, "--ignored", "--exact", fixture, "--test-threads=1"],
                            "must_pass": fixture, "requires": "historical E230 evidence" if directory == DONOR
                            else "16 E256 recorded control files only"}
        for path in [directory / "Cargo.toml", directory / "Cargo.lock", *sorted((directory / "src").rglob("*"))]:
            if path.is_file():
                sources[str(path.relative_to(ROOT))] = ref(path)["sha256"]
    return {
        "schema": "foundation-epoch256-standalone-terminal-qualification-plan-v1",
        "source_base": BASE, "original_collector_revision": ORIGINAL, "checkout": str(ROOT),
        "source_hashes": sources, "output_directory": str(out),
        "prior_evidence": evidence, "prior_cargo_profiles": roots,
        "command_provenance": "Explicit equivalent rustc vectors reconstructed from E263-v3 Cargo fingerprints, dep-info and rlibs. Original raw compiler argv were not recorded.",
        "features": [], "rustflags": [], "edition": "2024", "direct_dependencies": list(EXTERNS),
        "locked_registry_packages": [p for p in locked if "checksum" in p],
        "compiler": ref(TOOLCHAIN / "bin/rustc"), "dependencies": [ref(p) for p in libraries],
        "compiler_commands": commands, "normal_tests": normal, "additional_exact_tests": fixtures,
        "static_command": [str(out / BINS[1]), "--check-epoch256-custody"],
        "static_inputs": pins, "dormant_actions": ["--epoch256", "--reconcile-epoch256"],
        "compiler_run": False, "terminal_observed": False, "publication_authorized": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    print(json.dumps(plan(parser.parse_args().output), sort_keys=True, indent=2))
