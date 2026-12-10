"""Seal the adjacent 266 replay from the held snapshot and its independent Bank witness."""
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

V=Path("/var/lib/jetstreamer")
STATE=V/"horizon266-115139016-recorder-disk-v1"
OLD=V/"horizon266-115133733-recorder-disk-v1"
COLD=V/"horizon266-115139016-frozen-bank-dec10-v1"
FIXTURE=V/"horizon266-115139016-recorder-workerless-dec10-v1"
FIRST,LAST=115133734,115139016
UNIT="horizon-qualify-266-115139016-recorder-disk-v1.service"
GUARD="horizon-266-115139016-recorder-disk-protective-v1"
TERMINAL="epoch266-115139016-recorder-disk-terminal-v1.service"
ROOT=Path("/home/ubuntu/.jetstreamer-private/qualification-266-115139016-recorder-v1")
FIELDS=("slot","bank_hash","accounts_hash","last_blockhash","capitalization","transaction_count","tick_height","slot_complete")
IDENT=("device","inode","size","ctime_ns","mtime_ns")
GIB=1<<30

def need(condition,message):
    if not condition:
        raise ValueError(message)

def reference(p, digest=None):
    path=Path(p)
    s=path.lstat()
    need(path.resolve()==path and stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode & 0o022,str(path))
    with path.open("rb") as f:
        actual=hashlib.file_digest(f,"sha256").hexdigest()
        after=os.fstat(f.fileno())
    need((s.st_ino,s.st_ctime_ns)==(after.st_ino,after.st_ctime_ns) and (digest is None or digest==actual),str(path))
    return {"path":str(path),"sha256":actual}

def read(ref):
    p=Path(reference(ref["path"],ref["sha256"])["path"])
    return json.loads(p.read_bytes())

def save(name,data):
    path=STATE/name
    raw=(json.dumps(data,indent=2,sort_keys=True)+"\n").encode()
    if path.exists():
        need(path.read_bytes()==raw,str(path))
        return reference(path)
    with tempfile.NamedTemporaryFile(dir=STATE) as f:
        f.write(raw)
        os.fchown(f.fileno(),0,1000)
        os.fchmod(f.fileno(),0o440)
        f.flush()
        os.fsync(f.fileno())
        os.link(f.name,path)
    parent=os.open(STATE,os.O_DIRECTORY)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return reference(path)

def identity(path):
    st=Path(path).lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode & 0o222,str(path))
    return dict(zip(IDENT,(st.st_dev,st.st_ino,st.st_size,st.st_ctime_ns,st.st_mtime_ns)))


def validate_bank_cursor(cold,warm,bank):
    need(all(type(warm[k]) is type(bank[k]) and warm[k]==bank[k] for k in FIELDS), 'all eight Bank consensus fields')
    need(bank['slot']==FIRST-1 and type(bank['write_count']) is int and bank['write_count']==0,'zero-entry Bank checkpoint')
    need(warm['next_write_version']==188191376711, 'retained predecessor cursor')
    need(type(bank['next_write_version']) is int and 0<=bank['next_write_version']<1<<64,'cold cursor domain')
    need(cold['result']['comparison']==dict(consensus_match=True,differing_consensus_fields=[],write_version_cursor_match=warm['next_write_version']==bank['next_write_version']), 'Bank verdict')
    delta=bank['next_write_version']-warm['next_write_version']
    cursor=cold['cursor_comparison']
    need(cursor['warm_next_write_version']==warm['next_write_version'] and cursor['cold_next_write_version']==bank['next_write_version'] and cursor['cold_minus_warm']==delta and cursor['consensus_fields_compared']==list(FIELDS) and cursor['verified_normalized_history'] is False,'actual Bank cursor comparison')
    return delta

