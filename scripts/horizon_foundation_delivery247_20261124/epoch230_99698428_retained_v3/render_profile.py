"""Bind two real, drained namespace proofs to E230 production metadata."""
import argparse
import copy
import hashlib
import json
import os
import re
import runpy
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
A = SimpleNamespace(**runpy.run_path(str(HERE/"resources.py")))
P, F = A.P, SimpleNamespace(**runpy.run_path(str(A.NS/"fixture.py")))
V, KIT, STATE, ROOT = P.V, P.kit(P.NEG), P.V/"horizon230-99698428-retained-disk-dec12-v2", P.PRODUCTION
FIRST, END, FIXTURE = 99665645, 99698428, P.root(P.NEG)
read = P.D.bound
REFRESH = P.pin(P.HOME/"queue-audit-20261210.vrXfEf6g/epoch230-checkpoint-metadata-refresh-dec12-v1.json",
    "b726a0c188f1385e046b4f77e901c7d372ee1b0c704520e1b099552ec09ec5cd")


def refresh(c,doc):
    target=c["target_metadata"]
    m=target["metadata"]
    assert doc["schema"]=="foundation-current-checkpoint-metadata-match-v1"
    assert doc["epoch"]==230 and doc["target_slot"]==END and doc["candidate"]==P.CANDIDATE
    assert doc["credential_changes"] is doc["publication_authorized"] is False
    assert doc["authenticated_match"] is True and doc["payload_bytes_read"]==0
    assert doc["argv"][4]==target["url"] and c["fresh_gcs_metadata"] is False
    assert P.equal(doc["object_identity"],dict(bucket=m["bucket"],name=m["name"],generation=m["generation"],
        size=int(m["size"]),md5_hash=m["md5Hash"],crc32c_hash=m["crc32c"],etag=m["etag"],
        metageneration=int(m["metageneration"])))
    return REFRESH


def matched(fit,current):
    claimed=fit["matched_controls"]
    prior=claimed["checked_source"]
    assert re.fullmatch("[a-f0-9]{40}",prior)
    P.D.git("merge-base","--is-ancestor",prior,current["checked_source"])
    historical=P.controls(prior)
    assert P.equal(claimed,historical)
    assert P.equal(historical | {"checked_source": current["checked_source"]},current)
    return historical


def validate_mounts(data,ready,scope):
    if data["phase"]==P.EOF:
        assert data["failed_eof"]==scope["failed_eof"]==P.FAILED_EOF
        assert scope["failed_eof_scope"]==P.V3_EOF_SCOPE and scope["failed_eof_invocation"]==P.V3_IID
        assert data["negative_drain"]==scope["required_denial"]==scope["negative_drain"]==P.DENIAL
        assert scope["required_denial_scope"]==P.DENIAL_SCOPE
    assert data["failed_namespace"]==scope["failed_namespace"]==P.FAILED
    assert data["failed_parent"]==scope["failed_parent"]==P.FAILED_PARENT
    assert P.equal(data["private_directories"],ready["private_directories"])
    F.owner_policy(scope,P.root(data["phase"]),ready["private_directories"])
    rows=data["directory_mounts"]
    assert P.equal(rows,ready["directory_mounts"])
    views={}
    for row in rows.values():
        assert type(row["mount_id"]) is int and row["mount_id"]>0
        assert P.equal(views.setdefault(row["mount_id"],row),row)
    phase=data["phase"]
    assert P.equal(F.writable_mounts(list(views.values()),P.root(phase),phase),rows)



def pin(phase, digest):
    assert re.fullmatch("[a-f0-9]{64}",digest) and int(digest,16)
    key=P.pin(P.kit(phase)/"verified-drain.json",digest)
    if phase==P.NEG:
        assert key==P.DENIAL
    else:
        assert phase==P.EOF and digest not in (P.DENIAL["sha256"],P.FAILED_EOF["sha256"])
    return key


