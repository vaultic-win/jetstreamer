"""Derive the exact new scope in memory; --stage writes inert metadata only."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat

HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
STATE=V/'horizon266-115167580-retained-disk-dec12-v1'
OLD=V/'horizon266-115161723-retained-disk-dec12-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-266-115167580-retained-v1')
FIRST,LAST=115133734,115167580
UNIT='horizon-qualify-266-115167580-retained-disk-v1.service'
GUARD='horizon-266-115167580-retained-disk-protective-v1'
TERMINAL='epoch266-115167580-retained-disk-terminal-v1.service'
SOURCE=dict(path=str(V/'horizon266-115167580-retained-source-build-dec12-v1/output/source-candidate.json'),sha256='f2c0f5f18af6f127fc5a0198f9d73bc26ec34223c5d6c161f0c33fcbc99216a1')
ACCEPTANCE=dict(path=str(V/'horizon266-115167580-retained-source-build-dec12-v1/accepted-build.json'),sha256='be6e7053fd53a50ce42f2723799cec519128d9eb71581dade188fec9432913dd')
NEG=dict(path=str(V/'horizon266-115167580-retained-workerless-dec12-v1/verified-drain.json'),sha256='bfecb7004edd5db809841971479d680ebfb07ed5e3d252656bb70466eb03d019')
POS=dict(path=str(V/'horizon266-115167580-retained-worker-eof-dec12-v1/verified-drain.json'),sha256='7c8b1d67b2a617a95f9ab702bec764ea7ea7bed7d43a20266e1a6083f005903b')
PRIOR=dict(path=str(OLD/'profile.json'),sha256='e67d673d1c7ad2025b4879115788f62a7313ad7f5172ba781ec3dcc786de17b8')
FIELDS=('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version')
TREE=208<<30
RAM=192<<30
SAMPLING=10<<30
RECEIPTS=128<<20
HOME=TREE+SAMPLING+RECEIPTS

def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def ref(path,data=None):return dict(path=str(path),sha256=sha(Path(path).read_bytes() if data is None else data))
def bound(r):
 p=Path(r['path']);s=p.lstat();data=p.read_bytes();a=p.lstat()
 assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022
 assert (s.st_ino,s.st_ctime_ns,s.st_size)==(a.st_ino,a.st_ctime_ns,a.st_size) and sha(data)==r['sha256'],p
 return json.loads(data)
def runtime(name,data):return ref(STATE/name,encode(data))

def validate_eof(copy,fixture,seen,proof):
 assert copy['schema']=='foundation-266-115167580-guarded-worker-copy-exec-v1'
 assert copy['source_candidate']==SOURCE and copy['source_acceptance']==ACCEPTANCE
 assert copy['unit']==fixture['unit'] and copy['producer_invocation']==seen['invocation']
 assert copy['producer_pid']==copy['child_parent_pid']==seen['producer_pid']==proof['pid']
 assert copy['runner_plan_sha256']==seen['scope'] and copy['worker_execution_route']==fixture['worker_execution_route']
 src=fixture['worker_binding']
 assert copy['source_binding']==src and copy['source_mount_flags']==['ro','nosuid','nodev','noexec']
 assert copy['copy']['sha256']==src['sha256']==fixture['worker']['sha256']
 assert copy['copy']['path']==str(Path(fixture['worker_execution_route']['probe_directory'])/'bound-worker/historical-worker')
 meta=copy['copy']['identity']
 assert copy['child_executable_identity']==meta and meta['uid']==meta['gid']==1000 and meta['mode']==0o550
 assert meta['size']==src['size'] and (meta['device'],meta['inode'])!=(src['device'],src['inode'])
 assert copy['child_mount_namespace']==copy['producer_mount_namespace']==proof['private_mount_namespace']
 assert copy['child_uids']==copy['child_gids']==[1000]*4 and copy['child_groups']==[]
 assert copy['child_capabilities']=={k:0 for k in ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')}
 assert copy['child_no_new_privileges']==1 and copy['child_pid']>0 and copy['child_start_ticks']>0
 assert copy['stdin_bytes_sent']==copy['returncode']==copy['stdout_bytes']==copy['stderr_bytes']==0
 assert copy['initialize_request_sent'] is copy['replay_requested'] is copy['publication_authorized'] is False
 assert copy['child_reaped'] is True and 'noexec' not in copy['copy_mount_flags'] and 'rw' in copy['copy_mount_flags']
 assert copy['child_cgroup']=='0::/system.slice/'+fixture['unit'] and 0<=copy['elapsed_seconds']<=5

def validate_fixtures(negative,positive,ns,output,source):
 assert negative['schema']=='foundation-266-115167580-workerless-namespace-drain-v1'
 assert positive['schema']=='foundation-266-115167580-eof-namespace-drain-v1'
 assert negative['fixture_drained'] is positive['fixture_drained'] is True
 assert negative['namespace_preflight_passed'] is positive['namespace_preflight_passed'] is True
 assert negative['privileges_dropped'] is positive['privileges_dropped'] is True
 assert negative['worker_started'] is False and negative['copied_worker_eof_qualified'] is False
 assert positive['worker_started'] is True and positive['copied_worker_eof_qualified'] is True
 assert positive['negative_fixture']==NEG
 for row in (negative,positive):
  assert row['source_acceptance']==ACCEPTANCE and row['source_candidate']==SOURCE
  assert row['production_admitted'] is row['publication_authorized'] is False
  assert row['mount_helper']['sha256']=='fe8233fda7c5b78cac993d222deee4a58a068d3d3e963fdd12845bb47c3de935'
  proof=bound(row['remount_proof']);seen=bound(row['stdout']);scope=bound(row['fixture_scope'])
  assert proof['scope_sha256']==row['fixture_scope']['sha256'] and proof['invocation']==row['producer']['InvocationID']
  assert proof['root_propagation_private'] is True and proof['remount_flags']==4143
  assert proof['host_mount_namespace']!=proof['private_mount_namespace']
  assert len(proof['after'])==6 and all(set(['ro','nosuid','nodev','noexec'])<=set(x['flags']) for x in proof['after'])
  guard=row['guard_copy'];assert guard['original']==row['guard_sample']
  assert guard['original']['sha256']==guard['readable']['sha256']
  assert (guard['readable_identity']['uid'],guard['readable_identity']['gid'],guard['readable_identity']['mode'])==(0,1000,0o440)
  assert guard['original_identity']['mode']==0o400 and guard['original_directory_unchanged'] is True
  assert guard['producer_invocation']==row['producer']['InvocationID']
  assert bound(guard['original'])==bound(guard['readable'])
  fixture=scope['profile']
  assert fixture['checkpoint_chain']==source['checkpoint_chain']
  assert proof['schema']=='foundation-266-115167580-private-bind-remount-v1'
  assert seen['scope']==row['fixture_scope']['sha256'] and seen['invocation']==row['producer']['InvocationID']
  assert seen['privileges_dropped'] is True and seen['worker_started'] is row['worker_started']
  assert row['pid1_success_cursor'] and proof['pid']==int(row['producer']['MainPID'])
  assert row['worker']['sha256']==ns['worker']['sha256'] and row['parent']['sha256']==ns['node']['sha256']
  if row is positive:
   assert seen['copied_worker_eof_qualified'] is True and seen['exit']==0
   copy=seen['worker_exec_proof']
   # The EOF event used its own private run root. Its exact six sources remain held.
   for a,b in zip(fixture['readonly_bindings']+[fixture['worker_binding']],ns['readonly_bindings']+[ns['worker_binding']],strict=True):
    assert {k:v for k,v in a.items() if k!='destination'}=={k:v for k,v in b.items() if k!='destination'}
   validate_eof(copy,fixture,seen,proof)
 assert output['kernel_worker_execve_errno']=='EACCES' and output['worker_exec_mount_noexec'] is True
 assert ns['run_root']==str(ROOT) and (ns['first_slot'],ns['last_slot'])==(FIRST,LAST)
 assert ns['source']==SOURCE and ns['source_acceptance']==ACCEPTANCE
 assert ns['checkpoint_chain']==source['checkpoint_chain']
 assert len(source['checkpoint_chain'])==6 and [r['slot'] for r in source['checkpoint_chain']]==[115133733,115139016,115143762,115150480,115155416,115161723]
 assert all(set(row)==set(FIELDS) for row in source['checkpoint_chain'])
 assert source['checkpoint_chain'][0]==source['cursor_policy']['cold'] and source['checkpoint_chain'][-1]==source['cursor_policy']['seam']
 for i,key in enumerate(('coldest_intermediate','oldest_intermediate','older_intermediate','intermediate'),1):
  assert source['overlap'][key+'_checkpoint']==source['cursor_policy'][key]==source['checkpoint_chain'][i]
 assert source['cursor_policy']['normalize'] is source['cursor_policy']['historical_delta_may_be_applied'] is False
 assert source['overlap']['positions']==27990 and source['positions']==33847 and source['blocks']==27600 and source['skips']==6247
 assert source['checkpoint_chain'][0]['next_write_version']==188195934302 and source['checkpoint_chain'][-1]['next_write_version']==188292340613

def render():
 assert __debug__
 prior=bound(PRIOR);src=bound(SOURCE);acceptance=bound(ACCEPTANCE)
 negative,positive=bound(NEG),bound(POS)
 ns=bound(negative['fixture_scope'])['profile'];output=bound(negative['stdout'])
 validate_fixtures(negative,positive,ns,output,src)
 assert acceptance['source_revision']=='d479c048ad96372b5ff54b547e75d463aba38c23'
 assert acceptance['build_checkout_revision']=='ae462fde632d45c87c91e2adbf8c119615009e44'
 assert acceptance['normal_test_count']==7 and len(acceptance['command_results'])==5
 assert acceptance['actual_metadata_test_succeeded'] is True and acceptance['pid1_success']
 assert acceptance['invocation_id']=='594f6a7f6b044ade93f9f8da0698f534'
 assert acceptance['archive_payload_scanned'] is acceptance['full_poh_repeated'] is False
 assert acceptance['tests_passed'] and acceptance['actual_source_validation_succeeded'] and acceptance['cgroup_drained']
 assert acceptance['proposal']==SOURCE and acceptance['publication_authorized'] is False
 closed=src['closed_predecessor'];pre=bound(closed['terminal']);done=bound(closed['completion']);drain=bound(closed['drain'])
 assert pre['state']=='checkpoint-verified' and pre['producer_drained'] and pre['guard_drained']
 assert done['full_poh_verified'] and done['strict_overlap_verified'] and done['terminal']==closed['terminal']
 assert (done['positions'],done['blocks'],done['skipped_slots'])==(27990,22400,5590)
 assert done['full_poh']==closed['full_poh'] and done['strict_overlap']==closed['strict_overlap'] and drain['completion']==closed['completion']
 assert pre['private_output']['terminal_checkpoint']==src['checkpoint_chain'][-1]
 prior_full=bound(closed['full_poh']);prior_strict=bound(closed['strict_overlap'])
 assert prior_strict['strict_overlap_accepted'] is True and prior_full['full_poh_verified'] is True
 assert prior_full['producer_invocation']==done['producer_invocation']==pre['invocation_id']==prior_strict['successor_invocation']
 assert prior_full['verifier_invocation']==done['verifier_invocation']==drain['verifier_invocation']
 assert prior_full['terminal']==closed['terminal'] and prior_strict['successor_full_poh']==closed['full_poh']
 assert (prior_strict['positions'],prior_strict['blocks'],prior_strict['skipped_slots'])==(21683,17200,4483)
 assert (prior_strict['raw_write_start'],prior_strict['raw_write_end_exclusive'])==(188195934302,188269652132)
 assert prior['checkpoint_chain']==src['checkpoint_chain'][:-1]
 budget=json.loads((HERE/'budget-evidence.json').read_bytes())
 assert budget['predecessor_profile']==PRIOR and budget['memory_peak_source']==closed['terminal']
 assert budget['predecessor_invocation']==pre['invocation_id'] and prior['disk_bytes_whole_tree']==budget['predecessor_tree_cap_bytes']
 assert budget['tree_cap_bytes']==TREE and budget['producer_memory_bytes']==RAM and budget['placement_home_bytes']==HOME
 assert any(x['_PID']=='1' and x['UNIT']==pre['unit'] and '3h 18min 30.697s wall clock time, 143.6G memory peak.' in x['MESSAGE'] for x in pre['manager_events'])
 bank=bound(src['cold_bank']);cold=bank['result']['checkpoint'];warm=src['cursor_policy']['historical_warm_reference']
 assert cold==src['checkpoint_chain'][0] and bank['result']['comparison']['consensus_match'] is True
 assert cold['next_write_version']-warm['next_write_version']==4557591
 target=Path(src['target_snapshot']['row']['metadata']['name']).name.split('-')[2].split('.')[0]
 last=src['finalized_edges'][str(LAST)]['blockhash']
 continuity=dict(schema='foundation-epoch266-115167580-retained-bootstrap-continuity-v1',source=SOURCE,inputs=src['bootstrap_custody'],bank_restore_drain=src['cold_bank'],
  predecessor=dict(terminal=closed['terminal'],poh=closed['drain'],completion=closed['completion'],manifest=closed['manifest']),
  bootstrap_checkpoint=warm,worker_restored_checkpoint=cold,bootstrap_consensus_match=True,predecessor_raw_next_write_version=warm['next_write_version'],successor_raw_first_write_version=cold['next_write_version'],raw_cursor_difference=4557591,
  historical_delta_may_be_applied=False,strict_overlap_positions=27990,strict_overlap_verified=False,overlap_checkpoint=src['checkpoint_chain'][-1],coldest_intermediate_checkpoint=src['checkpoint_chain'][1],oldest_intermediate_checkpoint=src['checkpoint_chain'][2],older_intermediate_checkpoint=src['checkpoint_chain'][3],intermediate_checkpoint=src['checkpoint_chain'][4],checkpoint_chain=src['checkpoint_chain'],raw_overlap_range=[188195934302,188292340613],first_slot=FIRST,last_slot=LAST,
  positions=33847,blocks=27600,terminal_accounts_hash=target,terminal_blockhash=last,workerless_fixture=NEG,positive_worker_eof_fixture=POS,replay_admitted=False,publication_authorized=False)
 extent=dict(schema='foundation-epoch266-115167580-retained-recorded-extent-v1',recorded_start_slot=FIRST,recorded_end_slot=LAST,recorded_positions=33847,recorded_poh_blocks=27600,warmup_blocks=0,warmup_positions=0,source=SOURCE,publication_authorized=False)
 p=copy.deepcopy(prior)
 for k in ['environment','argv','archive']:
  p[k]=json.loads(json.dumps(p[k]).replace(prior['run_root'],str(ROOT)).replace('--qualification-end-slot=115161723','--qualification-end-slot=115167580').replace('epoch-266-slots-115133734-115161723.jet','epoch-266-slots-115133734-115167580.jet'))
 p.update(schema='foundation-epoch266-115167580-retained-disk-runtime-profile-v1',state=str(STATE),run_root=str(ROOT),unit=UNIT,guard_unit=GUARD,guard_timer=GUARD+'.timer',terminal_unit=TERMINAL,last_slot=LAST,slots=[FIRST,LAST],source=SOURCE,prepared_source=SOURCE,source_acceptance=ACCEPTANCE,previous_profile=PRIOR,
  predecessor_terminal=closed['terminal'],predecessor_poh_drain=closed['drain'],predecessor_completion=closed['completion'],continuity=runtime('bootstrap-continuity.json',continuity),extent=runtime('recorded-extent.json',extent),
  bootstrap_bank_witness=src['cold_bank'],restored_bank_reference=cold,strict_overlap_reference=src['checkpoint_chain'][-1],coldest_intermediate_checkpoint=src['checkpoint_chain'][1],oldest_intermediate_checkpoint=src['checkpoint_chain'][2],older_intermediate_checkpoint=src['checkpoint_chain'][3],intermediate_checkpoint=src['checkpoint_chain'][4],checkpoint_chain=src['checkpoint_chain'],raw_overlap_range=[188195934302,188292340613],strict_overlap_positions=27990,strict_overlap_blocks=22400,strict_overlap_skips=5590,strict_overlap_last_slot=115161723,
  checkpoint_names=ns['checkpoint_names'],expected_terminal_blockhash=last,expected_terminal_accounts_hash=target,expected_positions=33847,expected_recorded_positions=33847,expected_blocks=27600,expected_poh_blocks=27600,expected_recorded_poh_blocks=27600,
  producer_ram_bytes=RAM,filesystem_guard_sampling_allowance_bytes=SAMPLING,disk_bytes_whole_tree=TREE,placement_home_bytes=HOME,readonly_bindings=ns['readonly_bindings']+[ns['worker_binding']],qualified_mount_helper=negative['mount_helper'],qualified_mount_proof=negative['remount_proof'],guard_fixture=NEG,exact_disk_namespace_fixture=NEG,fixture_pid1_drain=NEG,namespace_fixture=NEG,positive_worker_eof_fixture=POS,
  guarded_budget=runtime('budget-evidence.json',json.loads((HERE/'budget-evidence.json').read_bytes())),production_admitted=False,publication_authorized=False)
 p['argv']=[('--epoch-hashes='+ns['checkpoint_names']['path']) if a.startswith('--epoch-hashes=') else a for a in p['argv']]
 p['properties']['MemoryMax']=str(RAM);p['placement_proposal'].update(disk_bytes_whole_tree=TREE,producer_ram_bytes=RAM,guard_sampling_allowance_bytes=SAMPLING)
 p['worker_execution_route']=dict(prior['worker_execution_route'],probe_directory=str(ROOT/'scratch/worker-execution-proof'),probe_helper=ref(STATE/'assets/worker_exec_probe.py',(HERE/'worker_exec_probe.py').read_bytes()))
 assert p['argv']==ns['argv']
 # The fixture used one thread. Reproduce the six-core predecessor policy exactly.
 params=('JETSTREAMER_REPLAY_THREADS','RAYON_NUM_THREADS','SOLANA_RAYON_THREADS','TOKIO_WORKER_THREADS','JETSTREAMER_HISTORICAL_POH_THREADS')
 assert all(p['environment'][k]=='6' and ns['environment'][k]=='1' for k in params)
 assert ns['environment']==dict(p['environment'],**{k:'1' for k in params},HOME=str(ROOT/'scratch'),PATH='/usr/bin:/bin')
 assert ns['checkpoint_names']['sha256']==src['checkpoint_names']['sha256']==sha((HERE/'epoch-hashes.txt').read_bytes())
 assert p['node']['sha256']==ns['node']['sha256'] and p['worker']['sha256']==ns['worker']['sha256']
 assert p['worker_execution_route']==dict(ns['worker_execution_route'],probe_helper=p['worker_execution_route']['probe_helper'])
 runpy.run_path(str(HERE/'worker_exec_probe.py'))['policy'](p)
 preflight=dict(schema='foundation-epoch266-115167580-retained-disk-preflight-v1',profile=runtime('profile.json',p),first_slot=FIRST,last_slot=LAST,bootstrapped_from=src['bootstrap_custody'],restored_bank=src['cold_bank'],exact_disk_namespace_fixture=NEG,guard_fixture=NEG,positive_worker_eof_fixture=POS,qualified_namespace_stdout=negative['stdout'],kernel_worker_execve_errno='EACCES',source_revision=p['source_revision'],compiled_source=p['compiled_source'],source_acceptance=ACCEPTANCE,predecessor_terminal=closed['terminal'],predecessor_poh_drain=closed['drain'],fixture_inputs=[dict(destination=r['destination'],identity={k:r[k] for k in ('device','inode','size','ctime_ns','mtime_ns')}) for r in p['readonly_bindings']],native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False)
 return {k:encode(v) for k,v in {'bootstrap-continuity.json':continuity,'profile.json':p,'preflight.json':preflight,'recorded-extent.json':extent,'budget-evidence.json':json.loads((HERE/'budget-evidence.json').read_bytes())}.items()}

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stage',type=Path,required=True);a=parser.parse_args();assert os.geteuid()==0
 docs=render();expected=json.loads((HERE/'profile-digests.json').read_bytes());assert {k:sha(v) for k,v in docs.items()}==expected
 assert a.stage.is_absolute() and a.stage.resolve()==a.stage and not a.stage.exists();a.stage.mkdir(mode=0o700)
 for name,data in docs.items():
  with (a.stage/name).open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
 print(json.dumps(dict(stage=str(a.stage),files=expected,sealed=False,production_admitted=False,publication_authorized=False)))
if __name__=='__main__':main()
