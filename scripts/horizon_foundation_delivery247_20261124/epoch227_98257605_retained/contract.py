"""Exact accepted inputs for the retained 227 guarded startup fixture."""
import hashlib,json,os,re,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/var/lib/jetstreamer')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1')
TOOLS=BASE/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
STATE=BASE/'horizon227-checkpoint-98257605-retained-production-v1'
FIXTURE=BASE/'horizon227-checkpoint-98257605-retained-startup-fixture-v1'
NAMESPACE={'path':str(BASE/'horizon227-98257605-retained-workerless-dec12-v1/verified-drain.json'),'sha256':'e809c24bdd651213cfb05171aebebe57fc374d54a19e26eb2a62f3411a8f8db7'}
GUARD_ACCEPTANCE={'path':str(BASE/'horizon227-checkpoint-98257605-retained-guard-build-dec12-v1/accepted-build.json'),'sha256':'e8a14737c16c497bfb6a3adaa3261326b7ace5943ae501ba22ee47b24c781787'}
GUARD={'path':str(BASE/'horizon227-checkpoint-98257605-retained-guard-build-dec12-v1/output/guard'),'sha256':'6266b63f12370a39e9586b98c0cad5e42f3f7e792ef16ee9a94b7be48c7446b1'}
NATIVE={'path':str(BASE/'horizon230-99689371-controls-dec12-v1-native/native-roster-release.json'),'sha256':'a7fc3f05bb94319be3ff577fbe59b81971214385c41837ae6bc109d9a4927407'}
FIT={'path':str(BASE/'horizon212-264-266-corrective-fleet-build-dec12-v1/admit.py'),'sha256':'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'}
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service'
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
 assert d['schema']=='foundation-227-98257605-retained-namespace-drain-v1' and d['scope']['sha256']=='773a3db6cd6402c77f05854fb6eb59d1749b2d88f39def53e83a96c0db1ab91a'
 assert d['invocation']=='839dabc06b8242748921c4cad2e54899' and d['pid1_success_cursor']
 assert d['producer_drained'] is d['guard_drained'] is d['bootstrap_copy_completed_before_denial'] is True
 assert d['kernel_worker_execve_errno']=='EACCES' and d['worker_started'] is d['bank_witness'] is d['production_admitted'] is d['publication_authorized'] is False
 assert d['node']==s['node'] and d['worker']==s['worker']
 assert d['node']['sha256']=='6b0b6c78f1634da694f3ebc17d6ddfded64a35bd311a504a1e51f779fb57841c'
 assert d['worker']['sha256']=='141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81'
 assert s['schema']=='foundation-227-98257605-retained-workerless-scope-v1'
 cap=s['expected_capability'];assert cap['terminal_slot']==98257605 and cap['worker_path']==d['worker']['path'] and cap['worker_sha256']==d['worker']['sha256']
 assert s['argv']==[s['node']['path'],*cap['argv']]
 assert cap['worker_started'] is cap['publication_authorized'] is False
 assert [r['kind'] for r in s['bindings']]==['genesis','bootstrap','checkpoint_names','index','index','index','predecessor_manifest']
 source=json.loads((HERE/'source-preparation.json').read_bytes());assert ref(HERE/'source-preparation.json')['sha256']=='d899b6d8966584e23f2bfc3df03dd8c422b05a627c56bfbe9d4d18aab4745d49'
 assert s['semantic_contract']=={k:source[k] for k in ('range','required_strict_overlap','cursor_lineage','observed_retained_checkpoints')}
 assert (source['range']['positions'],source['range']['blocks'],source['range']['skips'])==(40250,37800,2450)
 assert (source['required_strict_overlap']['positions'],source['required_strict_overlap']['blocks'],source['required_strict_overlap']['skips'])==(32214,30300,1914)
 assert source['cursor_lineage']['difference_is_normalization_authority'] is source['required_strict_overlap']['normalization_authorized'] is False
 assert all(set(v)==CHECKPOINT_FIELDS for v in source['observed_retained_checkpoints'].values())
 assert cap['overlap_checkpoint']==source['observed_retained_checkpoints']['98249569']
 return source

