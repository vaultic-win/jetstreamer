"""Seal the adjacent 266 replay from the held snapshot and its independent Bank witness."""
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import runpy

V=Path("/var/lib/jetstreamer")
STATE=V/"horizon266-115155416-retained-disk-dec12-v1"
OLD=V/"horizon266-115150480-retained-disk-dec12-v1"
COLD=V/"horizon266-115139016-frozen-bank-dec10-v1"
FIXTURE=V/"horizon266-115155416-retained-workerless-dec12-v2"
FIRST,LAST=115133734,115155416
UNIT="horizon-qualify-266-115155416-retained-disk-v1.service"
GUARD="horizon-266-115155416-retained-disk-protective-v1"
TERMINAL="epoch266-115155416-retained-disk-terminal-v1.service"
ROOT=Path("/home/ubuntu/.jetstreamer-private/qualification-266-115155416-retained-v2")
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
    path=STAGE/name
    raw=(json.dumps(data,indent=2,sort_keys=True)+"\n").encode()
    if path.exists():
        need(path.read_bytes()==raw,str(path))
        return reference(path)
    with tempfile.NamedTemporaryFile(dir=STAGE) as f:
        f.write(raw)
        os.fchown(f.fileno(),0,1000)
        os.fchmod(f.fileno(),0o440)
        f.flush()
        os.fsync(f.fileno())
        os.link(f.name,path)
    parent=os.open(STAGE,os.O_DIRECTORY)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return dict(path=str(STATE/name),sha256=reference(path)["sha256"])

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
    prior_ref=reference(OLD/"profile.json","800a5b45f0ed5cc87eaba2dd305b4c07cef7d6af8172da0ea29d915a3f2cc78f")
    prior=read(prior_ref)
    fixture_ref=reference(FIXTURE/"verified-drain.json",fixture_digest)
    fixture=read(fixture_ref)
    fixture_scope=read(fixture["fixture_scope"]);ns=fixture_scope["profile"]
    observed=read(fixture["stdout"])
    need(fixture["fixture_drained"] and fixture["namespace_preflight_passed"] and not fixture["worker_started"] and observed["kernel_worker_execve_errno"]=="EACCES" and observed["worker_exec_mount_noexec"],"genuine no-exec fixture")
    need(fixture['schema']=='foundation-266-retained-115155416-workerless-namespace-drain-v2' and fixture['privileges_dropped'] is True and observed['privileges_dropped'] is True,'actual v2 privilege drop')
    need(fixture['remount_proof']==observed['remount_proof'],'actual remount proof binding')
    helper=read(fixture['remount_proof'])
    reference(fixture['mount_helper']['path'],fixture['mount_helper']['sha256'])
    checker=runpy.run_path(fixture['mount_helper']['path'])
    checker['validate_proof'](helper,fixture_scope,fixture['fixture_scope']['sha256'],fixture['producer']['InvocationID'],int(fixture['producer']['MainPID']),helper['private_mount_namespace'])
    need((ns["run_root"],ns["first_slot"],ns["last_slot"])==(str(ROOT),FIRST,LAST),"exercised argv")
    cold_ref=reference(COLD/"verified-drain.json",bank_digest)
    cold=read(cold_ref)
    boot_scope=reference(COLD/"scope.json","efa7e3de5b4b2382006698af54ef17470a6a54014c928e5decd93dd989d445af")
    boot=read(boot_scope)
    need(cold["scope"]==boot_scope and cold["launch"]==reference(COLD/"launch.json"),"cold witness owner or scope")
    need(cold["result"]["invocation_id"]==read(cold["launch"])["owner"]["InvocationID"]=="0c406972016a4817bd718155e8931de5", "actual next Bank invocation")
    need(cold["producer_drained"] and cold["guard_drained"] and cold["result"]["replay_entries_processed"]==0 and cold["publication_authorized"] is False,"cold witness drain")
    pre=read(ns["predecessor_terminal"]);poh=read(ns["predecessor_poh"]);coverage=read(poh["completion"]);src=read(ns["source"])
    need(pre["state"]=="checkpoint-verified" and pre["producer_drained"] and pre["guard_drained"] and coverage["full_poh_verified"] and coverage["terminal"]==ns["predecessor_terminal"] and (coverage["positions"],coverage["blocks"],coverage["skipped_slots"])==(16747,13200,3547),"retained PoH")
    need(coverage["strict_overlap_verified"] and coverage["overlap_positions"]==10029 and coverage["strict_overlap"]==src["closed_predecessor"]["strict_overlap"] and coverage["full_poh"]==src["closed_predecessor"]["full_poh"],"preceding genuine full and strict comparison")
    seam=pre["private_output"]["terminal_checkpoint"]
    bank=cold["result"]["checkpoint"]
    warm=boot["reference"]
    need(bank==ns["reference"]==src["cursor_policy"]["cold"] and warm==src["cursor_policy"]["historical_warm_reference"],"actual cold bootstrap")
    need(seam==src["cursor_policy"]["seam"]==src["overlap"]["checkpoint"] and seam["slot"]==115150480,"actual ten-field overlap endpoint")
    need(src["overlap"]["positions"]==16747 and src["cursor_policy"]["normalize"] is False and src["cursor_policy"]["historical_delta_may_be_applied"] is False,"strict raw overlap")
    need((src["positions"],src["blocks"],src["skips"])==(21683,17200,4483),"complete census")
    need(ns["source_acceptance"]==reference(V/"horizon266-115155416-retained-source-build-dec12-v1/accepted-build.json","81f05e10150b87e54b8b9b87ad2eea2cf34ca1fc788c40a15c1cb1d9ee18c4fc"),"qualified source")
    need(fixture_ref["sha256"]=="982f728ae515474e43d04123aa4b81ae18d0605860303e6b8064837e07b7d823" and observed["invocation"]==fixture["producer"]["InvocationID"],"exact fixture drain")
    target_hash=Path(src["target_snapshot"]["row"]["metadata"]["name"]).name.split("-")[2].split(".")[0]
    need(target_hash=="HGTCpSDBsESkrGitfPv3rMkaXtWUV2RzKSWko425r2Qu","pinned target metadata")
    delta=validate_bank_cursor(cold,warm,bank)
    continuity=save("bootstrap-continuity.json",dict(schema="foundation-epoch266-115155416-retained-bootstrap-continuity-v1",source=ns["source"],inputs=ns["bootstrap_custody"],bank_restore_drain=cold_ref,
        predecessor={"terminal":ns["predecessor_terminal"],"poh":ns["predecessor_poh"],"completion":poh["completion"],"manifest":coverage["manifest"]},
        bootstrap_checkpoint=warm,worker_restored_checkpoint=bank,bootstrap_consensus_match=True,
        predecessor_raw_next_write_version=warm["next_write_version"],successor_raw_first_write_version=bank["next_write_version"],raw_cursor_difference=delta,
        historical_delta_may_be_applied=False,strict_overlap_positions=16747,strict_overlap_verified=False,overlap_checkpoint=seam,older_intermediate_checkpoint=src["overlap"]["older_intermediate_checkpoint"],intermediate_checkpoint=src["overlap"]["intermediate_checkpoint"],first_slot=FIRST,last_slot=LAST,
        positions=21683,blocks=17200,terminal_accounts_hash=target_hash,terminal_blockhash=src["finalized_edges"][str(LAST)]["blockhash"],
        workerless_fixture=fixture_ref,replay_admitted=False,publication_authorized=False))
    extent=save("recorded-extent.json",dict(schema="foundation-epoch266-115155416-retained-recorded-extent-v1",recorded_start_slot=FIRST,recorded_end_slot=LAST,recorded_positions=21683,recorded_poh_blocks=17200,
        warmup_blocks=0,warmup_positions=0,source=ns["source"],publication_authorized=False))
    binding=list(ns["readonly_bindings"])
    worker=prior["worker"];node=prior["node"]
    need(reference(worker["path"])==worker and reference(node["path"])==node and worker["sha256"]==observed["bound_worker_source_sha256"]==ns["worker"]["sha256"] and node["sha256"]==ns["node"]["sha256"],"sealed worker and node")
    binding.append(dict(ns["worker_binding"]))
    for row in binding:need(identity(row["path"])=={k:row[k] for k in IDENT},row["path"])
    env={k:v.replace(prior["run_root"],str(ROOT)) for k,v in prior["environment"].items()}
    p={name:prior[name] for name in ("compiled_source","merged_source","producer_deployment","source_revision","guard","readonly_directories","ext4_layout_helper","cpu_selection","exclusive_cpus","disk_bytes_evidence","filesystem_guard_sampling_allowance_bytes","properties","producer_ram_bytes","guard_ram_bytes","terminal_ram_bytes","startup_controller_ram_bytes","swap_bytes","terminal_cpu","guard_cpu","runtime_maximum_seconds","filesystem_device","kernel_tree_quota","tmpfs_bytes","scratch_fstype")}
    p.update(schema="foundation-epoch266-115155416-retained-disk-runtime-profile-v1",epoch=266,state=str(STATE),run_root=str(ROOT),
        unit=UNIT,guard_unit=GUARD,guard_timer=GUARD+".timer",terminal_unit=TERMINAL,bootstrap_slot=FIRST-1,first_slot=FIRST,last_slot=LAST,recorded_first_slot=FIRST,slots=[FIRST,LAST],
        node=node,worker=worker,environment=env,argv=ns["argv"],archive=next(a.split("=",1)[1] for a in ns["argv"] if a.startswith("--horizon-output=")),
        source=ns["source"],prepared_source=ns["source"],bootstrap_custody=ns["bootstrap_custody"],previous_profile=prior_ref,
        predecessor_terminal=ns["predecessor_terminal"],predecessor_poh_drain=ns["predecessor_poh"],predecessor_completion=poh["completion"],continuity=continuity,
        bootstrap_bank_witness=cold_ref,restored_bank_reference=bank,strict_overlap_reference=seam,older_intermediate_checkpoint=src["overlap"]["older_intermediate_checkpoint"],intermediate_checkpoint=src["overlap"]["intermediate_checkpoint"],strict_overlap_positions=16747,strict_overlap_blocks=13200,strict_overlap_skips=3547,strict_overlap_first_slot=FIRST,strict_overlap_last_slot=115150480,strict_overlap_verified=False,normalization_authorized=False,checkpoint_names=ns["checkpoint_names"],extent=extent,
        expected_terminal_blockhash=src["finalized_edges"][str(LAST)]["blockhash"],expected_terminal_accounts_hash=target_hash,
        retained_predecessor_cursor=warm["next_write_version"],retained_predecessor_write_cursor=warm["next_write_version"],
        expected_restored_write_cursor=bank["next_write_version"],expected_worker_restore_cursor=bank["next_write_version"],
        expected_positions=21683,expected_recorded_positions=21683,expected_blocks=17200,expected_poh_blocks=17200,expected_recorded_poh_blocks=17200,
        expected_warmup_positions=0,expected_warmup_blocks=0,disk_bytes_whole_tree=192*GIB,placement_home_bytes=192*GIB+(8<<30)+(128<<20),
        retained_input_bytes_to_transfer=0,readonly_bindings=binding,required_readonly_mount_flags=["ro","nosuid","nodev","noexec"],qualified_mount_helper=fixture["mount_helper"],qualified_mount_proof=fixture["remount_proof"],guard_fixture=fixture_ref,exact_disk_namespace_fixture=fixture_ref,fixture_pid1_drain=fixture_ref,namespace_fixture=fixture_ref,
        placement_proposal=dict(prior["placement_proposal"],disk_bytes_whole_tree=192*GIB),native_cli_qualified=True,production_admitted=False,publication_authorized=False)
    actor=Path(__file__).with_name('worker_exec_probe.py')
    route=runpy.run_path(str(actor))
    manifest=read(route['MANIFEST'])
    need(any(row==dict(path='jetstreamer-node/src/historical.rs',sha256=route['HISTORICAL_SHA']) for row in manifest['blobs']),'actual parent copy/exec compiled source')
    need(manifest['source']==p['source_revision'],'compiled parent source revision')
    p['worker_execution_route']=dict(schema='foundation-266-private-copied-worker-route-v1',parent_revision=route['PARENT_REVISION'],parent_historical_source_sha256=route['HISTORICAL_SHA'],parent_source_manifest=route['MANIFEST'],method='hash-copy-then-exec',source_mount_noexec=True,runtime_copy_mode=0o550,guarded_probe_required=True,probe_protocol_frames=0,probe_maximum_seconds=route['MAX_SECONDS'],probe_maximum_copy_bytes=route['MAX_BYTES'],probe_directory=str(ROOT/'scratch/worker-execution-proof'),probe_helper=dict(path=str(STATE/'assets/worker_exec_probe.py'),sha256=hashlib.sha256(actor.read_bytes()).hexdigest()))
    route['policy'](p)
    profile=save("profile.json",p)
    return profile,save("preflight.json",dict(schema="foundation-epoch266-115155416-retained-disk-preflight-v1",profile=profile,first_slot=FIRST,last_slot=LAST,
        bootstrapped_from=ns["bootstrap_custody"],restored_bank=cold_ref,exact_disk_namespace_fixture=fixture_ref,guard_fixture=fixture_ref,qualified_namespace_stdout=fixture["stdout"],kernel_worker_execve_errno="EACCES",
        source_revision=p["source_revision"],compiled_source=p["compiled_source"],predecessor_terminal=ns["predecessor_terminal"],predecessor_poh_drain=ns["predecessor_poh"],
        fixture_inputs=[dict(destination=r["destination"],identity=identity(r["path"])) for r in binding],
        native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False))

if __name__=="__main__":
    need(os.geteuid()==0 and __debug__,"standard root interpreter")
    import sys
    need(len(sys.argv)==4,"BANK_DRAIN_SHA FIXTURE_DRAIN_SHA EMPTY_STAGE required")
    STAGE=Path(sys.argv[3]);need(STAGE.is_absolute() and not STAGE.exists(),"unused staging directory");STAGE.mkdir(mode=0o700)
    print(json.dumps(seal(*sys.argv[1:3])))
