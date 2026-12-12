"""Check only the named, hash-bound E229 closed JSON documents and local sources."""
import json
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
code = runpy.run_path(str(HERE / "check_source.py"))
ROOT, sha, local = (code[k] for k in ("ROOT", "sha", "local"))
BEFORE = HERE.parent / "epoch229_99001853_retained_source"
SRC = "/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1"
OLD = "/var/lib/jetstreamer/horizon229-98994104-bank98989675"
W = OLD + "-worker-build-dec12-v1"
P = OLD + "-parent-build-dec12-v1"
ACCEPTANCE = "936781b402bd112ac50973ac429c38806f7874eaf592f7c702e0a56e01643f91"
PROPOSAL = "2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94"
PARENT = "a173a20b01efc85c61ea95850c21fdbd8fc782b8c521fd0c6190d8885a1ba79e"
WORKER = "a561e4262d5cc350255b4c9460ffda8901d535aacfdc5b6e32ee2556f757d626"
CLOSURE = "9678503af08820e08201078a9adde23642f1648de506ac94b54c773c72fd831d"
PROSPECT = "bc6ace5cfa572fce3dc380b34eda0140058a9f24a0b0fda915d0303f45e0251b"


def reference(path, digest):
    return {"path": path, "sha256": digest}


def read(r):
    p = Path(r["path"])
    assert __debug__ and p.is_absolute() and p.suffix == ".json"
    assert p.resolve(strict=True) == p and p.is_file() and p.stat().st_size < 4 << 20
    return code["pinned"](p, r["sha256"])


def closed():
    refs = {
        "qualified": reference(SRC + "/accepted-build.json", ACCEPTANCE),
        "proposal": reference(SRC + "/output/source-candidate.json", PROPOSAL),
        "worker": reference(W + "/worker-drain.json", WORKER),
        "parent": reference(P + "/verified-drain.json", PARENT),
    }
    data = {k: read(r) for k, r in refs.items()}
    for role, name, path in (
        ("qualified", "build", SRC + "/output/build.json"),
        ("qualified", "launch", SRC + "/launch.json"),
        ("qualified", "admission", SRC + "/admission.json"),
        ("worker", "receipt", W + "/handback/worker.json"),
        ("worker", "launch", W + "/launch.json"),
        ("parent", "build", P + "/output/build.json"),
        ("parent", "launch", P + "/launch.json"),
    ):
        r = data[role][name]
        assert r["path"] == path
        data[role + "_" + name] = read(r)
    closure = code["pinned"](BEFORE / "closure-binding.json", CLOSURE)
    assert len(closure["refs"]) == 16
    data["closure"] = closure
    data["docs"] = {k: read(v) for k, v in closure["refs"].items()}
    return data


