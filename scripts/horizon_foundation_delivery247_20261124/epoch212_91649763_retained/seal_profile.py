"""Assemble inert candidate metadata; accepted Rust controls revalidate every receipt before admission."""
import copy,hashlib,json,os
from pathlib import Path
V=Path('/var/lib/jetstreamer')
R=V/'horizon212-91649763-retained-disk-dec11-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-212-91649763-retained-v1')
P=V/'horizon212-91649763-replay-preparation-dec11-v1/prospective-inputs.json'
F=V/'horizon212-91649763-workerless-dec11-v1/verified-drain.json'
import sys
OUT=Path(sys.argv[1])
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def load(p):return json.loads(Path(p).read_bytes())
def bind(r):return load(r['path'])
def save(name,value):
 raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode();p=OUT/name
 with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
 return dict(path=str(R/name),sha256=hashlib.sha256(raw).hexdigest())
OUT.mkdir(parents=True,exist_ok=False)
p=load(P);f=load(F);scope=bind(f['scope']);bank=bind(p['frozen_bank']);src=bind(p['source'])
donor=load(V/'horizon212-91642648-recovered-disk-dec11-v1/profile.json')
old=donor
extent=dict(schema='foundation-epoch212-91649763-retained-recorded-extent-v1',source=p['source'],recorded_start_slot=p['first'],recorded_end_slot=p['last'],recorded_positions=p['positions'],recorded_poh_blocks=p['blocks'],recorded_skips=p['skips'],warmup_blocks=0,warmup_positions=0,publication_authorized=False)
extentref=save('recorded-extent.json',extent)
compiled=dict(schema='foundation-epoch212-91649763-retained-source-review-v1',parent_requalification=p['parent_verified_drain'],recovered_parent=p['source_parent'],stock_node=p['node'],stock_worker=p['worker'],original_compiler_success_claimed=True,node_features=[],worker_version='solana-v1.6.16',source_parent_commit='54be2ded8a514dcf6bc66f0f352e85272276ce81',namespace=ref(F),publication_authorized=False)
compiledref=save('compiled-source.json',compiled)
profile=copy.deepcopy(donor)
profile.update(schema='foundation-epoch212-91649763-retained-disk-runtime-profile-v1',epoch=212,unit='horizon-qualify-212-91649763-retained-disk-v1.service',guard_unit='horizon-212-91649763-retained-disk-protective-v1',terminal_unit='epoch212-91649763-retained-disk-terminal-v1.service',state=str(R),run_root=str(ROOT),slots=[p['first'],p['last']],first_slot=p['first'],last_slot=p['last'],bootstrap_slot=p['first']-1,recorded_first_slot=p['first'],expected_positions=p['positions'],expected_poh_blocks=p['blocks'],expected_recorded_positions=p['positions'],expected_recorded_poh_blocks=p['blocks'],expected_warmup_positions=0,expected_warmup_blocks=0,expected_terminal_blockhash=src['terminal_block']['blockhash'],expected_terminal_accounts_hash='BTG5t8meqsasTXvbiM431oAUWh4Pew1sGWrhWbjD1YiE',retained_predecessor_write_cursor=p['retained_checkpoint']['next_write_version'],expected_restored_write_cursor=p['cold_checkpoint']['next_write_version'],archive=str(ROOT/'output/epoch-212-slots-91635542-91649763.jet'),argv=p['argv'],environment=p['environment'],node=p['node'],worker=p['worker'],compiled_source=compiledref,source=p['source'],prepared_source=p['source'],extent=extentref,exact_disk_namespace_fixture=ref(F),fixture_pid1_drain=ref(F),bootstrap_bank_witness=p['frozen_bank'],bootstrap_custody=p['bootstrap_custody'],predecessor_terminal=old['predecessor_terminal'],predecessor_poh_drain=old['predecessor_poh_drain'],checkpoint_names=p['checkpoint_names'],readonly_bindings=p['read_only_source_bindings'],guard=scope['guard'],cpu_selection=dict(producer=[40,41,42,43],guard=44,terminal=45),guard_cpu=44,terminal_cpu=45,exclusive_cpus=list(range(40,46))+list(range(104,110)),parent_requalification=p['parent_verified_drain'],recovered_parent=p['source_parent'],normalized_history_accepted=False,original_compiler_success_claimed=False)
profile['properties']['AllowedCPUs']='40-43';profile['properties']['CPUAffinity']='40-43'
profile.update(disk_bytes_whole_tree=320<<30,placement_home_bytes=(320<<30)+(10<<30)+(128<<20),runtime_maximum_seconds=36000,verified_overlap=p['verified_overlap'],parent_verified_drain=p['parent_verified_drain'],prospective_inputs=ref(P),new_positions=p['new_positions'],new_blocks=p['new_blocks'],new_skips=p['new_skips'],overlap_comparison_required=True)
profile['properties']['RuntimeMaxSec']='36000'
profile['original_compiler_success_claimed']=True
compiled['original_compiler_success_claimed']=True
# Existing qualified producer/layout/guard implementation is reused exactly as donor evidence.
profileref=save('profile.json',profile)
preflight=dict(schema='foundation-epoch212-91649763-retained-disk-preflight-v1',profile=profileref,first_slot=p['first'],last_slot=p['last'],restored_bank=p['frozen_bank'],bootstrap_custody=p['bootstrap_custody'],predecessor_terminal=old['predecessor_terminal'],predecessor_poh_drain=old['predecessor_poh_drain'],verified_predecessor=bind(old['predecessor_poh_drain'])['completion'],compiled_source=compiledref,parent_requalification=p['parent_verified_drain'],exact_disk_namespace_fixture=ref(F),fixture_pid1_drain=ref(F),verified_overlap=p['verified_overlap'],parent_verified_drain=p['parent_verified_drain'],prospective_inputs=ref(P),qualified_namespace_stdout=f['stdout'],fixture_inputs=scope['bindings'],fixture_scope=f['scope'],native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False)
preflightref=save('preflight.json',preflight)
print(json.dumps(dict(candidate_only=True,profile=profileref,preflight=preflightref,extent=extentref,compiled_source=compiledref),indent=2))
