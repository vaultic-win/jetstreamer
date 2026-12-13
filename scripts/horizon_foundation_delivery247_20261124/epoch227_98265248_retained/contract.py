"""E227 startup prerequisites and exact scope. Importing this module does not inspect live state."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import stat

HERE = Path(__file__).resolve().parent
BASE = Path("/var/lib/jetstreamer")
TOOLS = BASE / "horizon227-checkpoint-98265248-retained-fixture-tools-v1"
SOURCE = Path("scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_retained")
GUARD_FILES = {
    "capacity.py": "8afd4d87b1fadcf4dc6600e9c0221cab505286f19ed38496e20f55875e911fcc",
    "common.py": "3390af817cea9f9ea8664b2f5f31ca4858c3781e671ab3139e7f0269e3a19f28",
    "enroll.py": "2a093c7a98d8aa8742bb26aa7d0a88ceae6b0032fcbe40b181defd81e8c3d9fc",
    "candidate-envelope.json": "a69fd393f98a4fd52e3453225a6803dc38107bd5bede8ff9d62c10132d5d0507",
    "method-donor.json": "b788d72b03059e01d5b8c661a4371462186c09f715c5870437c77e8414392d73",
}
SRC = HERE if HERE == TOOLS else HERE.parent / "epoch227_98265248_guard"
for name, digest in GUARD_FILES.items():
    assert hashlib.sha256((SRC/name).read_bytes()).hexdigest() == digest
C = runpy.run_path(str(SRC / "common.py"))
M = runpy.run_path(str(SRC / "capacity.py"))
E = C["E"]
for key in ("pin","ref","sha","bound","PREREQS","BUDGET","SEALER","SEALER_SHA","encode","save","git"):
    globals()[key] = C[key]
KIT = C["KIT"]
ROOT, UNIT, FIXTURE, STATE = (E[k] for k in ("ROOT","PRODUCER","FIXTURE","RUNTIME"))
NAMESPACE = pin(BASE/"horizon227-98265248-retained-workerless-dec13-v1/verified-drain.json",
                "e338bd3cd393551710e458820844d57658ec3ea40c2aa2e846b6e7e6a1d0cc6a")
EOF = pin(BASE/"horizon227-98265248-retained-worker-eof-dec13-v1/verified-drain.json",
          "e12b19e0e744a9f65b117297723a6ad0ce1d139801318e6fb46931fc8f195208")
OLD = BASE/"horizon227-checkpoint-98257605-retained-fixture-tools-v1"
INERT = pin(OLD/"inert","f19e100f406dfa3a0b03bb0c0b8b01c46ba9a71fc94c552818e0fb8305b24df9")
SOURCE_SHA = "8ba42d6cf5c9ab78ba0bfd15e91f9e85c60aca95ef1e8166fdfa0283664f308e"
CHECKPOINTS = [98217355,98225281,98233224,98241655,98249569,98257605]
FIELDS = set("slot bank_hash accounts_hash last_blockhash capitalization transaction_count tick_height slot_complete write_count next_write_version".split())
IMMUTABLE = ("contract.py","startup-controller.py","fixture_support.py","epoch227_checkpoint_startup.py",
             "epoch227_split_startup.py","source-preparation.json","prepare_startup.py")
INITIAL = ["scratch","output","ledger/compact-indexes/226","ledger/compact-indexes/227"]


def stamp(path):
    p = Path(path)
    s = p.lstat()
    assert p.resolve() == p and stat.S_ISREG(s.st_mode)
    return [s.st_dev, s.st_ino, s.st_size, s.st_ctime_ns, s.st_mtime_ns]


def namespace_fields(p, d, s, eof, source):
    assert p["schema"] == "foundation-epoch227-98265248-guarded-startup-inputs-v1"
    assert p["unit"] == UNIT and p["run_root"] == str(ROOT)
    assert p["namespace_preflight"] == NAMESPACE and p["copied_worker_eof_drain"] == EOF
    assert p["copied_worker_eof_qualified"] is p["namespace_qualified"] is True
    assert p["guard_qualification_pending"] is p["guarded_startup_pending"] is p["control_enrollment_pending"] is True
    for name in ("launch_admitted","replay_admitted","production_authorized","publication_authorized",
                 "translation_authorized","strict_overlap_verified","bank_witness"):
        assert p[name] is False
    assert d["schema"] == "foundation-227-98265248-retained-namespace-drain-v1"
    assert s["schema"] == "foundation-227-98265248-retained-workerless-scope-v1"
    assert p["namespace_scope"] == d["scope"] == eof["evidence"]["denial_scope"]
    assert d["scope"]["sha256"] == "22631292f2fc36f9726956fd381541fda741bd55e3c01d2f8dca84574c1fe58d"
    assert d["invocation"] == "d68fc309f01e48b195f2e0f6d6d75307"
    assert d["bootstrap_copy_completed_before_denial"] is d["compiled_root_absent"] is True
    assert d["kernel_worker_execve_errno"] == "EACCES" and d["worker_started"] is False
    assert s["worker_started"] is s["production_admitted"] is s["publication_authorized"] is False
    assert eof["schema"] == "foundation-227-98265248-eof-namespace-drain-v1"
    assert eof["producer"]["InvocationID"] == "ee1064221f7641c8b2510e46ad250fb3"
    assert eof["worker_started"] is eof["copied_worker_eof_qualified"] is eof["fixture_drained"] is True
    assert eof["privileges_dropped"] is eof["namespace_preflight_passed"] is True
    assert eof["replay_requested"] is eof["initialize_request_sent"] is False
    assert type(eof["stdin_bytes_sent"]) is int and eof["stdin_bytes_sent"] == 0
    assert eof["negative_fixture"] == eof["evidence"]["denial"] == NAMESPACE
    assert eof["stdout"] == p["worker_copy_proof"] and eof["source_candidate"] == p["source"]
    assert eof["parent_drain"] == d["parent_verified_drain"] == p["parent_drain"]
    for record in (d,eof):
        assert record["pid1_success_cursor"] and record["guard_pid1_success_cursor"]
        assert record["guard_drained"] is record["producer_drained"] is True
        assert record["bank_witness"] is record["production_admitted"] is record["publication_authorized"] is False
        assert record["worker_acceptance"] == p["worker_acceptance"]
        assert record["worker"] == p["worker"]
    assert d["node"] == p["node"] and eof["parent"]["sha256"] == d["node"]["sha256"]
    assert p["node"]["sha256"] == "415e84de407be58b27a7466937d025ab2169e17ad77f8b376e4e659393601fbe"
    assert p["worker"]["sha256"] == "4c58f250520a3da3b206cf0d08106a9fb0d0d7e0adc4a8dc22133d9e6b702c12"
    for k in ("argv","bindings","semantic_contract","checkpoint_names","environment","worker",
              "node","execution_source_hashes","expected_capability"):
        assert s[k] == p[k]
    assert [r["kind"] for r in s["bindings"]] == ["genesis","bootstrap","checkpoint_names","index","index","index","predecessor_manifest"]
    assert p["inputs"] == [dict(source=r["path"],target=r["destination"],
        stamp=[r[n] for n in ("device","inode","size","ctime_ns","mtime_ns")]) for r in s["bindings"]]
    assert p["bootstrap"] == s["bindings"][1] and s["predecessor_segment"] == p["predecessor_manifest"]
    assert s["checkpoint_names"] == pin(s["bindings"][2]["path"],s["bindings"][2]["sha256"])
    assert s["predecessor_segment"] == pin(s["bindings"][6]["path"],s["bindings"][6]["sha256"])
    cap = s["expected_capability"]
    assert cap["worker_path"] == p["worker"]["path"] and cap["worker_sha256"] == p["worker"]["sha256"]
    assert cap["publication_authorized"] is cap["worker_started"] is False
    assert s["argv"] == [p["node"]["path"],*cap["argv"]]
    assert p["bootstrap_slot"] == cap["bootstrap_slot"] == 98217355
    assert p["first_replay_slot"] == p["first_archive_slot"] == cap["first_archive_slot"] == 98217356
    assert p["terminal_slot"] == cap["terminal_slot"] == 98265248
    data = s["semantic_contract"]
    observed = p["observed_checkpoints"]
    assert sorted(map(int, observed)) == CHECKPOINTS
    assert all(set(v)==FIELDS and v["slot"]==int(k) and v["slot_complete"] is True for k,v in observed.items())
    assert source["observed_checkpoints"] == observed == data["observed_retained_checkpoints"]
    assert cap["overlap_checkpoint"] == observed["98257605"]
    for name in ("terminal_accounts_hash","terminal_blockhash"):
        assert cap[name] == source["new_segment"][name]
    assert source["full"] == dict(blocks=44900,positions=47893,skips=2993)
    assert source["strict"] == dict(blocks=37800,positions=40250,skips=2450)
    assert data["range"] == dict(source["full"],bootstrap_slot=98217355,first_slot=98217356,last_slot=98265248,end_exclusive=98265249)
    assert (p["output_positions"],p["finalized_blocks"],p["skips"]) == (47893,44900,2993)
    overlap = data["required_strict_overlap"]
    assert overlap == p["required_strict_overlap"] == dict(source["strict"],first_slot=98217356,last_slot=98257605,
        predecessor_manifest=p["predecessor_manifest"],normalization_authorized=False,verified=False,
        raw_write_versions=dict(start=112109474228,end=112232703399))
    assert source["previous_raw_start"] == observed["98217355"]["next_write_version"] == 112109474228
    assert source["previous_raw_end"] == observed["98257605"]["next_write_version"] == 112232703399
    cursor = data["cursor_lineage"]
    assert cursor["retained_cold"] == 112109474228 and cursor["next_extension_starts_at_raw_cursor"] == 112232703399
    assert cursor["future_terminal_cursor"] is None and cursor["difference_is_normalization_authority"] is False
    assert source["publication_authorized"] is source["replay_admitted"] is source["translation_authorized"] is False
    assert source["original_strict_unit_succeeded"] is False
    assert p["previous_recovery"] == {k:source[k] for k in ("predecessor","full_drain","strict_recovery_drain","original_strict_unit_succeeded")}


def predecessor(p, prior, old, full, full_drain, strict, strict_drain, result, close):
    previous = p["previous_recovery"]
    assert prior["full_drain"]["sha256"] == previous["full_drain"]
    assert prior["strict_drain"]["sha256"] == previous["strict_recovery_drain"]
    assert prior["manifest"]["sha256"] == p["predecessor_manifest"]["sha256"]
    assert prior["terminal_raw_next_write_version"] == 112232703399
    assert prior["original_unit_succeeded"] is strict["original_unit_succeeded"] is strict_drain["original_unit_succeeded"] is False
    assert strict_drain["failure"] == strict["failure"] == prior["original_failure"]
    assert full["producer_invocation"] == strict["producer_invocation"] == prior["producer_invocation"]
    assert full["verified"] is full["full_poh_verified"] is strict["verified"] is strict["strict_overlap_verified"] is True
    assert (full["positions"],full["blocks"],full["skipped_slots"]) == (40250,37800,2450)
    for doc,drain,kind in [(full,full_drain,"full"), (strict,strict_drain,"strict")]:
        assert drain["guarded_producer_closed"] is drain["verifier_drained"] is True
        assert doc["verifier_invocation"] == drain["verifier_invocation"] and re.fullmatch("[0-9a-f]{32}",doc["verifier_invocation"])
        assert doc["publication_authorized"] is drain["publication_authorized"] is False
        assert doc["terminal"] == prior["terminal"] and drain["completion"] == prior[kind] and drain["pid1_success_cursor"]
    assert strict["verifier_invocation"] == close["worker_invocation"] != strict["failed_invocation"]
    assert result["strict_overlap_accepted"] is True and result["normalization_authorized"] is strict["normalization_authorized"] is False
    assert (result["positions"],result["blocks"],result["skips"]) == (32214,30300,1914)
    assert result["successor_drain"] == prior["full_drain"] and result["successor_verification"] == prior["full"]
    assert result["successor_terminal"] == prior["terminal"] and result["successor_archive"] == prior["archive"]
    assert result["successor_invocation"] == prior["producer_invocation"]
    assert result["plan"] == prior["comparison_plan"] == strict["comparison_plan"]
    assert strict["strict_overlap"] == strict_drain["strict_overlap"] == close["strict"] == prior["strict_result"]
    assert close["verification"] == prior["strict_drain"] and close["terminal"] == prior["terminal"]
    boot = old["bootstrap"]
    assert all(boot[k]==p["bootstrap"][k] for k in ("path","sha256","device","inode","mtime_ns","ctime_ns"))
    assert boot["bytes"] == p["bootstrap"]["size"] and old["bootstrap_stamp"] == p["inputs"][1]["stamp"]
    assert old["genesis"] == pin(p["bindings"][0]["path"],p["bindings"][0]["sha256"])


def metadata():
    p = bound(PREREQS)
    C["envelope"](BUDGET,p)
    d, s, eof = bound(NAMESPACE), bound(p["namespace_scope"]), bound(EOF)
    source = bound(p["source"])
    assert p["source"]["sha256"] == SOURCE_SHA == sha((HERE/"source-preparation.json").read_bytes())
    assert s["source"] == bound(p["source_controls"])
    namespace_fields(p,d,s,eof,source)
    prior = bound(source["predecessor"])
    old = bound(BUDGET["basis_evidence"]["previous_profile"])
    assert bound(prior["launch"])["profile"] == BUDGET["basis_evidence"]["previous_profile"]
    predecessor(p,prior,old,*(bound(prior[k]) for k in ("full","full_drain","strict","strict_drain","strict_result","collector_closure")))
    fixture = bound(old["startup_fixture"])
    assert old["startup_fixture"]["sha256"] == "8f7955ef12d50bc0fd0e70221c76f2ac6f59bc238dfd594a5cabddefcdccec55"
    assert fixture["fixture_drained"] is True and fixture["actual_historical_worker_started"] is False
    adoption = bound(fixture["postexit_guard_adoption"])
    assert adoption["producer_iid"] == fixture["invocation"] and adoption["producer_restarted"] is False
    assert adoption["producer_pid1_success_cursor"] == fixture["producer_pid1_success_cursor"]
    members = bound(bound(fixture["fixture_fit"])["fixture_assets"])
    assert members["inert"] == INERT["sha256"]
    return p, prior, old


def guard_fields(a, b, recipe, launch, drain, admission):
    iid = a["invocation_id"]
    assert re.fullmatch("[0-9a-f]{32}",iid) and int(iid,16)
    assert a["schema"] == "foundation-227-98265248-guard-build-accepted-v1"
    assert b["schema"] == "foundation-227-98265248-guard-compiler-result-v1"
    assert all(a[k]==v for k,v in b.items() if k!="schema")
    assert a["inv"] == b["invocation_id"] == launch["owner"]["InvocationID"] == drain["invocation_id"] == iid
    assert a["tests_passed"] is a["cgroup_drained"] is drain["cgroup_gone"] is True
    assert a["production_admitted"] is a["publication_authorized"] is False
    assert a["prerequisites"] == PREREQS and a["source_hashes"] == C["METHOD"]["rendered_sha256"]
    assert a["source_inputs"] == C["METHOD"]["source_hashes"]
    assert a["guard"] == pin(KIT/"output/guard",a["guard"]["sha256"])
    assert a["commands"] == recipe["commands"] == C["commands"]()
    assert a["compiler"] == C["METHOD"]["compiler"] and a["dependencies"] == C["METHOD"]["dependencies"]
    assert recipe == C["recipe"](Path(recipe["checkout"]),a["source_revision"],a["source_publication"])
    assert admission["source_publication"] == a["source_publication"] and admission["recipe"] == a["recipe"]
    assert admission["roster_release"] == M["NATIVE"] and admission["unit"] == C["UNIT"]
    assert launch["admission"] == a["admission"] and drain["launch"] == a["launch"]
    assert drain["manager"] == dict(ActiveState="inactive",MainPID="0",ControlPID="0",ControlGroup="",Job="")
    assert drain["pid1_success"] == a["pid1_success_cursor"] and drain["pid1_success"]
    assert any(row.get("__CURSOR")==drain["pid1_success"] and row.get("MESSAGE_ID")=="7ad2d189f7e94e70a38c781354912448"
               and row.get("INVOCATION_ID")==iid and row.get("UNIT")==C["UNIT"] and row.get("_BOOT_ID")==launch["boot_id"]
               for row in drain["pid1_events"])
    assert [item["argv"] for item in a["selected_tests"]] == recipe["selected_test_commands"]
    for item, name in zip(a["selected_tests"],C["TESTS"],strict=True):
        assert "test "+name+" ... ok" in item["output"].splitlines()
        assert "1 passed; 0 failed; 0 ignored" in item["output"]
    C["suite"](a["full_test_output"],True)


def guard_accepted(digest):
    ref_a = pin(KIT/"accepted-build.json",digest)
    a = bound(ref_a)
    required = {"build":"output/build.json","recipe":"compiler-recipe.json","launch":"launch.json",
                "verified_drain":"verified-drain.json","admission":"admission.json","source_publication":"source-publication.json"}
    for key, name in required.items():
        assert a[key] == pin(KIT/name,a[key]["sha256"])
    guard_fields(a,*(bound(a[k]) for k in tuple(required)[:-1]))
    published = bound(a["source_publication"])
    assert published["source_revision"] == a["source_revision"] and published["remote_contained"] is True
    assert all(published["operator_inputs"][k] == v for k,v in GUARD_FILES.items())
    return ref_a,a["guard"]


def accepted_inputs(digest):
    p, prior, old = metadata()
    ref_a, guard = guard_accepted(digest)
    for r in (p["node"],p["worker"],guard,INERT,p["checkpoint_names"],p["predecessor_manifest"],old["genesis"]):
        assert ref(r["path"]) == r
    for row in p["inputs"]:
        assert stamp(row["source"]) == row["stamp"]
    return p,prior,old,ref_a,guard


def profile_draft(p,prior,old,ref_a,guard):
    base = {k:p[k] for k in ("unit","run_root","epoch","node","worker","argv","environment","namespace_preflight",
        "namespace_scope","copied_worker_eof_drain","worker_copy_proof","worker_acceptance","parent_drain",
        "bootstrap_slot","first_replay_slot","first_archive_slot","terminal_slot","output_positions",
        "finalized_blocks","skips","checkpoint_names","predecessor_manifest","producer_cpus","guard_cpus",
        "controller_cpus","inputs","semantic_contract","required_strict_overlap","previous_recovery")}
    return dict(base,schema="foundation-epoch227-checkpoint-98265248-prepared-profile-v1",prerequisites=PREREQS,
        source=pin(TOOLS/"source-preparation.json",SOURCE_SHA),guard_acceptance=ref_a,guard=guard,
        bootstrap=old["bootstrap"],bootstrap_stamp=p["inputs"][1]["stamp"],genesis=old["genesis"],
        bootstrap_footprint=old["bootstrap_footprint"],predecessor_profile=BUDGET["basis_evidence"]["previous_profile"],
        predecessor_launch=prior["launch"],predecessor_terminal=prior["terminal"],predecessor_verification=prior["full"],
        predecessor_poh_drain=prior["full_drain"],predecessor_strict_overlap=prior["strict_result"],
        predecessor_strict_recovery=prior["strict"],predecessor_strict_drain=prior["strict_drain"],
        predecessor_strict_original_failure=prior["original_failure"],predecessor_strict_collector=prior["collector_closure"],
        tmpfs_bytes=BUDGET["scratch_bytes"],archive_output_cap_bytes=BUDGET["archive_cap_bytes"],
        maximum_root_physical_bytes=BUDGET["home_cap_bytes"],producer_memory_bytes=BUDGET["producer_memory_bytes"],
        guard_memory_bytes=BUDGET["guard_memory_bytes"],controller_memory_bytes=BUDGET["controller_memory_bytes"],
        excluded_siblings=BUDGET["excluded_siblings"],producer_uid_capability_verified=True,
        copied_worker_eof_qualified=True,strict_overlap_verified=False,translation_authorized=False,bank_witness=False,
        production_authorized=False,publication_authorized=False,launch_admitted=False)