def source_gate(d):
    a, s = d["qualified"], d["proposal"]
    build, launch, admission = (d["qualified_" + k] for k in ("build", "launch", "admission"))
    assert {k: v for k, v in a.items() if k not in ("build", "launch", "pid1_success", "cgroup_drained")} == build
    assert launch["owner"]["InvocationID"] == a["invocation_id"] == "f94763efda6347a396ad83a9afc4ad23"
    assert a["pid1_success"] and a["cgroup_drained"] is True and a["normal_test_count"] == 11
    assert a["tests_passed"] and a["actual_metadata_test_succeeded"] and a["actual_source_validation_succeeded"]
    assert not any(a[k] for k in ("archive_payload_scanned", "publication_authorized", "full_poh_repeated"))
    assert all(x["exit_code"] == 0 for x in a["command_results"])
    assert a["source_revision"] == "a47e632f807764f844114ec0240d262a8dfeba3d"
    assert a["build_checkout_revision"] == "aab4bc25fc7f754c16168bc69e7f18ed66a31428"
    source = "tools/horizon257-source-profile/src/bin/epoch229_99001853_retained_source.rs"
    assert a["source_hashes"] == {source: sha((ROOT / source).read_bytes())}
    assert a["proposal"] == reference(SRC + "/output/source-candidate.json", PROPOSAL)
    assert launch["admission"] == a["admission"]
    assert s["closure_binding"] == admission["closure_binding"] and s["closure_binding"]["sha256"] == CLOSURE
    assert s["source_inputs"]["sha256"] == sha((BEFORE / "source-prospect.json").read_bytes()) == PROSPECT
    assert s["schema"] == "foundation-229-99001853-retained-source-candidate-v1"
    assert s["prior_runtime_must_not_be_reused_unchanged"] is True
    for k in ("archive_payload_read", "snapshot_payload_read", "current_replay_verified",
              "new_runtime_qualified", "strict_overlap_verified", "publication_authorized", "replay_admitted"):
        assert s[k] is False, k
    assert s["new_snapshot_payload_bytes"] == 0
    assert (s["epoch"], s["bootstrap_slot"], s["first_slot"], s["recorded_first_slot"], s["last_slot"]) == (
        229, 98978468, 98978469, 98994105, 99001853)
    assert s["causal_repairs_preserved"] == code["ACTIVE"] and s["required_signed_repair_count"] == 21
    assert (s["positions"], s["blocks"], s["skips"]) == (23385, 21800, 1585)
    overlap = s["overlap"]
    assert (overlap["first"], overlap["last"], overlap["positions"], overlap["blocks"], overlap["skips"]) == (
        98978469, 98994104, 15636, 14500, 1136)
    assert (overlap["raw_write_start"], overlap["raw_write_end_exclusive"]) == (114826385320, 114874997569)
    assert overlap["strict_comparison_required"] is True and overlap["all_ten_checkpoint_fields_required"] is True
    assert overlap["history_exception_allowed"] is False
    assert s["new_segment"] == dict(first=98994105, last=99001853, positions=7749, blocks=7300, skips=449)
    for k in ("positions", "blocks", "skips"):
        assert s[k] == overlap[k] + s["new_segment"][k]


def compiler_gate(d):
    s, w, p = d["proposal"], d["worker"], d["parent"]
    wb, pb = d["worker_receipt"], d["parent_build"]
    wr, pr = map(code["donor"], ("worker", "parent"))
    assert p["source_revision"] == pb["source"] == wb["source"] == code["PRIOR"]
    assert d["worker_launch"]["owner"]["InvocationID"] == w["invocation_id"] == wb["invocation_id"]
    assert d["parent_launch"]["owner"]["InvocationID"] == p["invocation"] == pb["invocation_id"]
    assert w["invocation_id"] == "6ce94d94add24b8dbfb227f67b6d53bb" and p["invocation"] == "b658b0b49d884a6285baabaec5b52130"
    assert w["producer_cgroup_drained"] and w["compiler_private_work_tmpfs_drained"] and w["retained_output_tmpfs_drained"]
    assert w["final_stdio_fixture_checked_retained_executable"] is True and wb["retained_production_binary_unchanged"]
    assert p["mount_drained"] and p["cgroup_drained"] and p["pid1_success_cursor"] and w["pid1_success_cursor"]
    assert p["systemd"] == dict(ActiveState="inactive", ControlGroup="", Job="", MainPID="0", Result="success")
    assert s["prior_worker"] == w["worker"] == p["worker"] == pb["worker"] == d["docs"]["profile"]["worker"]
    assert wb["worker_sha256"] == w["worker"]["sha256"] == wb["candidate_build_sha256"] == pb["worker_pin_value"]
    assert p["parent"]["sha256"] == s["prior_parent"]["sha256"] and p["parent"] == pb["parent"]
    assert d["docs"]["profile"]["compiler_drain"] == reference(P + "/verified-drain.json", PARENT)
    assert pb["worker_drain"] == reference(W + "/worker-drain.json", WORKER)
    assert wb["native_test_selectors"] == wr["test_selectors"] and wb["native_tests_passed"] == 25
    assert [r["argv"] for r in wb["command_results"]] == wr["argv"]
    assert all(r["exit_code"] == 0 for r in wb["command_results"])
    assert [pb["cargo_argv"], *pb["test_argv"]] == pr["argv"]
    assert p["passed_native_tests"] == [r[-3] for r in pr["argv"][1:]]
    for name in p["passed_native_tests"]:
        assert f"test {name} ... ok" in pb["tests"][name]
    assert p["probe_exit_codes"] == {"correct-worker": 0, "foreign-epoch": 2, "wrong-worker": 2}
    assert p["capability"] == pb["capability"] and p["capability"]["terminal_slot"] == 98994104
    assert p["capability"]["worker_sha256"] == w["worker"]["sha256"]
    assert not any(r["publication_authorized"] for r in (w, wb, p, pb))