def identity(record, phase, negative, c):
    assert record["phase"]==phase and record["unit"]==P.unit(phase)
    assert record["schema"]==f"foundation-230-99698428-retained-{phase}-drain-v1"
    assert record["guard_unit"] == record["unit"].removesuffix(".service")+"-guard.service"
    assert record["producer_drained"] is record["guard_drained"] is True
    for key in ("production_admitted","publication_authorized","successor_full_poh_verified","successor_strict_overlap_verified"):
        assert record[key] is False
    assert record["worker_started"] is (phase==P.EOF)
    assert type(record["protocol_frames"]) is int and record["protocol_frames"]==0
    assert record["negative_drain"]==negative
    if phase==P.NEG:
        assert negative is None and record["scope"]==P.DENIAL_SCOPE and record==read(P.DENIAL)
    else:
        assert negative==P.DENIAL and record["failed_eof"]==P.FAILED_EOF
    assert record["source_candidate"]==P.CANDIDATE and record["source_compiler_acceptance"]==P.ACCEPTED
    assert record["controls"]==P.REFS and record["custody_before"]==record["custody_after"]
    for key in ("node","worker","required_checkpoint_chain","required_strict_scope"):
        assert P.equal(record[key],c[key])
    for prefix in ("","guard_"):
        value = record[prefix+"invocation"]
        assert re.fullmatch("[a-f0-9]{32}",value) and int(value,16)
        assert record[prefix+"pid1_success_cursor"].startswith("s=")
    assert record["invocation"]!=record["guard_invocation"]
    for key,name in dict(scope="scope.json",fit="fit.json",guard_release="release.json",
                         namespace_plan="namespace-plan.json",stdout="stdout",stderr="stderr").items():
        assert record[key]["path"]==str(P.kit(phase)/name)


def stage(phase, key, negative, records, controls):
    kit = P.kit(phase)
    data = read(key)
    identity(data,phase,negative,records[1])
    scope, plan, stdout, release = (read(data[k]) for k in ("scope","namespace_plan","stdout","guard_release"))
    fit = P.diagnostic(data["fit"])
    assert key==pin(phase,key["sha256"])
    if phase==P.EOF:
        P.v3_sources(plan["source_revision"])
        P.v3_sources(controls["checked_source"])
        P.D.blobs(controls["checked_source"],plan["source_files"] | P.SOURCE_RUST)
    assert fit["negative_drain"]==negative and fit["release"]==P.REFS["release"]
    assert fit["fleet_acceptance"]==P.REFS["fleet"]
    historical=matched(fit,controls)
    P.D.git("merge-base","--is-ancestor",plan["source_revision"],historical["checked_source"])
    assert fit["memory"]==P.RAM and fit["disk"]==P.DISK and fit["maximum_seconds"]==P.MAXIMUM
    assert fit["publication_authorized"] is fit["production_admitted"] is False
    assert P.equal(plan,P.render(phase,records,historical,plan["source_revision"],plan["source_files"]))
    P.D.blobs(plan["source_revision"],plan["source_files"] | P.SOURCE_RUST)
    assert all(P.equal(scope[k],v) for k,v in plan.items())
    assert scope["negative_drain"]==negative and scope["custody_before"]==data["custody_before"]
    assert scope["cold_bank"]==data["cold_bank"]==records[3]["bank"]
    assert scope["worker_binding"]==scope["custody_before"]["worker"]
    assert read(plan["source_prospect"])==records[1]
    assert P.D.file(plan["checkpoint_names"]).read_bytes()==(HERE/"epoch-hashes.txt").read_bytes()
    seal = json.loads((kit/"deployment-seal-receipt.json").read_bytes())
    [member] = [r for r in seal["members"] if r["name"]=="namespace-plan.json"]
    assert member["sha256"]==data["namespace_plan"]["sha256"]
    ready = release["ready"]
    validate_mounts(data,ready,scope)
    assert stdout["invocation"]==ready["invocation"]==data["invocation"]
    assert stdout["worker_started"] is data["worker_started"] and stdout["readonly_inputs"]==4
    assert stdout["uid1000_input_opens"] is stdout["metadata_readonly_noexec"] is True
    assert read(release["guard_plan"])["invocation_id"]==ready["invocation"]
    assert release["guard_sample"]==release["guard_copy"]["original"]==data["guard"]
    assert read(data["guard"])["guard_invocation_id"]==data["guard_invocation"]
    assert F.G.recheck(release["guard_copy"],kit,ready,data["scope"]["sha256"],data["unit"],release["guard_plan"],plan["guard"])
    return data,scope,stdout,release


