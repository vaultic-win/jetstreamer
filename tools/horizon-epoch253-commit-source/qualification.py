"""Render the E253 qualification plan using source and the E256 plan only.

This renderer has no process or build-cache interface. The admitted build must
rehash compiler, libraries, historical evidence and source before use.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tomllib

HERE = Path(__file__).resolve().parent
DONOR = HERE.parent / "horizon-epoch256-commit-source"
ROOT = HERE.parent.parent
DEFAULT_OUT = Path("/var/lib/jetstreamer/horizon253-terminal-build-dec12-v1/output")
BASE = "d8a218d4be35ce75c983b87f601bd2351ce199f0"
PLAN_SHA = "c27caf5618cf8e7ae73fc95d9c3f5516f90706d16eabeeee78a544f40cf011ce"
BINS = ("horizon-epoch257-commit-source", DONOR.name, HERE.name)
NEW_FIXTURE = "tests::epoch253_actual_static_custody_rejects_changed_guards_mounts_and_checkpoint"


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


def plan(out):
    assert __debug__ and out.is_absolute() and ".." not in out.parts and "," not in str(out)
    source = DONOR / "qualification-plan.json"
    raw = source.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PLAN_SHA
    old = json.loads(raw)
    assert old["schema"] == "foundation-epoch256-standalone-terminal-qualification-plan-v1"
    assert len(old["dependencies"]) == 36 and len(old["prior_evidence"]) == 7
    assert not old["features"] and not old["rustflags"]
    # Retain the two earlier suites and every argument except the two root paths.
    data = json.loads(raw.decode().replace(old["checkout"], str(ROOT))
                      .replace(old["output_directory"], str(out)))
    assert len(data["compiler_commands"]) == 4
    for name in ("Cargo.toml", "Cargo.lock"):
        assert (DONOR / name).read_bytes().replace(BINS[1].encode(), BINS[2].encode()) == (HERE / name).read_bytes()
    packages = tomllib.loads((HERE / "Cargo.lock").read_text())["package"]
    assert [pkg for pkg in packages if "checksum" in pkg] == data["locked_registry_packages"]
    assert list(tomllib.loads((HERE / "Cargo.toml").read_text())["dependencies"]) == data["direct_dependencies"]
    for name, digest in data["source_hashes"].items():
        assert ref(ROOT / name)["sha256"] == digest, name
    for name in BINS[:2]:
        suite = selectors(HERE.parent / name)
        assert sorted(key for key in suite if not suite[key]) == data["normal_tests"][name]["must_pass"]
        assert [key for key in suite if suite[key]] == [data["additional_exact_tests"][name]["must_pass"]]
    suite = selectors(HERE)
    assert len(suite) == 14 and sum(suite.values()) == 1 and suite[NEW_FIXTURE]
    for command in data["compiler_commands"][2:4]:
        data["compiler_commands"].append([
            arg.replace(BINS[1], BINS[2]).replace(BINS[1].replace("-", "_"), BINS[2].replace("-", "_"))
            for arg in command])
    test = str(out / (BINS[2] + "-tests"))
    data["normal_tests"][BINS[2]] = {
        "command": [test, "--test-threads=1"],
        "must_pass": sorted(key for key in suite if not suite[key])}
    data["additional_exact_tests"][BINS[2]] = {
        "command": [test, "--ignored", "--exact", NEW_FIXTURE, "--test-threads=1"],
        "must_pass": NEW_FIXTURE, "requires": "17 E253 recorded control files only"}
    for file in [HERE / "Cargo.toml", HERE / "Cargo.lock", *sorted((HERE / "src").rglob("*"))]:
        if file.is_file():
            data["source_hashes"][str(file.relative_to(ROOT))] = ref(file)["sha256"]
    data.update(schema="foundation-epoch253-standalone-terminal-qualification-plan-v1",
                source_base=BASE, donor_plan={"path":str(source.relative_to(ROOT)), "sha256":PLAN_SHA},
                static_command=[str(out / BINS[2]), "--check-epoch253-custody"],
                donor_static_command=data["static_command"],
                static_inputs=json.loads((HERE / "src/custody.json").read_bytes()),
                dormant_actions=["--epoch253", "--reconcile-epoch253"])
    assert len({r["must_pass"] for r in data["additional_exact_tests"].values()}) == 3
    assert len(data["static_inputs"]) == 17 and len(data["source_hashes"]) == 27
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    print(json.dumps(plan(parser.parse_args().output), sort_keys=True, indent=2))
