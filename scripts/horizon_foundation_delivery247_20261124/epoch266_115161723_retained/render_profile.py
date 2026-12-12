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
STATE=V/'horizon266-115161723-retained-disk-dec12-v1'
OLD=V/'horizon266-115155416-retained-disk-dec12-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-266-115161723-retained-v2')
FIRST,LAST=115133734,115161723
UNIT='horizon-qualify-266-115161723-retained-disk-v1.service'
GUARD='horizon-266-115161723-retained-disk-protective-v1'
TERMINAL='epoch266-115161723-retained-disk-terminal-v1.service'
SOURCE=dict(path=str(V/'horizon266-115161723-retained-source-build-dec12-v1/output/source-candidate.json'),sha256='9590d1d308d75c7eeec5fcfaf76ac7ccb6eeb14901be16dd997452845f9cbc58')
ACCEPTANCE=dict(path=str(V/'horizon266-115161723-retained-source-build-dec12-v1/accepted-build.json'),sha256='0dfbb8b93ddcb9cdab7ea10e1aba66f10129f31bf97cc5f6bd69e44516c504b8')
NEG=dict(path=str(V/'horizon266-115161723-retained-workerless-dec12-v2/verified-drain.json'),sha256='77b742ce93b4378e193c940eafa7b15dac49fc3801929687f0854d6edb86940d')
POS=dict(path=str(V/'horizon266-115161723-retained-worker-eof-dec12-v2/verified-drain.json'),sha256='cbd87b12450267a985a7c4fd5f701d42b03515e2e2975dc67a8728108d3efd7b')
PRIOR=dict(path=str(OLD/'profile.json'),sha256='1d037258af4ca9e239d6c39acd6c9ed5c10ea4ef7c89aa39b408781e56eb44e2')
FIELDS=('slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version')
TREE=160<<30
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

def validate_fixtures(negative,positive,ns,output,source):
 assert negative['schema']=='foundation-266-115161723-workerless-namespace-drain-v2'
 assert positive['schema']=='foundation-266-115161723-eof-namespace-drain-v2'
 assert negative['fixture_drained'] is positive['fixture_drained'] is True
 assert negative['namespace_preflight_passed'] is positive['namespace_preflight_passed'] is True
 assert negative['privileges_dropped'] is positive['privileges_dropped'] is True
 assert negative['worker_started'] is False and negative['copied_worker_eof_qualified'] is False
 assert positive['worker_started'] is True and positive['copied_worker_eof_qualified'] is True
 assert positive['negative_fixture']==NEG
 for row in (negative,positive):
  assert row['source_acceptance']==ACCEPTANCE and row['source_candidate']==SOURCE
  assert row['production_admitted'] is row['publication_authorized'] is False
  assert row['mount_helper']['sha256']=='7b66d0462130eeba1b1b0f2109a28629d77a59ce73764f1da95bca6ffa05ab35'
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
  assert scope['profile']['checkpoint_chain']==source['checkpoint_chain']
 assert output['kernel_worker_execve_errno']=='EACCES' and output['worker_exec_mount_noexec'] is True
 assert ns['run_root']==str(ROOT) and (ns['first_slot'],ns['last_slot'])==(FIRST,LAST)
 assert ns['source']==SOURCE and ns['source_acceptance']==ACCEPTANCE
 assert ns['checkpoint_chain']==source['checkpoint_chain']
 assert len(source['checkpoint_chain'])==5 and [r['slot'] for r in source['checkpoint_chain']]==[115133733,115139016,115143762,115150480,115155416]
 assert all(set(row)==set(FIELDS) for row in source['checkpoint_chain'])
 assert source['checkpoint_chain'][0]==source['cursor_policy']['cold'] and source['checkpoint_chain'][-1]==source['cursor_policy']['seam']
 assert source['cursor_policy']['normalize'] is source['cursor_policy']['historical_delta_may_be_applied'] is False
 assert source['overlap']['positions']==21683 and source['positions']==27990 and source['blocks']==22400 and source['skips']==5590
 assert source['checkpoint_chain'][0]['next_write_version']==188195934302 and source['checkpoint_chain'][-1]['next_write_version']==188269652132