def render(negative_sha, eof_sha):
    negative, eof = pin(P.NEG,negative_sha), pin(P.EOF,eof_sha)
    assert negative_sha!=eof_sha
    records = P.history()
    controls = P.controls(P.D.git("rev-parse","origin/account-updates").decode().strip())
    drain,scope,observed,_ = stage(P.NEG,negative,None,records,controls)
    second,pos,output,release = stage(P.EOF,eof,negative,records,controls)
    assert len({s[k] for s in (drain,second) for k in ("invocation","guard_invocation")})==4
    trace = P.kit(P.NEG)/"consumed-fixture-root/receipts/exec.trace"
    assert trace.resolve(strict=True)==trace and trace.stat().st_size<=F.LIMIT
    F.validated_denial(drain,pos,observed,trace.read_text(),scope)
    assert second["worker_exec_proof"]==output["worker_exec_proof"] and output["copied_worker_eof_qualified"] is True
    F.W.validate(output["worker_exec_proof"],pos,second["scope"]["sha256"],release["ready"],second["guard_release"])
    moved=P.kit(P.EOF)/"consumed-fixture-root"/F.W.COPY.relative_to(P.root(P.EOF))
    assert second["retained_copy"]==P.pin(moved,F.W.WORKER_SHA)
    assert read(negative)==drain and read(eof)==second
    return assemble(records,scope,drain,negative,second,eof)