def check_checkpoint(profile, prefix, checkpoint):
    fields = {
        "CHECKPOINT": "slot", "BANK": "bank_hash", "ACCOUNTS": "accounts_hash",
        "POH": "last_blockhash", "CAPITALIZATION": "capitalization", "TRANSACTIONS": "transaction_count",
        "TICK_HEIGHT": "tick_height", "NEXT_WRITE_VERSION": "next_write_version", "WRITE_COUNT": "write_count",
    }
    assert set(checkpoint) == set(fields.values()) | {"slot_complete"}
    assert checkpoint["slot_complete"] is True
    for suffix, key in fields.items():
        literal, = re.findall(r"const " + prefix + suffix + r": [^=]+ = ([^;]+);", profile)
        value = json.loads(literal) if literal.startswith('"') else int(literal)
        assert checkpoint[key] == value, key


def evidence_gate(d):
    s, refs, docs = d["proposal"], d["closure"]["refs"], d["docs"]
    t, o, a = (docs[k] for k in ("terminal", "output", "accepted"))
    c, v, r = docs["completion"], docs["drain"], s["closed_predecessor"]
    for name, key in (("completion", "completion"), ("source", "source"), ("terminal", "terminal"),
                      ("drain", "drain"), ("strict_drain", "accepted"), ("strict_launch", "strict"),
                      ("strict_output", "output"), ("strict_plan", "plan")):
        assert r[name] == refs[key], name
    assert t["invocation_id"] == c["producer_invocation"] == d["closure"]["producer"]
    assert t["launch"] == refs["registration"] and c["terminal"] == refs["terminal"]
    assert t["producer"]["Result"] == "success" and t["producer_drained"] and t["guard_drained"]
    g = t["guard"]
    assert g == r["postexit_guard_failure"]
    assert g["InvocationID"] == d["closure"]["postexit_guard_failure"] == "81a804f0c5854ecbb4b735f7aaf5f8d0"
    assert g["ExecMainStatus"] == "1" and g["Result"] == "exit-code"
    assert int(g["ExecMainStartTimestampMonotonic"]) > int(t["producer"]["ExecMainExitTimestampMonotonic"])
    assert c["full_poh_verified"] and (c["positions"], c["blocks"], c["skipped_slots"]) == (15636, 14500, 1136)
    assert c["verifier_invocation"] == v["verifier_invocation"] == d["closure"]["verifier"]
    assert v["pid1_success_cursor"] and v["guarded_producer_closed"] and v["completion"] == refs["completion"]
    assert v["launch"] == refs["launch"] and a["launch"] == refs["strict"]
    assert a["output"] == refs["output"] and a["result"] == o and a["strict_overlap_verified"] and a["pid1_success_cursor"]
    assert o["strict_overlap_accepted"] and not o["normalized_history_accepted"]
    assert (o["positions"], o["blocks"], o["skips"]) == (7741, 7200, 541)
    assert o["successor_drain"] == refs["drain"] and o["successor_full_poh"] == refs["completion"]
    assert o["successor_invocation"] == t["invocation_id"]
    assert docs["strict"]["owner"]["InvocationID"] == d["closure"]["comparator"]
    out = t["private_output"]
    assert out["terminal_checkpoint"] == s["overlap"]["checkpoint"]
    assert all(r[k] == out[k] for k in ("archive", "manifest"))
    assert out["bootstrap_checkpoint"]["next_write_version"] == s["overlap"]["raw_write_start"]
    bridge = local("bridge.json")
    def source(name):
        row = bridge["paths"][name]
        b = (ROOT / row["published"]).read_bytes()
        assert sha(b) == row["compiled"]
        return b
    p = source(code["PROFILE"]).decode()
    check_checkpoint(p, "RETAINED_COLD_", o["checkpoint"])
    check_checkpoint(p, "SECOND_COLD_", s["overlap"]["checkpoint"])
    snapshots = s["snapshot_metadata"]
    names = (HERE / "epoch-hashes.txt").read_bytes()
    assert sha(names) == code["NAMES"]
    assert names.decode().splitlines() == [
        Path(snapshots["bootstrap"]["name"]).name,
        f"snapshot-98986209-{o['checkpoint']['accounts_hash']}.tar.zst",
        f"snapshot-98994104-{s['overlap']['checkpoint']['accounts_hash']}.tar.zst",
        Path(snapshots["terminal"]["name"]).name,
    ]
    assert snapshots["terminal"]["generation"] == "1633247237292305"
    assert snapshots["terminal"]["size"] == 10239022235
    assert 'const TERMINAL_ACCOUNTS: &str = "HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz";' in p
    assert 'const TERMINAL_POH: &str = "' + s["finalized_edges"]["last"]["blockhash"] + '";' in p
    fixtures = {r["file"]: (ROOT / r["file"]).read_bytes() for r in local("worker-sources.json")
                if r["file"].startswith("historical-runtime/fixtures/epoch229-") and r["file"].endswith(".bin")}
    registry = code["REGISTRY"]
    wires = code["signed_registry"]({registry: source(registry), **fixtures})
    e = out["causal_229_evidence"]
    prior = []
    for i, key in enumerate(("", "later", "third", "fourth", "fifth", "sixth")):
        x = e[key + "_causal_discriminator"] if key else e
        site = code["ACTIVE"][i]
        assert x["worker_pid"] == e["worker_pid"] and x["worker_sha256"] == s["prior_worker"]["sha256"]
        assert x["banks"][-1]["slot"] == site
        assert x["banks"][-1]["bank_hash"] != x["stock_after_one_leaf_reinsertion"]
        digest, sig, ordinal = wires[site]
        if not key:
            token, vote = x["archive_witnesses"]["transactions"]
            assert token == [site, ordinal, sig, 5000, True]
            vote_bytes = fixtures["historical-runtime/fixtures/epoch229-98979573-tx38.bin"]
            assert vote == [site + 1, 38, code["b58"](vote_bytes[1:65]), 5000, True]
        else:
            assert x["preserved_prior_causal_slots"] == prior
            witnesses = x["signed_archive_witnesses"]
            assert witnesses["archive_identity"] == out["archive"]["identity"]
            token, vote = witnesses["token"], witnesses["vote"]
            assert (token["wire_sha256"], token["signature"], token["block_transaction_index"]) == (digest, sig, ordinal)
            key_name = "second" if key == "later" else key
            assert digest == docs["profile"][key_name + "_causal_wire"]["sha256"]
            assert vote["wire_sha256"] == docs["profile"][key_name + "_causal_vote_wire"]["sha256"]
            assert vote["block_transaction_index"] == [38, 151, 1, 272, 342, 0][i]
            assert (token["slot"], vote["slot"]) == (site, site+1)
            assert token["status"] == vote["status"] == "success" and token["fee"] == vote["fee"] == 5000
        prior.extend(q["slot"] for q in x["banks"])


if __name__ == "__main__":
    assert __debug__
    d = closed()
    for check in (source_gate, compiler_gate, evidence_gate):
        check(d)
    print(json.dumps(dict(accepted=ACCEPTANCE, proposal=PROPOSAL, prior_parent=PARENT, prior_worker=WORKER,
                          signed_registry=code["SIGNATURES"], causal_discriminators=6, named_closed_json=27,
                          expected_strict_positions=15636, expected_full_positions=23385, payloads_opened=0)))