def accepted_inputs():
 d=bound(NAMESPACE);s=bound(d['scope']);source=namespace_fields(d,s)
 a=bound(GUARD_ACCEPTANCE);assert a['guard']==GUARD and a['tests_passed'] is a['cgroup_drained'] is True
 assert re.fullmatch('[0-9a-f]{32}',a['inv'])
 b=bound(a['build']);assert b['guard']==GUARD and b['invocation_id']==a['inv'] and b['selected_tests']==a['selected_tests']
 drain=bound(a['verified_drain']);assert drain['invocation_id']==a['inv'] and drain['cgroup_gone'] is True and drain['pid1_success']==a['pid1_success_cursor']
 assert drain['manager']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
 for selector in ['split227::tests::epoch227_98249569_retained_checkpoint_uses_its_exact_mount_and_ceiling','split227::tests::epoch227_98257605_retained_checkpoint_uses_its_exact_mount_and_ceiling','split227::tests::epoch227_98257605_rejects_foreign_identity_storage_and_startup_bindings']:
  item=next(x for x in a['selected_tests'] if x['argv'][1]==selector);assert 'test '+selector+' ... ok' in item['output']
 for r in [GUARD,d['node'],d['worker'],FIT]:assert ref(r['path'])==r
 for r in s['bindings']:
  assert stamp(r['path'])==[r['device'],r['inode'],r['size'],r['ctime_ns'],r['mtime_ns']]
  if r['kind'] in ('genesis','checkpoint_names','predecessor_manifest'):assert ref(r['path'])['sha256']==r['sha256']
 return d,s,source

def profile_draft(d,s,source):
 inputs=[dict(source=r['path'],target=r['destination'],stamp=[r['device'],r['inode'],r['size'],r['ctime_ns'],r['mtime_ns']]) for r in s['bindings']]
 evidence=source['evidence'];cap=s['expected_capability']
 return dict(schema='foundation-epoch227-checkpoint-98257605-prepared-profile-v1',unit=UNIT,run_root=str(ROOT),epoch=227,
  node=d['node'],worker=d['worker'],argv=s['argv'],source=dict(path=str(TOOLS/'source-preparation.json'),sha256=ref(HERE/'source-preparation.json')['sha256']),
  namespace_preflight=NAMESPACE,namespace_scope=d['scope'],guard_acceptance=GUARD_ACCEPTANCE,bootstrap=source['retained_bootstrap'],bootstrap_stamp=inputs[1]['stamp'],
  genesis=dict(path=s['bindings'][0]['path'],sha256=s['bindings'][0]['sha256']),bootstrap_footprint=dict(path=str(BASE/'horizon227-98217355-successor-bootstrap-inspect-v1/footprint.json'),sha256='04898a1f2a6eb1b0b55861c435ea89a7b1fdd46a9cd8f36ab4b170a04bb1c40e'),
  checkpoint_names=s['checkpoint_names'],predecessor_manifest=s['predecessor_segment'],predecessor_profile=evidence['predecessor_profile'],predecessor_launch=evidence['predecessor_launch'],
  predecessor_verification=evidence['predecessor_full_poh_completion'],predecessor_poh_drain=evidence['predecessor_full_poh_drain'],predecessor_strict_overlap=evidence['earlier_strict24300_result'],
  bootstrap_slot=98217355,first_replay_slot=98217356,first_archive_slot=98217356,terminal_slot=98257605,output_positions=40250,finalized_blocks=37800,skips=2450,
  tmpfs_bytes=128<<30,archive_output_cap_bytes=16<<30,maximum_root_physical_bytes=(16<<30)+(80<<20),producer_memory_bytes=176<<30,guard_memory_bytes=1<<30,controller_memory_bytes=512<<20,
  producer_cpus=[16,17,18,19,28,29,30,31],guard_cpus=[26],controller_cpus=[27],inputs=inputs,semantic_contract=s['semantic_contract'],producer_uid_capability_verified=True,
  production_authorized=False,publication_authorized=False,launch_admitted=False)