def assemble(records,plan,drain,drain_ref,second,eof):
    _,prospect,_,packet,_,bank,_,_=records
    old = read(packet["profile"])
    closure = prospect["closed_predecessor"]
    assert prospect["cold"]==bank["result"]["checkpoint"] and prospect["intermediate"]==old["required_warm_seam"]
    assert all(old[k]==plan[k] for k in ("node","worker","guard"))
    assert prospect["required_checkpoint_chain"]==json.loads((HERE/"checkpoint-chain.json").read_bytes())
    def relocated(s):
        return s.replace(str(FIXTURE),str(ROOT))
    extent = dict(schema="foundation-epoch230-99698428-retained-recorded-extent-v1", source=plan["source_prospect"],
        recorded_start_slot=FIRST,recorded_end_slot=END,recorded_positions=32784,recorded_poh_blocks=31100,
        recorded_skips=1684,indexed_bytes=26682150578,warmup_positions=0,warmup_blocks=0,
        overlap_positions=23727,new_positions=9057,publication_authorized=False)
    prof = copy.deepcopy(old)
    bindings=[dict(r,destination=relocated(r["destination"])) for r in plan["readonly_bindings"]]
    aliases=[dict(r,destination=relocated(r["destination"])) for r in plan["metadata_aliases"]]
    prof.update(schema="foundation-epoch230-99698428-retained-disk-runtime-profile-v1",
        unit="horizon-qualify-230-99698428-retained-disk-v2.service",guard_unit="horizon-230-99698428-retained-disk-protective-v2",
        terminal_unit="epoch230-99698428-retained-disk-terminal-v2.service",state=str(STATE),run_root=str(ROOT),slots=[FIRST, END],
        last_slot=END,expected_positions=32784,expected_recorded_positions=32784,expected_poh_blocks=31100,expected_recorded_poh_blocks=31100,
        expected_terminal_blockhash=prospect["target_blockhash"],expected_terminal_accounts_hash="DCqUXsRBPb7XEmsXFNkCu737g1cbgKD5aN36rWvtQWiJ",
        recorded_first_slot=FIRST,archive=str(ROOT/f"output/epoch-230-slots-{FIRST}-{END}.jet"),argv=list(map(relocated,plan["argv"])),
        environment={k:relocated(v) for k,v in plan["environment"].items()},source=plan["source_prospect"],prepared_source=plan["source_prospect"],
        extent=ref("recorded-extent.json",extent),fixture_pid1_drain=drain_ref,exact_disk_namespace_fixture=drain_ref,
        predecessor_terminal=closure["terminal"],predecessor_poh_drain=closure["drain"],
        checkpoint_names=plan["checkpoint_names"],readonly_bindings=bindings,metadata_aliases=aliases,
        strict_overlap_required={**prospect["overlap"], "first": FIRST, "last": 99689371,"raw_write_start":117325814527,"raw_write_end_exclusive":prospect["seam"]["next_write_version"]},
        required_warm_seam=prospect["seam"],expected_cold_bootstrap=prospect["cold"],
        intermediate_checkpoint=prospect["intermediate"], predecessor_full_poh=closure["full_poh"], predecessor_strict_overlap=closure["strict_overlap"],
        predecessor_completion=closure["completion"], source_compiler_acceptance=plan["source_compiler_acceptance"],
        normalized_history_accepted=False,new_positions=9057,new_blocks=8600,new_skips=457,cpu_selection=A.PLACEMENT,
        guard_cpu=44,terminal_cpu=45,exclusive_cpus=A.CPUS + A.SIBLINGS,
        positive_worker_eof=eof,required_checkpoint_chain=prospect["required_checkpoint_chain"],
        required_strict_scope=prospect["required_strict_scope"],preceding_warm_write_cursor=117404387187,
        checkpoint_metadata_refresh=refresh(prospect,read(REFRESH)),failed_namespace=P.FAILED,failed_parent=P.FAILED_PARENT,failed_eof=P.FAILED_EOF,
        runtime_maximum_seconds=A.MAX_SECONDS,producer_ram_bytes=A.RAM,
        disk_bytes_whole_tree=A.TREE,placement_home_bytes=A.TOTAL_DISK)
    assert prof["retained_predecessor_write_cursor"]==bank["result"]["reference"]["next_write_version"]==117322435036
    del prof["retry_after"]
    prof["properties"].update(AllowedCPUs="38-43",CPUAffinity="38-43",MemoryMax=str(A.RAM),RuntimeMaxSec=str(A.MAX_SECONDS))
    assert prof["placement_home_bytes"] == A.TREE + prof["disk_bytes_evidence"] + prof["filesystem_guard_sampling_allowance_bytes"]
    assert prof["environment"]["JETSTREAMER_HISTORICAL_WORKER_V1_6_20"]==old["worker"]["path"]
    assert prof["argv"][5]=="--epoch-hashes="+aliases[0]["destination"]
    assert prof["archive"] == str(ROOT / "output/epoch-230-slots-99665645-99698428.jet")
    assert all(Path(m["destination"]).is_relative_to(ROOT) for m in prof["readonly_bindings"])
    prf=ref("profile.json",prof)
    proof=dict(schema="foundation-epoch230-99698428-retained-disk-preflight-v1",profile=prf,first_slot=FIRST,last_slot=END,
        restored_bank=packet["bank"],bootstrap_custody=prospect["bootstrap_custody"],predecessor_terminal=prof["predecessor_terminal"],
        predecessor_poh_drain=prof["predecessor_poh_drain"],verified_predecessor=closure["completion"],
        compiled_source=prof["compiled_source"],fixture_pid1_drain=drain_ref,exact_disk_namespace_fixture=drain_ref,
        qualified_namespace_stdout=drain["stdout"],fixture_inputs=plan["readonly_bindings"],fixture_scope=drain["scope"],
        native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False)
    proof.update(failed_eof=P.FAILED_EOF,positive_worker_eof=eof,positive_scope=second["scope"],positive_stdout=second["stdout"],
        worker_exec_proof=second["worker_exec_proof"],worker_eof_only=True,
        checkpoint_chain=prof["required_checkpoint_chain"],strict_scope=prof["required_strict_scope"])
    return {"recorded-extent.json":extent,"profile.json":prof,"preflight.json":proof}


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2)+"\n").encode()


def ref(name, value):
    return {"path": str(STATE/name), "sha256": hashlib.sha256(encode(value)).hexdigest()}


if __name__ == "__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("fixture_drain_sha")
    args.add_argument("eof_drain_sha")
    args.add_argument("stage",type=Path)
    a=args.parse_args()
    assert __debug__ and os.geteuid()==0 and re.fullmatch("[0-9a-f]{64}",a.fixture_drain_sha)
    assert a.stage.is_absolute() and a.stage.resolve()==a.stage and not a.stage.exists()
    members=render(a.fixture_drain_sha,a.eof_drain_sha)
    a.stage.mkdir(mode=0o700)
    for name,val in members.items():
        with (a.stage/name).open("xb") as f:
            os.fchmod(f.fileno(),0o400);f.write(encode(val));f.flush();os.fsync(f.fileno())
    print(json.dumps({key:ref(key,val) for key,val in members.items()},sort_keys=True))