def render():
 assert __debug__
 prior=bound(PRIOR);src=bound(SOURCE);acceptance=bound(ACCEPTANCE)
 negative,positive=bound(NEG),bound(POS)
 ns=bound(negative['fixture_scope'])['profile'];output=bound(negative['stdout'])
 validate_fixtures(negative,positive,ns,output,src)
 assert acceptance['source_revision']==acceptance['build_checkout_revision']=='b2353ceadf0cd73526db8d8ccde0f33674b5a64b'
 assert acceptance['tests_passed'] and acceptance['actual_source_validation_succeeded'] and acceptance['cgroup_drained']
 assert acceptance['proposal']==SOURCE and acceptance['publication_authorized'] is False
 closed=src['closed_predecessor'];pre=bound(closed['terminal']);done=bound(closed['completion']);drain=bound(closed['drain'])
 assert pre['state']=='checkpoint-verified' and pre['producer_drained'] and pre['guard_drained']
 assert done['full_poh_verified'] and done['strict_overlap_verified'] and done['terminal']==closed['terminal']
 assert (done['positions'],done['blocks'],done['skipped_slots'])==(21683,17200,4483)
 assert done['full_poh']==closed['full_poh'] and done['strict_overlap']==closed['strict_overlap'] and drain['completion']==closed['completion']
 assert pre['private_output']['terminal_checkpoint']==src['checkpoint_chain'][-1]
 bank=bound(src['cold_bank']);cold=bank['result']['checkpoint'];warm=src['cursor_policy']['historical_warm_reference']
 assert cold==src['checkpoint_chain'][0] and bank['result']['comparison']['consensus_match'] is True
 assert cold['next_write_version']-warm['next_write_version']==4557591
 target=Path(src['target_snapshot']['row']['metadata']['name']).name.split('-')[2].split('.')[0]
 last=src['finalized_edges'][str(LAST)]['blockhash']
 continuity=dict(schema='foundation-epoch266-115161723-retained-bootstrap-continuity-v1',source=SOURCE,inputs=src['bootstrap_custody'],bank_restore_drain=src['cold_bank'],
  predecessor=dict(terminal=closed['terminal'],poh=closed['drain'],completion=closed['completion'],manifest=closed['manifest']),
  bootstrap_checkpoint=warm,worker_restored_checkpoint=cold,bootstrap_consensus_match=True,predecessor_raw_next_write_version=warm['next_write_version'],successor_raw_first_write_version=cold['next_write_version'],raw_cursor_difference=4557591,
  historical_delta_may_be_applied=False,strict_overlap_positions=21683,strict_overlap_verified=False,overlap_checkpoint=src['checkpoint_chain'][-1],oldest_intermediate_checkpoint=src['checkpoint_chain'][1],older_intermediate_checkpoint=src['checkpoint_chain'][2],intermediate_checkpoint=src['checkpoint_chain'][3],checkpoint_chain=src['checkpoint_chain'],raw_overlap_range=[188195934302,188269652132],first_slot=FIRST,last_slot=LAST,
  positions=27990,blocks=22400,terminal_accounts_hash=target,terminal_blockhash=last,workerless_fixture=NEG,positive_worker_eof_fixture=POS,replay_admitted=False,publication_authorized=False)
 extent=dict(schema='foundation-epoch266-115161723-retained-recorded-extent-v1',recorded_start_slot=FIRST,recorded_end_slot=LAST,recorded_positions=27990,recorded_poh_blocks=22400,warmup_blocks=0,warmup_positions=0,source=SOURCE,publication_authorized=False)
 p=copy.deepcopy(prior)
 for k in ['environment','argv','archive']:
  p[k]=json.loads(json.dumps(p[k]).replace(prior['run_root'],str(ROOT)).replace('--qualification-end-slot=115155416','--qualification-end-slot=115161723').replace('epoch-266-slots-115133734-115155416.jet','epoch-266-slots-115133734-115161723.jet'))
 p.update(schema='foundation-epoch266-115161723-retained-disk-runtime-profile-v1',state=str(STATE),run_root=str(ROOT),unit=UNIT,guard_unit=GUARD,guard_timer=GUARD+'.timer',terminal_unit=TERMINAL,last_slot=LAST,slots=[FIRST,LAST],source=SOURCE,prepared_source=SOURCE,source_acceptance=ACCEPTANCE,previous_profile=PRIOR,
  predecessor_terminal=closed['terminal'],predecessor_poh_drain=closed['drain'],predecessor_completion=closed['completion'],continuity=runtime('bootstrap-continuity.json',continuity),extent=runtime('recorded-extent.json',extent),
  bootstrap_bank_witness=src['cold_bank'],restored_bank_reference=cold,strict_overlap_reference=src['checkpoint_chain'][-1],oldest_intermediate_checkpoint=src['checkpoint_chain'][1],older_intermediate_checkpoint=src['checkpoint_chain'][2],intermediate_checkpoint=src['checkpoint_chain'][3],checkpoint_chain=src['checkpoint_chain'],raw_overlap_range=[188195934302,188269652132],strict_overlap_positions=21683,strict_overlap_blocks=17200,strict_overlap_skips=4483,strict_overlap_last_slot=115155416,
  checkpoint_names=ns['checkpoint_names'],expected_terminal_blockhash=last,expected_terminal_accounts_hash=target,expected_positions=27990,expected_recorded_positions=27990,expected_blocks=22400,expected_poh_blocks=22400,expected_recorded_poh_blocks=22400,
  producer_ram_bytes=RAM,filesystem_guard_sampling_allowance_bytes=SAMPLING,disk_bytes_whole_tree=TREE,placement_home_bytes=HOME,readonly_bindings=ns['readonly_bindings']+[ns['worker_binding']],qualified_mount_helper=negative['mount_helper'],qualified_mount_proof=negative['remount_proof'],guard_fixture=NEG,exact_disk_namespace_fixture=NEG,fixture_pid1_drain=NEG,namespace_fixture=NEG,positive_worker_eof_fixture=POS,
  guarded_budget=runtime('budget-evidence.json',json.loads((HERE/'budget-evidence.json').read_bytes())),production_admitted=False,publication_authorized=False)
 p['argv']=[('--epoch-hashes='+ns['checkpoint_names']['path']) if a.startswith('--epoch-hashes=') else a for a in p['argv']]
 p['properties']['MemoryMax']=str(RAM);p['placement_proposal'].update(disk_bytes_whole_tree=TREE,producer_ram_bytes=RAM,guard_sampling_allowance_bytes=SAMPLING)
 p['worker_execution_route']=dict(prior['worker_execution_route'],probe_directory=str(ROOT/'scratch/worker-execution-proof'),probe_helper=ref(STATE/'assets/worker_exec_probe.py',(HERE/'worker_exec_probe.py').read_bytes()))
 runpy.run_path(str(HERE/'worker_exec_probe.py'))['policy'](p)
 preflight=dict(schema='foundation-epoch266-115161723-retained-disk-preflight-v1',profile=runtime('profile.json',p),first_slot=FIRST,last_slot=LAST,bootstrapped_from=src['bootstrap_custody'],restored_bank=src['cold_bank'],exact_disk_namespace_fixture=NEG,guard_fixture=NEG,positive_worker_eof_fixture=POS,qualified_namespace_stdout=negative['stdout'],kernel_worker_execve_errno='EACCES',source_revision=p['source_revision'],compiled_source=p['compiled_source'],source_acceptance=ACCEPTANCE,predecessor_terminal=closed['terminal'],predecessor_poh_drain=closed['drain'],fixture_inputs=[dict(destination=r['destination'],identity={k:r[k] for k in ('device','inode','size','ctime_ns','mtime_ns')}) for r in p['readonly_bindings']],native_mount_and_cli_preflight_passed=True,worker_started=False,production_admitted=False,publication_authorized=False)
 return {k:encode(v) for k,v in {'bootstrap-continuity.json':continuity,'profile.json':p,'preflight.json':preflight,'recorded-extent.json':extent,'budget-evidence.json':json.loads((HERE/'budget-evidence.json').read_bytes())}.items()}

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stage',type=Path,required=True);a=parser.parse_args();assert os.geteuid()==0
 docs=render();expected=json.loads((HERE/'profile-digests.json').read_bytes());assert {k:sha(v) for k,v in docs.items()}==expected
 assert a.stage.is_absolute() and a.stage.resolve()==a.stage and not a.stage.exists();a.stage.mkdir(mode=0o700)
 for name,data in docs.items():
  with (a.stage/name).open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
 print(json.dumps(dict(stage=str(a.stage),files=expected,sealed=False,production_admitted=False,publication_authorized=False)))
if __name__=='__main__':main()
