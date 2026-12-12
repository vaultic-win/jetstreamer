"""Bind the existing E229 launcher and runtime to the accepted six-CPU controls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
SOURCES = "scripts/horizon_foundation_delivery247_20261124/"
CURRENT = SOURCES + "epoch229_98994104_bank98989675_operator_v3/"
V2 = SOURCES + "epoch229_98994104_bank98989675_operator_v2/"
ACTOR = CURRENT + "verify_private.py"
OLD_ACTOR = SOURCES + "epoch229_98994104_bank98989675/verify_private.py"
JOINT = SOURCES + "epoch264_114149276_startup3/"
NATIVE = "tools/singleton211-launch/src/native262/foundation_roster/"
COLLECTOR = "tools/horizon266-overlap-compare/src/terminal/"
MEMORY_COPY = "jetstreamer-r2/src/fleet/focused_foundation_joint_memory_v1011.rs"
V = Path("/var/lib/jetstreamer")
STATE = V / "horizon229-98994104-bank98989675-disk-v1"
OPERATOR = V / "horizon229-98994104-bank98989675-operator-dec12-v2"
LAUNCHER = OPERATOR / "launch.py"
PREVIOUS = "dec4baeecc888514e45538d93c7d883af553b292453dc0f49de116830b363dbf"
OPERATOR_SEAL = "5a53d1c4826f16b69ac2eebf63c908333bc408ca9e6b4509e6c57c6b28943a5d"
LAUNCHER_SHA = "d4134e1e3df61e83f13a221e18c452c351a0faedc8dc30491c5cf1e0700da643"
ACTOR_SHA = "99cbe4836337ab847c18211b195864b062c9b7ce6e5fb9c5359b737681440f67"
BASELINE = "08ccafa13c70dfc19b8acee7709ef0a98117809d"
PRIVATE = "af822499d0b938a3631be6de889aa9202b0f2d95"
RESTORED = "e81bf57d79cf37e8c6c09ccb665a11be9e243d41"
STEM = "joint-264-229-v1012-dec12-v3"
ROLES = {"roster": "native", "collector": "collector", "fleet": "fleet"}
DONOR = "horizon230-99698428-joint-controls-v1008-dec12-v1-"
PRIOR = {
    "roster": (DONOR + "native", "a79741c5253a6c8ac8772d84baf1b1c806e97e6b8ebe494c70da692f6295f360"),
    "collector": (DONOR + "collector", "dc99be7c8c5cebfbc25de61fee3fded132e17658f471bfe5b1dd3d155a2a9097"),
    "fleet": ("horizon-joint-memory-v1011-dec12-v1-fleet", "b5e1f97e44ed765ac4d838089a6e69ba45db235d4bf7172e74b407b0670bddca"),
}
EXTRA = {
    "native262::foundation_roster::roster_tests::sixth_229_98994104_production_cpu_quote_and_guard_route_are_exact",
    "native262::foundation_roster::verification_handoff::tests::sixth229_verifier_binds_joint_registry_and_collector_aliases",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def local(source, digest, git, revision, tip):
    path = HERE.parents[2] / source
    raw = path.read_bytes()
    assert path.resolve(strict=True) == path and sha(raw) == digest
    assert raw == git("show", revision + ":" + source) == git("show", tip + ":" + source)
    return path


def expected(label, donor, extra):
    paths = set(donor["source_hashes"])
    tests = set(donor["additional_exact_tests"])
    tests.update(row["selector"] for row in extra[ROLES[label]])
    if label == "collector":
        paths.add(COLLECTOR + "hourly264_114149276_startup3.rs")
    else:
        paths.remove(OLD_ACTOR)
        paths.update((ACTOR, JOINT + "verify_private.py", NATIVE + "retained264_114149276_startup3.rs"))
    if label == "roster":
        tests.update(EXTRA)
    assert (len(paths), len(tests)) == {"roster": (322, 162), "collector": (139, 308), "fleet": (695, 62)}[label]
    return paths, tests


def check_build(label, build, donor, extra, drain):
    paths, tests = expected(label, donor, extra)
    assert build["source_revision"] == PRIVATE
    assert build["tests_passed"] is True and build["publication_authorized"] is False
    assert set(build["source_hashes"]) == paths
    if label != "collector":
        assert build["source_hashes"][ACTOR] == ACTOR_SHA
        assert build["source_hashes"][JOINT+"verify_private.py"] == '6f01c175e4c013e7d917551ec7c38956b68baf5698232721ef6f98a99ade445b'
    assert set(build["additional_exact_tests"]) == tests
    for test, result in build["additional_exact_tests"].items():
        assert f"test {test} ... ok" in result and "1 passed; 0 failed; 0 ignored" in result, test
    unit = f"qa-foundation-{STEM}-{ROLES[label]}.service"
    directory = V / f"horizon-{STEM}-{ROLES[label]}"
    assert drain["unit"] == unit
    assert drain["physically_drained"] is True and drain["publication_authorized"] is False
    assert drain["invocation_id"] == build["invocation_id"] and re.fullmatch("[a-f0-9]{32}", drain["invocation_id"])
    assert drain["pid1_success"] == build["pid1_success"] and drain["pid1_success"]
    assert drain["build"] == build["native_build"] and drain["launch"] == build["launch"]
    assert drain["build"]["path"] == str(directory / "output/build.json")
    assert drain["launch"]["path"] == str(directory / "launch.json")
    name = Path(donor["artifact"]["path"]).name
    assert build["artifact"]["path"] == str(directory / "output" / name)


def check_preserved(gate, ledger, revision, tip):
    assert ledger["private"] == PRIVATE and ledger["base"] == BASELINE
    assert ledger["previous_live_copies_preserved"] is True
    rows = ledger["canonical"]
    assert len(rows) == 8 and gate["SUPPLEMENTS"] == {key: row["compiled"] for key, row in rows.items()}
    originals = {key: row["canonical_sha256"] for key, row in rows.items()}
    for row in rows.values():
        assert originals.setdefault(row["previous_copy"], row["previous_sha256"]) == row["previous_sha256"]
    assert len(originals) == 13
    originals[MEMORY_COPY] = "b9afc733f86955781cd7cc9a2c4f6a7f38d4800acb939811b77d95f080cc63fd"
    gate["verify_rows"](originals, BASELINE)
    gate["verify_rows"]({key: row["sha256"] for key, row in rows.items()}, PRIVATE)
    current = originals | {row["compiled"]: row["sha256"] for row in rows.values()}
    for ref in {revision, tip}:
        gate["verify_rows"](current, ref)


def compare(old, previous, compare_v2, seal, revision, receipts, images):
    # Require the actual V2 release, including its fix to failed-unit turnover.
    compare_v2(old, previous, seal)
    assert previous["operator_seal"] == dict(path=str(OPERATOR/"deployment-seal-receipt.json"), sha256=OPERATOR_SEAL)
    assert previous["sixth229_98994104"]["launcher"] == {"path": str(LAUNCHER), "sha256": LAUNCHER_SHA}
    assert set(receipts) == set(images) == set(ROLES)
    return dict(previous, operator_revision=revision, native_builds=receipts,
                roster=images["roster"], fleet=images["fleet"],
                sixth229_98994104=dict(previous["sixth229_98994104"], collector=images["collector"]))


def qualified(args):
    assert __debug__ and os.geteuid() == 0 and re.fullmatch("[0-9a-f]{40}", args.revision)
    assert sha(LAUNCHER.read_bytes()) == LAUNCHER_SHA
    v = runpy.run_path(str(LAUNCHER))
    h = v["common"]()
    git = h["git"]
    tip = git("rev-parse", "origin/account-updates").decode().strip()
    git("merge-base", "--is-ancestor", RESTORED, args.revision)
    git("merge-base", "--is-ancestor", args.revision, tip)
    def check(source, digest):
        return local(source, digest, git, args.revision, tip)
    check(CURRENT+"seal_dispatch.py", sha(Path(__file__).read_bytes()))
    check(V2+"launch.py", LAUNCHER_SHA)
    check(ACTOR, ACTOR_SHA)
    v2 = runpy.run_path(str(check(V2+"seal_dispatch.py", "f6684d8f54087be726a477e69ac3c65643cc244cf0c27042de5ddc4c55fa561d")))
    gate = runpy.run_path(str(check(JOINT+"source_gate.py", "e8ba527851a7ba972c1656d373ceefeebb0c85ebf93dd49a56a33d37de7d18f4")))
    ledger = json.loads(check(JOINT+"prepared/startup3-relocations.json", "e96e21d71d03d5bb29d27fd2973147c89b054b7e0288b537c2ed7572ca7e0326").read_bytes())
    extra = json.loads(check(JOINT+"prepared/control-selectors.json", "9006e6186ee3d6c1f17bf5d603aac108e9a3db00401d1efb78acce9b0d76eafd").read_bytes())
    check_preserved(gate, ledger, args.revision, tip)
    ref, bound = h["reference"], h["bound"]
    old = bound(dict(path=str(STATE/f"dispatch-release-{v2['OLD']}.json"), sha256=v2["OLD"]))
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    assert old["boot_id"] == boot and old["admission_issued"] is old["publication_authorized"] is False
    assert ref(STATE/"launch.py") == old["sixth229_98994104"]["launcher"]
    assert ref(STATE/"deployment-seal-receipt.json") == old["runtime_seal"]
    assert bound(old["runtime_seal"])["destination"] == str(STATE)
    assert old["sixth229_98994104"]["profile"] == ref(STATE/"profile.json") == v["PROFILE"]
    assert old["sixth229_98994104"]["preflight"] == ref(STATE/"preflight.json") == v["PREFLIGHT"]
    assert old["sixth229_98994104"]["startup"] == ref(v["STARTUP"]["path"]) == v["STARTUP"]
    previous = bound(dict(path=str(STATE/f"dispatch-release-{PREVIOUS}.json"), sha256=PREVIOUS))
    assert previous["sixth229_98994104"]["launcher"] == ref(LAUNCHER)
    seal = bound(previous["operator_seal"])
    receipts, images = {}, {}
    for label, role in ROLES.items():
        kit = V / f"horizon-{STEM}-{role}"
        assert getattr(args, label) == kit/"accepted-build.json"
        prior, digest = PRIOR[label]
        donor = bound(dict(path=str(V/prior/"accepted-build.json"), sha256=digest))
        proof = ref(getattr(args, label))
        build = bound(proof)
        drain = bound(ref(kit/"verified-drain.json"))
        check_build(label, build, donor, extra, drain)
        assert set(v2["REQUIRED_TESTS"][label]) <= build["additional_exact_tests"].keys()
        assert build["artifact"] == ref(build["artifact"]["path"])
        assert gate["verify"](label, build, args.revision, tip) == PRIVATE
        launch = bound(build["launch"])
        unit = bound(launch["admission"])["unit"]
        assert unit == drain["unit"] and launch["owner"]["InvocationID"] == drain["invocation_id"]
        h["drained"](unit)
        assert h["clean_success"](unit, drain["invocation_id"], boot.replace("-", "")) == drain["pid1_success"]
        receipts[label] = proof
        images[label] = build["artifact"]
    body = compare(old, previous, v2["compare_release"], seal, args.revision, receipts, images)
    assert git("rev-parse", "origin/account-updates").decode().strip() == tip
    return body, v, h


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ROLES:
        parser.add_argument("--"+key, type=Path, required=True)
    parser.add_argument("--revision", required=True)
    body, v, h = qualified(parser.parse_args())
    assert not v["ROOT"].exists() and not (STATE/"admission.json").exists()
    digest = sha(v["encoded"](body))
    proof = h["publish"](STATE/f"dispatch-release-{digest}.json", body)
    assert proof["sha256"] == digest
    print(json.dumps(proof))


if __name__ == "__main__":
    main()
