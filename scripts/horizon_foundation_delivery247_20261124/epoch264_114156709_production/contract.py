"""Metadata-only E264 production prerequisites and explicit resource selection."""
from pathlib import Path
import copy,hashlib,json,re,runpy,stat
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer');G=1<<30
NS=runpy.run_path(str(HERE.with_name('epoch264_114156709_namespace_v1')/'contract.py'))
STATE=V/'horizon264-114156709-retained-disk-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-v1')
VERIFY=V/'horizon264-114156709-retained-private-verification-v1'
UNIT='horizon-qualify-264-114156709-retained-disk-v1.service'
GUARD='horizon-264-114156709-retained-disk-protective-v1'
TERMINAL='epoch264-114156709-retained-disk-terminal-v1.service'
STARTUP='foundation264-114156709-retained-disk-startup-v1.scope'
BUDGET_SCHEMA='foundation-264-114156709-production-resource-selection-v1'
FIRST=114128537;LAST=114156709;SEAM=114149276
pin=NS['ref']
CANDIDATE=pin(NS['CLOSE']/'output/source-candidate.json','e95089e3bc8784c735ef8e7cbdbc09de5ad0a4caffe8a138214b046d2713548b')
ACCEPT=pin(NS['CLOSE']/'accepted-build.json','4ad4fe7b37deb0dd0c32c5bdd9d45ec6c34acd85e31b553f2f2dc84e38a2b734')
OLD_PROFILE=pin(V/'horizon264-114149276-retained-disk-v3/profile.json','c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8')
FIXTURES={phase:pin(NS['KITS'][phase]/'verified-drain.json',sha) for phase,sha in [('workerless','82a0b65402a20d2b774c87616b798de0b77c9f3962112a28904b130ba7533131'),('eof','b00bdf11a3820e39746a548ec7b78eb3bed2e4119a47b93933069346d655af75')]}
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def bound(ref):
 p=Path(ref['path']);s=p.lstat();assert p.resolve()==p and s.st_uid==0 and not s.st_mode&0o222 and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=16<<20
 b=p.read_bytes();assert sha(b)==ref['sha256']
 assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==tuple(getattr(p.lstat(),k) for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'))
 return json.loads(b)
def budget(value):
 assert value['schema']==BUDGET_SCHEMA and value['epoch']==264 and value['last_slot']==LAST
 for key in ('tree_gib','producer_ram_gib','runtime_seconds'):assert type(value[key]) is int
 assert value['tree_gib'] in (640,672,688,704) and value['producer_ram_gib'] in (144,160,176)
 assert value['runtime_seconds']==21600
 assert value['reclamation_credited_bytes']==0 and value['new_snapshot_transfer_bytes']==0
 assert value['existing_closed_tree_is_baseline'] is True and value['shared_inputs_counted_once'] is True
 assert value['reserved'] is value['admission_issued'] is value['publication_authorized'] is False
 assert value['final_closed_tree_measurement_available'] is False
 assert value['selection_reason'].strip() and value['forecast_uncertainty_acknowledged'] is True
 return dict(tree=value['tree_gib']*G,ram=value['producer_ram_gib']*G,sampling=10*G,evidence=128<<20,
  placement=value['tree_gib']*G+10*G+(128<<20),guard_ram=G,terminal_ram=2*G,controller_ram=512<<20,runtime=21600,
  cpus=list(range(28,34)),guard_cpu=34,terminal_cpu=35)
def inputs(read=bound):
 binding=dict(static_acceptance=NS['ACCEPT'],static_proposal=NS['PROPOSAL'],acceptance=ACCEPT,candidate=CANDIDATE)
 src=NS['source'](binding,read);old=read(OLD_PROFILE)
 assert src['full']==dict(positions=28173,blocks=26800,skips=1373,indexed_bytes=30951839983)
 assert src['new']==dict(positions=7433,blocks=7100,skips=333,indexed_bytes=8071111948)
 assert old['expected_cold_bootstrap']==src['cold'] and old['required_warm_seam']==src['intermediate']
 assert src['seam']['next_write_version']==183047151723 and src['cold']['next_write_version']==182944945730
 fixtures={}
 for phase,reference in FIXTURES.items():
  f=read(reference);scope=read(f['fixture_scope']);out=read(f['stdout']);profile=scope['profile']
  assert f['source_candidate']==CANDIDATE and f['source_acceptance']==ACCEPT
  assert f['fixture_drained'] is f['namespace_preflight_passed'] is f['privileges_dropped'] is True
  assert f['pid1_success_cursor'].startswith('s=') and f['production_admitted'] is f['publication_authorized'] is False
  assert f['parent']==src['node'] and f['worker']==src['worker']
  assert out['invocation']==f['producer']['InvocationID'] and out['scope']==f['fixture_scope']['sha256']
  assert profile['source']==CANDIDATE and profile['source_acceptance']==ACCEPT and profile['last_slot']==LAST
  assert profile['checkpoint_chain']==[src[k] for k in ('cold','older_intermediate','intermediate','seam')]
  assert out['privileges_dropped'] is True and f['guard_copy']['producer_invocation']==out['invocation']
  assert f['guard_copy']['original']==f['guard_sample'] and f['guard_copy']['original_directory_unchanged'] is True
  if phase=='workerless':
   assert f['negative_fixture'] is None and out['kernel_worker_execve_errno']=='EACCES' and out['worker_started'] is False
   assert out['worker_exec_mount_noexec'] is True and out['bound_worker_source_sha256']==src['worker']['sha256']
   assert 'snapshot verification: 5 snapshot hash(es)' in out['node_log'] and '4 post-bootstrap checkpoint(s)' in out['node_log']
  else:
   assert f['negative_fixture']==FIXTURES['workerless'] and scope['negative_fixture']==FIXTURES['workerless']
   assert f['copied_worker_eof_qualified'] is out['copied_worker_eof_qualified'] is True
   proof=out['worker_exec_proof'];assert proof['source_candidate']==CANDIDATE and proof['source_acceptance']==ACCEPT
   assert proof['stdin_bytes_sent']==proof['stdout_bytes']==proof['stderr_bytes']==proof['returncode']==0
   assert proof['initialize_request_sent'] is proof['replay_requested'] is proof['publication_authorized'] is False
   assert proof['child_reaped'] is True and proof['child_no_new_privileges']==1 and not any(proof['child_capabilities'].values())
   assert proof['copy']['sha256']==src['worker']['sha256'] and proof['source_mount_flags']==['ro','nosuid','nodev','noexec']
   assert 'noexec' not in proof['copy_mount_flags'] and proof['producer_mount_namespace']==proof['child_mount_namespace']
  fixtures[phase]=dict(reference=reference,drain=f,scope=scope,stdout=out)
 return src,old,fixtures