def seal(bank_digest, fixture_digest):
    need(all(isinstance(x,str) and len(x)==64 and all(c in "0123456789abcdef" for c in x) for x in (bank_digest,fixture_digest)),"exact Bank and fixture receipt digests")
    prior_ref=reference(OLD/"profile.json","4116ae78586ad8185d28b46007d0e1be2806017f69dec001eb67d07b1b03571e")
    prior=read(prior_ref)
    fixture_ref=reference(FIXTURE/"verified-drain.json",fixture_digest)
    fixture=read(fixture_ref)
    ns=read(fixture["fixture_scope"])["profile"]
    observed=read(fixture["stdout"])
    need(fixture["fixture_drained"] and fixture["namespace_preflight_passed"] and not fixture["worker_started"] and observed["kernel_worker_execve_errno"]=="EACCES" and observed["worker_exec_mount_noexec"],"genuine no-exec fixture")
    need((ns["run_root"],ns["first_slot"],ns["last_slot"])==(str(ROOT),FIRST,LAST),"exercised argv")
    cold_ref=reference(COLD/"verified-drain.json",bank_digest)
    cold=read(cold_ref)
    boot_scope=reference(COLD/"scope.json","efa7e3de5b4b2382006698af54ef17470a6a54014c928e5decd93dd989d445af")
    boot=read(boot_scope)
    need(cold["scope"]==boot_scope and cold["launch"]==reference(COLD/"launch.json"),"cold witness owner or scope")
    need(cold["result"]["invocation_id"]==read(cold["launch"])["owner"]["InvocationID"]=="0c406972016a4817bd718155e8931de5", "actual next Bank invocation")
    need(cold["producer_drained"] and cold["guard_drained"] and cold["result"]["replay_entries_processed"]==0 and cold["publication_authorized"] is False,"cold witness drain")
    pre=read(ns["predecessor_terminal"]);poh=read(ns["predecessor_poh"]);coverage=read(poh["completion"]);src=read(ns["source"])
    need(pre["state"]=="checkpoint-verified" and pre["producer_drained"] and pre["guard_drained"] and coverage["full_poh_verified"] and coverage["terminal"]==ns["predecessor_terminal"] and (coverage["positions"],coverage["blocks"],coverage["skipped_slots"])==(6485,5700,785),"retained PoH")
    warm=pre["private_output"]["terminal_checkpoint"]; bank=cold["result"]["checkpoint"]
    need(warm==boot["reference"]==ns["reference"] and all(type(warm[k])==type(bank[k]) and warm[k]==bank[k] for k in FIELDS) and bank["slot"]==FIRST-1 and bank["write_count"]==0 and warm["write_count"]==1559,"warm and cold Bank seam")
    need(src["edges"][str(FIRST)]["previousBlockhash"]==bank["last_blockhash"] and src["edges"][str(FIRST)]["parentSlot"]==bank["slot"] and src["input_metadata"]["bootstrap"]["accounts_hash"]==bank["accounts_hash"],"source and Bank seam")
    need((src["positions"],src["finalized_blocks"],src["skipped_slots"])==(5283,4000,1283),"complete source census")
    delta=validate_bank_cursor(cold,warm,bank)
    continuity=save("bootstrap-continuity.json",dict(schema="foundation-epoch266-115139016-bootstrap-continuity-v1",source=ns["source"],inputs=ns["bootstrap_custody"],bank_restore_drain=cold_ref,
        predecessor={"terminal":ns["predecessor_terminal"],"poh":ns["predecessor_poh"],"completion":poh["completion"],"manifest":coverage["manifest"]},
        bootstrap_checkpoint=warm,worker_restored_checkpoint=bank,bootstrap_consensus_match=True,
        predecessor_raw_next_write_version=warm["next_write_version"],successor_raw_first_write_version=bank["next_write_version"],raw_cursor_difference=delta,
        normalized_archive_join_required=True,normalized_archive_join_verified=False,first_slot=FIRST,last_slot=LAST,
        positions=5283,blocks=4000,terminal_accounts_hash=src["input_metadata"]["terminal"]["accounts_hash"],terminal_blockhash=src["edges"][str(LAST)]["blockhash"],
        workerless_fixture=fixture_ref,replay_admitted=False,publication_authorized=False))
    extent=save("recorded-extent.json",dict(schema="foundation-epoch266-115139016-recorder-recorded-extent-v1",recorded_start_slot=FIRST,recorded_end_slot=LAST,recorded_positions=5283,recorded_poh_blocks=4000,
        warmup_blocks=0,warmup_positions=0,source=ns["source"],publication_authorized=False))
    binding=list(ns["readonly_bindings"])
    worker=prior["worker"];node=prior["node"]
    need(reference(worker["path"])==worker and reference(node["path"])==node and worker["sha256"]==observed["bound_worker_source_sha256"]==ns["worker"]["sha256"] and node["sha256"]==ns["node"]["sha256"],"sealed worker and node")
    binding.append(dict(kind="worker",destination=str(ROOT/"ledger/historical-worker"),**worker,**identity(worker["path"])))
    for row in binding:need(identity(row["path"])=={k:row[k] for k in IDENT},row["path"])
    env={k:v.replace(prior["run_root"],str(ROOT)) for k,v in prior["environment"].items()}
    p={name:prior[name] for name in ("compiled_source","merged_source","producer_deployment","source_revision","guard","readonly_directories","ext4_layout_helper","cpu_selection","exclusive_cpus","disk_bytes_evidence","filesystem_guard_sampling_allowance_bytes","properties","producer_ram_bytes","guard_ram_bytes","terminal_ram_bytes","startup_controller_ram_bytes","swap_bytes","terminal_cpu","guard_cpu","runtime_maximum_seconds","filesystem_device","kernel_tree_quota","tmpfs_bytes","scratch_fstype")}
    p.update(schema="foundation-epoch266-115139016-recorder-disk-runtime-profile-v1",epoch=266,state=str(STATE),run_root=str(ROOT),
        unit=UNIT,guard_unit=GUARD,guard_timer=GUARD+".timer",terminal_unit=TERMINAL,bootstrap_slot=FIRST-1,first_slot=FIRST,last_slot=LAST,recorded_first_slot=FIRST,slots=[FIRST,LAST],
        node=node,worker=worker,environment=env,argv=ns["argv"],archive=next(a.split("=",1)[1] for a in ns["argv"] if a.startswith("--horizon-output=")),
        source=ns["source"],prepared_source=ns["source"],bootstrap_custody=ns["bootstrap_custody"],previous_profile=prior_ref,
        predecessor_terminal=ns["predecessor_terminal"],predecessor_poh_drain=ns["predecessor_poh"],predecessor_completion=poh["completion"],continuity=continuity,
        bootstrap_bank_witness=cold_ref,restored_bank_reference=warm,checkpoint_names=ns["checkpoint_names"],extent=extent,
        expected_terminal_blockhash=src["edges"][str(LAST)]["blockhash"],expected_terminal_accounts_hash=src["input_metadata"]["terminal"]["accounts_hash"],
        retained_predecessor_cursor=warm["next_write_version"],retained_predecessor_write_cursor=warm["next_write_version"],
        expected_restored_write_cursor=bank["next_write_version"],expected_worker_restore_cursor=bank["next_write_version"],
        expected_positions=5283,expected_recorded_positions=5283,expected_blocks=4000,expected_poh_blocks=4000,expected_recorded_poh_blocks=4000,
        expected_warmup_positions=0,expected_warmup_blocks=0,disk_bytes_whole_tree=192*GIB,placement_home_bytes=192*GIB+(8<<30)+(128<<20),
        retained_input_bytes_to_transfer=0,readonly_bindings=binding,guard_fixture=fixture_ref,exact_disk_namespace_fixture=fixture_ref,fixture_pid1_drain=fixture_ref,namespace_fixture=fixture_ref,
        placement_proposal=dict(prior["placement_proposal"],disk_bytes_whole_tree=192*GIB),native_cli_qualified=True,production_admitted=False,publication_authorized=False)
    profile=save("profile.json",p)
    return profile,save("preflight.json",dict(schema="foundation-epoch266-115139016-recorder-disk-preflight-v1",profile=profile,first_slot=FIRST,last_slot=LAST,
        bootstrapped_from=ns["bootstrap_custody"],restored_bank=cold_ref,exact_disk_namespace_fixture=fixture_ref,guard_fixture=fixture_ref,qualified_namespace_stdout=fixture["stdout"],kernel_worker_execve_errno="EACCES",
        source_revision=p["source_revision"],compiled_source=p["compiled_source"],predecessor_terminal=ns["predecessor_terminal"],predecessor_poh_drain=ns["predecessor_poh"],
        fixture_inputs=[dict(destination=r["destination"],identity=identity(r["path"])) for r in binding],
        native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False))

if __name__=="__main__":
    need(os.geteuid()==0 and __debug__,"standard root interpreter")
    import sys
    need(len(sys.argv)==3,"BANK_DRAIN_SHA FIXTURE_DRAIN_SHA required")
    print(json.dumps(seal(*sys.argv[1:])))
