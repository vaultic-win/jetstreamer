"""Reconstruct a fleet-only qualification from immutable compiler receipts.

This module performs no installation or live service queries. The root driver
performs the separate PID 1 and physical drain checks before accepting a build.
"""
from pathlib import Path
import re
import runpy

P = runpy.run_path(str(Path(__file__).with_name("compiler_plan.py")))
S, C, K, Q, pin, KIT, BASE, UNIT = (P[k] for k in ("S", "C", "K", "Q", "pin", "KIT", "BASE", "UNIT"))
exact = S["exact"]


def seal(row, sealed, read):
    """Check exact names, SHA-256 values, modes, origin and deployment tool."""
    assert sealed == dict(row, seal=exact(sealed["seal"], KIT / "deployment-seal-receipt.json"), sealed=True)
    plan = read(exact(row["plan"], BASE / "fleet/deployment-plan.json"))
    receipt = read(sealed["seal"])
    assert plan["destination"] == receipt["destination"] == row["kit"] == str(KIT)
    assert plan["schema"] == "jetstreamer-sealed-deployment-plan-v1"
    assert receipt["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
    assert receipt["plan_sha256"] == row["plan"]["sha256"] and receipt["sealer_sha256"] == S["SEALER"]
    assert all(receipt[k] is False for k in ("remote_mutations", "r2_mutations", "publication_authorized",
                                             "replay_launch_authorized"))
    deployed = {v["name"]: v for v in receipt["members"]}
    assert deployed.keys() == row["members"].keys() == P["FILES"] == {v["name"] for v in plan["members"]}
    assert len(plan["members"]) == len(receipt["members"]) == len(deployed) == 30
    for item in plan["members"]:
        name = item["name"]
        assert item == dict(name=name, source=str(BASE / "fleet" / name), sha256=row["members"][name], mode=0o444)
        assert deployed[name] == dict(item, mode="0444", bytes=deployed[name]["bytes"])
        assert type(deployed[name]["bytes"]) is int and deployed[name]["bytes"] > 0
    return {k: pin(KIT / k, v["sha256"]) for k, v in deployed.items()}


def results(text, good, ignored):
    """Bind executed and ignored names separately. Reject missing/duplicate lines."""
    lines = text.splitlines()
    assert "FAILED" not in text and "test result: FAILED" not in text
    header = f"running {good + ignored} test" + ("s" if good + ignored != 1 else "")
    assert [s for s in lines if s.startswith("running ")] == [header]
    prefix = f"test result: ok. {good} passed; 0 failed; {ignored} ignored; 0 measured; "
    tail, = (s for s in lines if s.startswith("test result:"))
    assert tail.startswith(prefix)
    rows = {}
    for line in lines:
        if line.startswith("test ") and line != tail:
            match = re.fullmatch(r"test ([\w:]+) \.\.\. (ok|ignored(?:, .+)?)", line)
            assert match and match[1] not in rows, line
            rows[match[1]] = "ok" if match[2] == "ok" else "ignored"
    assert len(rows) == good + ignored and sum(v == "ok" for v in rows.values()) == good
    return rows


def tests(donor, candidate):
    required = set(donor["additional_exact_tests"])
    assert len(required) == 84
    extra = {v["name"]: "ignored" if v["ignored"] else "ok" for v in P["EXTRA"]}
    assert len(extra) == 7 and set(extra).isdisjoint(required)
    assert sum(v == "ignored" for v in extra.values()) == 1
    assert extra[P["PREFIX"] + P["REAL"]] == "ignored"
    assert candidate["additional_exact_tests"].keys() == required | extra.keys()
    for name, output in candidate["additional_exact_tests"].items():
        S["passed"](output, name)
        assert results(output, 1, 0) == {name: "ok"}
    for key, expected in (("suite", (42, 52)), ("exact_test", (1, 0)), ("trace_exact_test", (1, 0))):
        assert results(donor[key], *expected) == results(candidate[key], *expected)
    key = "periodic296_status_tests"
    before = results(donor[key], 9, 1)
    assert before.keys().isdisjoint(extra)
    assert results(candidate[key], 15, 2) == dict(before, **extra)


def owner(launch, iid):
    m = launch["owner"]
    S["hex_id"](iid, 32)
    assert str(int(m["MainPID"])) == m["MainPID"] and int(m["MainPID"]) > 1
    assert m == dict(InvocationID=iid, MainPID=m["MainPID"], AllowedCPUs="0-3", MemoryMax=str(P["RAM"]),
                     MemorySwapMax="0", ControlGroup="/system.slice/" + UNIT)
    assert launch == dict(owner=m, admission=exact(launch["admission"], KIT / "admission.json"))


def admission(doc, row, members, read):
    assert doc["unit"] == row["unit"] == UNIT and doc["publication_authorized"] is False
    assert doc["actor"] == members["build.py"] and doc["source"] == members["sources.json"]
    assert doc["duration_seconds"] == P["DURATION"] == row["maximum_seconds"] == 240
    assert doc["private_tmpfs_bytes"] == 1 << 30 and doc["private_tmpfs_included_in_memory_max"] is True
    assert doc["deployment_plan"] == row["plan"]
    assert doc["roster_release"] == row["admission_release"] == C["RELEASE"]
    assert doc["fleet_acceptance"] == row["donor_acceptance"] == C["BUILDS"]["fleet"]
    fit = doc["fit"]
    assert fit["cpus"] == row["cpus"] == P["CPUS"] and fit["siblings"] == row["siblings"] == P["SIBLINGS"]
    assert fit["ram_bytes"] == row["memory_bytes"] == P["RAM"] and fit["persistent_bytes"] == row["evidence_bytes"] == P["DISK"]
    assert all(fit["margins"][k] >= 0 for k in ("disk", "hard_ram", "available_ram"))
    assert fit["registered_controller_227"] is None
    pair, refs = doc["control_pair"], doc["controls"]
    staged = refs["staged"]
    completion = staged.get("completion")
    binding = P["activation"](completion["sha256"] if completion else None)
    assert binding["claim"] is None and binding["prior"]["activation"] == refs
    assert pair["completion253"] == completion and pair["delivery256"] is None
    assert pair["source_tree"] == str(P["TREE"])
    assert fit["activation"] == dict(staged253=staged)
    assert pair["report"] == doc["completed_report"]
    assert C["archived"](pair, doc["completed_report"], binding, read) == binding
    return pair


def fields(row, body, members, read):
    previous = read(C["BUILDS"]["fleet"])
    native = read(C["BUILDS"]["native"])
    bindings = read(C["QUAL"])["scope_bindings"]
    assert set(body) == set(previous)
    assert body["source_revision"] == row["source_revision"] == P["PRIVATE"]
    assert row["worktree"] == str(P["TREE"]) and row["published_revision"] == P["RESTORED"]
    assert body["inputs"] == members["sources.json"]
    assert body["tests_passed"] is True and body["publication_authorized"] is False
    assert body["invocation_id"] != previous["invocation_id"]
    exact(body["artifact"], KIT / "output/jetstreamer-r2")
    assert body["artifact"]["sha256"] != previous["artifact"]["sha256"]
    registry = read(bindings["registry"])
    upgraded = P["rebind_registry"](registry, bindings, native)
    assert body["native_registry_test_prerequisite"] == members[P["REGISTRY"]]
    assert read(members[P["REGISTRY"]]) == upgraded
    assert body["per_depfile_source_hashes"] == row["compiled_depfiles"] == P["expected_deps"](previous, native)
    assert body["source_hashes"] == S["merge"](row["compiled_depfiles"])
    assert len(body["source_hashes"]) == 745
    spec = read(body["inputs"])
    assert spec["sources"].items() >= body["source_hashes"].items()
    assert spec == P["recipe"](read(previous["inputs"]), spec["sources"], read(C["POLICY"]), row["compiled_depfiles"])
    assert row["additional_tests"] == P["EXTRA"]
    tests(previous, body)


def receipt(ref, body, drain, row, members, read):
    exact(ref, KIT / "accepted-build.json")
    assert ref == pin(KIT / "accepted-build.json", S["digest"](body))
    release = read(exact(drain, KIT / "verified-drain.json"))
    launched = read(exact(body["launch"], KIT / "launch.json"))
    raw = read(exact(body["native_build"], KIT / "output/build.json"))
    iid = body["invocation_id"]
    owner(launched, iid)
    assert body["admission"] == raw["admission"] == launched["admission"]
    pair = admission(read(launched["admission"]), row, members, read)
    assert pair["activation"]["qualified"] == C["QUAL"]
    assert release == dict(unit=UNIT, invocation_id=iid, launch=body["launch"], build=body["native_build"],
                           pid1_success=body["pid1_success"], physically_drained=True, publication_authorized=False)
    assert body == S["accept"]("fleet", raw, members["sources.json"], body["launch"],
                               body["native_build"], body["pid1_success"])
    fields(row, body, members, read)
    return release
