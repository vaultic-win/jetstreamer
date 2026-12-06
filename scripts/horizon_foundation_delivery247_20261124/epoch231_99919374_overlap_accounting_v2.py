"""Bind the corrected epoch 231 owner census to the existing Foundation cadence."""

import hashlib
import os
from pathlib import Path
import runpy
import sys
import time


BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
ORIGINAL = CONTROL / "epoch231_99919374_repair_overlap_cadence.py"
OPERATOR = CONTROL / "epoch231_99919374_repair_overlap.py"
prior = runpy.run_path(str(ORIGINAL))
ops = runpy.run_path(str(prior["SUPPORT"]))
ref, bound, props, seal, run = (ops[k] for k in ("ref", "bound", "props", "seal", "run"))
assert ref(prior["SUPPORT"])["sha256"] == prior["SUPPORT_SHA"]
previous = prior["checked_release"](ops)
BUILD = BASE / "horizon231-99919374-repair-overlap-roster-build-v3"
RELEASE = BASE / "horizon231-99919374-repair-overlap-roster-release-v2/acceptance.json"
UNIT = prior["UNIT"]
FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup"


def checked_release():
    release = bound(ref(RELEASE))
    proof = bound(release["qualification"])
    assert release["schema"] == "foundation-epoch231-99919374-repair-overlap-roster-release-v2"
    assert release["previous_release"] == ref(prior["RELEASE"])
    assert release["binding"] == ref(Path(__file__).resolve())
    assert proof["same_cutoff_equivalent"] and not proof["admission_issued"]
    assert proof["roster"] == release["roster"] == ref(release["roster"]["path"])
    assert release["scope"] == previous["scope"] and not release["publication_authorized"]
    return release


def owner_identity(data):
    return {name: {k: row["systemd"][k] for k in FIELDS.split(",")}
            for name, row in data["owners"].items() if name != UNIT}


def install(tree):
    operator = runpy.run_path(str(OPERATOR))
    build = bound(ref(BUILD / "output/build.json"))
    recipe = bound(ref(BUILD / "recipe.json"))
    _, cursor = ops["closed"]("qa-foundation-231-99919374-repair-overlap-roster-build-v3.service",
                             build["invocation_id"])
    assert build["invocation_id"] == bound(ref(BUILD / "launch.json"))["owner"]["InvocationID"]
    assert build["revision"] == recipe["revision"]
    assert build["recipe_sha256"] == ref(BUILD / "recipe.json")["sha256"]
    git = operator["git"]
    branch = git(tree, "rev-parse", "origin/account-updates").decode().strip()
    git(tree, "merge-base", "--is-ancestor", build["revision"], branch)
    for name, digest in recipe["sources"].items():
        assert hashlib.sha256(git(tree, "show", f"{branch}:{name}")).hexdigest() == digest, name
    staged = Path(__file__).read_bytes()
    name = Path(__file__).name
    assert staged == git(tree, "show", f"{branch}:scripts/horizon_foundation_delivery247_20261124/{name}")
    cutoff, timer = operator["cadence_snapshot"](previous["binding"])
    older, old = operator["census"](previous["roster"])
    newer, new = operator["census"](build["roster"])
    assert owner_identity(old) == owner_identity(new)
    assert old["periodic_guards"].keys() == new["periodic_guards"].keys()
    for key, guard in old["periodic_guards"].items():
        assert all(guard[field] == new["periodic_guards"][key][field]
                   for field in ("unit", "timer", "timer_invocation_id"))
    comparator = ref(prior["OVERLAP"] / "launch.json")
    assert new["active_verification_231_launch"] == comparator
    expected = bound(comparator)["owner"]
    assert all(expected[k] == new["owners"][UNIT]["systemd"][k] for k in expected)
    assert old["active_verification_231_launch"] is None
    assert new["capacity"]["required_hard_memory_bytes"] - old["capacity"]["required_hard_memory_bytes"] == 16 << 30
    assert new["capacity"]["protected_226_suffix_state"] == old["capacity"]["protected_226_suffix_state"] == "verified-closed"
    assert new["capacity"]["fits"] and not new["admission_issued"]
    with operator["cycle_lock"]():
        assert operator["cadence_snapshot"](previous["binding"]) == (cutoff, timer)
        assert all(props(unit, FIELDS) == owner for unit, owner in owner_identity(new).items())
        assert props(UNIT, FIELDS) == expected
        for guard in new["periodic_guards"].values():
            assert props(guard["timer"], "ActiveState,InvocationID") == {
                "ActiveState": "active", "InvocationID": guard["timer_invocation_id"]}
        proof = seal(BUILD / "live-census-qualification.json", {
            "baseline_census": older, "corrected_census": newer, "roster": build["roster"],
            "live_comparator": comparator, "build": ref(BUILD / "output/build.json"),
            "compiler_exit_cursor": cursor, "same_cutoff_equivalent": True,
            "admission_issued": False, "publication_authorized": False,
        })
        binding = CONTROL / name
        with binding.open("xb") as file:
            os.fchmod(file.fileno(), 0o400)
            file.write(staged)
            file.flush()
            os.fsync(file.fileno())
        RELEASE.parent.mkdir(mode=0o700)
        result = seal(RELEASE, {
            "schema": "foundation-epoch231-99919374-repair-overlap-roster-release-v2",
            "previous_release": ref(prior["RELEASE"]), "binding": ref(binding),
            "qualification": proof, "scope": previous["scope"], "roster": build["roster"],
            "publication_authorized": False,
        })
        assert runpy.run_path(str(binding))["checked_release"]() == bound(result)
        service = operator["SERVICE"]
        dropins = Path("/etc/systemd/system") / f"{service}.d"
        dropin = dropins / ("z" * 247 + "-50.conf")
        assert all(path.name < dropin.name for path in dropins.glob("*.conf"))
        try:
            with dropin.open("x") as file:
                os.fchmod(file.fileno(), 0o644)
                file.write(f"[Service]\nExecStart=\nExecStart=/usr/bin/python3 -B {binding} run\n")
                file.flush()
                os.fsync(file.fileno())
            run("systemctl", "daemon-reload", timeout=35)
            after, unchanged_timer = operator["cadence_snapshot"](ref(binding))
            assert unchanged_timer == timer
            assert set(after["OnSuccess"].split()) == set(cutoff["OnSuccess"].split())
            assert all(props(unit, FIELDS) == owner for unit, owner in owner_identity(new).items())
            assert props(UNIT, FIELDS) == expected
        except BaseException:
            if dropin.exists():
                dropin.rename(BUILD / f"disabled-census-correction-{time.time_ns()}.conf")
                run("systemctl", "daemon-reload", timeout=35)
            raise
        print(seal(BUILD / "cadence-accounting-correction.json", {
            "release": result, "dropin": ref(dropin), "timer": timer,
            "qualification": proof, "publication_authorized": False,
        }), flush=True)


if __name__ == "__main__":
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    match sys.argv[1:]:
        case ["install", tree]:
            install(Path(tree))
        case ["run"]:
            release = checked_release()
            prior["active_sample"](ops, release)
            sys.argv[0] = previous["previous_binding"]["path"]
            runpy.run_path(sys.argv[0], run_name="__main__")
        case _:
            raise SystemExit("expected install or run")
