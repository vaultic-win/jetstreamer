"""Exact accepted inputs for the retained 227 guarded startup fixture."""
import hashlib,json,os,re,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/var/lib/jetstreamer')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98249569-v1')
TOOLS=BASE/'horizon227-checkpoint-98249569-retained-fixture-tools-v1'
STATE=BASE/'horizon227-checkpoint-98249569-retained-production-v1'
FIXTURE=BASE/'horizon227-checkpoint-98249569-retained-startup-fixture-v1'
NAMESPACE={'path':str(BASE/'horizon227-98249569-retained-workerless-dec11-v2/verified-drain.json'),'sha256':'e29f929a19b0c7e8724839e67914fc0b41375c0389a22d50bbb4d51cff1e8ab7'}
GUARD_ACCEPTANCE={'path':str(BASE/'horizon227-checkpoint-98249569-retained-guard-build-dec11-v2/accepted-build.json'),'sha256':'7e210577cd12a762937039ca3c8a4915a28b4d97479b98d52a7b4b7b25453665'}
GUARD={'path':str(BASE/'horizon227-checkpoint-98249569-retained-guard-build-dec11-v2/output/guard'),'sha256':'49f0e24418a2da9663f721de5e3cee779dd10ea0daf1c32a5e3cbc1868266382'}
NATIVE={'path':str(BASE/'horizon212-91656907-retained-controls-native-build-dec11-v1/native-roster-release.json'),'sha256':'009ac42302cca23517a324c93da0d7524b4c8b4946f2fa230cd2127bd7d4a386'}
FIT={'path':str(BASE/'horizon227-98249569-parent-build-dec11-v2/controls/fit.py'),'sha256':'66f0a62c3313def70084243f61e61f14c4992291e48d97edaa3a31a714734b4e'}
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98249569-v1.service'
CHECKPOINT_FIELDS={'slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version'}

def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def bound(r):
 p=Path(r['path']);s=p.lstat();assert p.is_file() and p.resolve()==p and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1
 assert ref(p)==r
 return json.loads(p.read_bytes())
def stamp(p):
 s=Path(p).stat();return [s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns]

def namespace_fields(d,s):
 assert d['schema']=='foundation-227-98249569-retained-namespace-drain-v1' and d['scope']['sha256']=='c7f5cdddd4e549a3a91cff8107e0308f80f1fb5039934ed2cf007c8f8b6f23ed'
 assert d['invocation']=='8fd6da78672141909e86622883e32f0f' and d['pid1_success_cursor']
 assert d['producer_drained'] is d['guard_drained'] is d['bootstrap_copy_completed_before_denial'] is True
 assert d['kernel_worker_execve_errno']=='EACCES' and d['worker_started'] is d['bank_witness'] is d['production_admitted'] is d['publication_authorized'] is False
 assert d['node']==s['node'] and d['worker']==s['worker']
 assert d['node']['sha256']=='74e1f776264fcb0d08ffd928b44d14e1eb0c5c1d454fb097751093be3aba37e4'
 assert d['worker']['sha256']=='a546add6fc856fa1c5a17da4a58330c379833b2222327bb42fa3b3d7c6a675e7'
 assert s['schema']=='foundation-227-98249569-retained-workerless-scope-v1'
 cap=s['expected_capability'];assert cap['terminal_slot']==98249569 and cap['worker_path']==d['worker']['path'] and cap['worker_sha256']==d['worker']['sha256']
 assert s['argv']==[s['node']['path'],*cap['argv']]
 assert cap['worker_started'] is cap['publication_authorized'] is False
 assert [r['kind'] for r in s['bindings']]==['genesis','bootstrap','checkpoint_names','index','index','index','predecessor_manifest']
 source=json.loads((HERE/'source-preparation.json').read_bytes());assert ref(HERE/'source-preparation.json')['sha256']=='b81ac07c4dfe1f2821c5b392b618fbf43aaee452409a9778e643172f4b5d6b3d'
 assert s['semantic_contract']=={k:source[k] for k in ('range','required_strict_overlap','cursor_lineage','observed_retained_checkpoints')}
 assert (source['range']['positions'],source['range']['blocks'],source['range']['skips'])==(32214,30300,1914)
 assert (source['required_strict_overlap']['positions'],source['required_strict_overlap']['blocks'],source['required_strict_overlap']['skips'])==(24300,22800,1500)
 assert source['cursor_lineage']['difference_is_normalization_authority'] is source['required_strict_overlap']['normalization_authorized'] is False
 assert all(set(v)==CHECKPOINT_FIELDS for v in source['observed_retained_checkpoints'].values())
 assert cap['overlap_checkpoint']==source['observed_retained_checkpoints']['98241655']
 return source

def accepted_inputs():
 d=bound(NAMESPACE);s=bound(d['scope']);source=namespace_fields(d,s)
 a=bound(GUARD_ACCEPTANCE);assert a['guard']==GUARD and a['tests_passed'] is a['cgroup_drained'] is True
 assert re.fullmatch('[0-9a-f]{32}',a['inv'])
 b=bound(a['build']);assert b['guard']==GUARD and b['invocation_id']==a['inv'] and b['selected_tests']==a['selected_tests']
 drain=bound(a['verified_drain']);assert drain['invocation_id']==a['inv'] and drain['cgroup_gone'] is True and drain['pid1_success']==a['pid1_success_cursor']
 assert drain['manager']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
 for selector in ['split227::tests::epoch227_98241655_retained_checkpoint_uses_its_exact_mount_and_ceiling','split227::tests::epoch227_98249569_retained_checkpoint_uses_its_exact_mount_and_ceiling','split227::tests::epoch227_98249569_rejects_foreign_identity_storage_and_startup_bindings']:
  item=next(x for x in a['selected_tests'] if x['argv'][1]==selector);assert 'test '+selector+' ... ok' in item['output']
 for r in [GUARD,d['node'],d['worker'],FIT]:assert ref(r['path'])==r
 for r in s['bindings']:
  assert stamp(r['path'])==[r['device'],r['inode'],r['size'],r['ctime_ns'],r['mtime_ns']]
  if r['kind'] in ('genesis','checkpoint_names','predecessor_manifest'):assert ref(r['path'])['sha256']==r['sha256']
 return d,s,source

def profile_draft(d,s,source):
 inputs=[dict(source=r['path'],target=r['destination'],stamp=[r['device'],r['inode'],r['size'],r['ctime_ns'],r['mtime_ns']]) for r in s['bindings']]
 evidence=source['evidence'];cap=s['expected_capability']
 return dict(schema='foundation-epoch227-checkpoint-98249569-prepared-profile-v1',unit=UNIT,run_root=str(ROOT),epoch=227,
  node=d['node'],worker=d['worker'],argv=s['argv'],source=dict(path=str(TOOLS/'source-preparation.json'),sha256=ref(HERE/'source-preparation.json')['sha256']),
  namespace_preflight=NAMESPACE,namespace_scope=d['scope'],guard_acceptance=GUARD_ACCEPTANCE,bootstrap=source['retained_bootstrap'],bootstrap_stamp=inputs[1]['stamp'],
  genesis=dict(path=s['bindings'][0]['path'],sha256=s['bindings'][0]['sha256']),bootstrap_footprint=dict(path=str(BASE/'horizon227-98217355-successor-bootstrap-inspect-v1/footprint.json'),sha256='04898a1f2a6eb1b0b55861c435ea89a7b1fdd46a9cd8f36ab4b170a04bb1c40e'),
  checkpoint_names=s['checkpoint_names'],predecessor_manifest=s['predecessor_segment'],predecessor_profile=evidence['predecessor_profile'],predecessor_launch=evidence['predecessor_launch'],
  predecessor_verification=evidence['predecessor_full_poh_completion'],predecessor_poh_drain=evidence['predecessor_full_poh_drain'],predecessor_strict_overlap=evidence['earlier_strict15869_result'],
  bootstrap_slot=98217355,first_replay_slot=98217356,first_archive_slot=98217356,terminal_slot=98249569,output_positions=32214,finalized_blocks=30300,skips=1914,
  tmpfs_bytes=128<<30,archive_output_cap_bytes=16<<30,maximum_root_physical_bytes=(16<<30)+(80<<20),producer_memory_bytes=176<<30,guard_memory_bytes=1<<30,controller_memory_bytes=512<<20,
  producer_cpus=list(range(28,36)),guard_cpus=[36],controller_cpus=[37],inputs=inputs,semantic_contract=s['semantic_contract'],producer_uid_capability_verified=True,
  production_authorized=False,publication_authorized=False,launch_admitted=False)
