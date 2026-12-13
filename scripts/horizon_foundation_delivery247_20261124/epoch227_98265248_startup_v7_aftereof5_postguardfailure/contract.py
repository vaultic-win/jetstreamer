"""Separate inert split-storage qualification after both genuine V2 namespace fixtures."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess
HERE=Path(__file__).resolve().parent
BASE=Path('/var/lib/jetstreamer')
SOURCE=Path('scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_startup_v7_aftereof5_postguardfailure')
TOOLS=BASE/'horizon227-checkpoint-98265248-retained-fixture-tools-v7-eof5-postguardfailure'
NSKIT=BASE/'horizon227-98265248-retained-workerless-dec13-v4'
NS=BASE/'horizon227-98265248-retained-worker-eof-tools-dec13-v5-after212v2' if HERE==TOOLS else HERE.parent/'epoch227_98265248_eof_v5_after212v2'
N=runpy.run_path(str(NS/'handoff.py'))
EOFCODE=N['R']['CODE']
S,C,L=N['S'],N['C'],N['S']['lineage']
A=runpy.run_path(str(HERE/'alias_v7.py'))['alias'](S['alias'])
ROOT,VISIBLE=A['HOST'],A['VISIBLE']
EOF_UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service'
EOF_ROOT=C['HOST']
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
FIXTURE=BASE/'horizon227-checkpoint-98265248-retained-startup-fixture-v7'
STATE=BASE/'horizon227-checkpoint-98265248-retained-production-v7'
NEGATIVE=NSKIT/'verified-drain.json'
PREREQ_PATH=Path('/home/ubuntu/.jetstreamer-private/227-retained-98265248-receipts-v4-eof5-after212v2/startup-prerequisites.json')
def qualified_guard():return runpy.run_path(str(HERE/'guard_binding.py'))['qualified'](C['bound'],C['ref'])
def guard_seal():return runpy.run_path(str(HERE/'guard_deployment.py'))['qualified'](acceptance(),bound,ref)
def guard():return qualified_guard()['guard']
def acceptance():return qualified_guard()['acceptance']
INERT=C['pin'](BASE/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/inert',
 'f19e100f406dfa3a0b03bb0c0b8b01c46ba9a71fc94c552818e0fb8305b24df9')
SOURCE_SHA='8ba42d6cf5c9ab78ba0bfd15e91f9e85c60aca95ef1e8166fdfa0283664f308e'
SEALER=BASE/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
pin,ref,bound,sha=(C[k] for k in ('pin','ref','bound','sha'))
M=runpy.run_path(str(HERE/'capacity.py'))
BUDGET=json.loads((HERE/'candidate-envelope.json').read_bytes())
INITIAL=['scratch','output','ledger/compact-indexes/226','ledger/compact-indexes/227']
IMMUTABLE=('contract.py','startup-controller.py','fixture_support.py','epoch227_checkpoint_startup.py',
 'epoch227_split_startup.py','source-preparation.json','prepare_startup.py','capacity.py','predecessor.py','candidate-envelope.json','publication.py','alias_v7.py','failed_v4.py','failed_v5.py','failed_v6.py','guard_binding.py','guard_deployment.py','startup_cleanup.py','scratch_bootstrap.py','eof_after_failure.py')
# Admission helpers have an independent literal source mapping in publication.py.
GUARD_FILES={}
ADMISSION_FILES=('joint.py','source_gate.py','transition.py','transition_runner.py','dispatch.py','pricing.py','fit.py','account_controller.py',
 'incident.py','source_proof.py','epoch227.py','qualified_release.py','staged253.py','active212.py','retry_transition.py','retry_source_gate.py','retry_dispatch.py','retry_account_controller.py','retry_account_controller_v1.py','post264.py','current266.py','current266_gate.py')


def encode(body):return (json.dumps(body,sort_keys=True,indent=2)+'\n').encode()
def save(path,raw):
 with Path(path).open('xb') as f:
  os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
 fd=os.open(Path(path).parent,os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
 return ref(path)
def git(root,*args):
 return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(root),'-C',str(root),*args])
def stamp(path):
 path=Path(path);s=path.lstat()
 assert path.resolve()==path and stat.S_ISREG(s.st_mode)
 return [s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns]
def prerequisite_ref(digest=None):
 if digest is not None:return pin(PREREQ_PATH,digest)
 r=bound(ref(TOOLS/'prerequisite-binding.json'))
 assert set(r)=={'path','sha256'} and Path(r['path'])==PREREQ_PATH
 return r

def namespace_recheck(digest=None):
 p=bound(prerequisite_ref(digest))
 for name in N['R']['FILES']:
  assert ref(EOFCODE/name)['sha256']==sha((NS/name).read_bytes())
 deployed=runpy.run_path(str(EOFCODE/'handoff.py'))
 after=runpy.run_path(str(HERE/'eof_after_failure.py'))
 failed=runpy.run_path(str(HERE/'failed_v4.py'))
 assert p==after['recheck'](deployed,failed,p['source_controls']['sha256'],p['namespace_preflight']['sha256'],p['copied_worker_eof_drain']['sha256'])
 runpy.run_path(str(HERE/'failed_v5.py'))['retained_root'](bound,ref)
 runpy.run_path(str(HERE/'failed_v6.py'))['retained_root'](bound,ref)
 return p

def namespace_fields(p,source,scope,positive,observed,positive_scope):
 assert p['schema']=='foundation-epoch227-98265248-guarded-startup-inputs-v4'
 assert p['unit']==EOF_UNIT and p['run_root']==str(EOF_ROOT) and p['visible_root']==str(VISIBLE)
 evidence=positive['evidence']
 assert evidence['alias']==p['namespace_alias'] and evidence['denial']==p['namespace_preflight']
 assert evidence['denial_scope']==p['namespace_scope']
 N['check_receipt'](positive,evidence,positive_scope['profile'],positive_scope,observed)
 assert p==N['startup_inputs'](source,scope,evidence,p['copied_worker_eof_drain'],positive)
 assert p['guard_qualification']==L['guard'](bound)
 assert p['guard_qualification_pending'] is False
 assert p['guarded_startup_pending'] is p['control_enrollment_pending'] is p['resource_envelope_pending'] is True
 for k in ('production_authorized','launch_admitted','replay_admitted','publication_authorized','strict_overlap_verified','bank_witness','translation_authorized'):
  assert p[k] is False
 return p

def metadata(digest=None):
 runpy.run_path(str(HERE/'failed_v5.py'))['evidence'](bound)
 runpy.run_path(str(HERE/'failed_v6.py'))['evidence'](bound)
 runpy.run_path(str(HERE/'failed_v4.py'))['evidence'](bound)
 p=bound(prerequisite_ref(digest));source=bound(p['source_controls']);scope=bound(p['namespace_scope'])
 positive=bound(p['copied_worker_eof_drain']);observed=S['stream'](positive['stdout'],C['EOF'])
 positive_scope=bound(positive['fixture_scope'])
 namespace_fields(p,source,scope,positive,observed,positive_scope)
 assert S['lineage']['preserved'](source,scope,bound)
 assert source['namespace_source_files']==S['published'](source['revision'],S['root_gate']()['origin'](),S['root_gate'](),NSKIT)
 packet=bound(p['source']);assert p['source']['sha256']==SOURCE_SHA==sha((HERE/'source-preparation.json').read_bytes())
 prior=bound(packet['predecessor']);old=bound(BUDGET['basis_evidence']['previous_profile'])
 assert bound(prior['launch'])['profile']==BUDGET['basis_evidence']['previous_profile']
 check=runpy.run_path(str(HERE/'predecessor.py'))['predecessor']
 check(p,prior,old,*(bound(prior[k]) for k in ('full','full_drain','strict','strict_drain','strict_result','collector_closure')))
 return p,prior,old

def accepted_inputs(guard_sha,digest=None):
 assert guard_sha==acceptance()['sha256']
 p,prior,old=metadata(digest)
 assert L['guard'](bound)==p['guard_qualification']
 for r in (p['node'],p['worker'],guard(),INERT,p['checkpoint_names'],p['predecessor_manifest'],old['genesis']):assert ref(r['path'])==r
 for row in p['inputs']:assert stamp(row['source'])==row['stamp']
 return p,prior,old,acceptance(),guard()

def profile_draft(p,prior,old,ref_a,guard,prereq=None):
 assert ref_a==acceptance() and guard==qualified_guard()['guard']
 keys=('unit','run_root','visible_root','epoch','node','worker','argv','environment','namespace_preflight','namespace_scope',
 'namespace_alias','retained_failure','retained_bootstrap_failure','retained_eof_failure','eof_retry','guard_qualification','copied_worker_eof_drain','worker_copy_proof','worker_acceptance','parent_drain',
 'bootstrap_slot','first_replay_slot','first_archive_slot','terminal_slot','output_positions','finalized_blocks','skips',
 'checkpoint_names','predecessor_manifest','producer_cpus','guard_cpus','controller_cpus','inputs','semantic_contract','required_strict_overlap','previous_recovery')
 return dict({k:p[k] for k in keys if k not in ('unit','run_root')},unit=UNIT,run_root=str(ROOT),
  schema='foundation-epoch227-checkpoint-98265248-prepared-profile-v7',prerequisites=prereq or prerequisite_ref(),
  alias_generation=dict(source_unit=EOF_UNIT,source_host=str(EOF_ROOT),unit=UNIT,host=str(ROOT),visible=str(VISIBLE),
   preserved_eof_prerequisites=prereq or prerequisite_ref(),failed_inert=runpy.run_path(str(HERE/'failed_v4.py'))['FAILURE'],failed_scratch_inert=runpy.run_path(str(HERE/'failed_v5.py'))['FAILURE'],failed_guard_inert=runpy.run_path(str(HERE/'failed_v6.py'))['FAILURE'],
   readonly_backing=True,noexec_backing=True,writable_view_count=1,undeclared_writable_views_allowed=False),
  source=pin(TOOLS/'source-preparation.json',SOURCE_SHA),guard_acceptance=ref_a,guard=guard,runtime_guard_qualification=qualified_guard(),guard_deployment=guard_seal(),
  scratch_bootstrap=pin(TOOLS/'scratch_bootstrap.py',sha((HERE/'scratch_bootstrap.py').read_bytes())),
  bootstrap=old['bootstrap'],bootstrap_stamp=p['inputs'][1]['stamp'],genesis=old['genesis'],bootstrap_footprint=old['bootstrap_footprint'],
  predecessor_profile=BUDGET['basis_evidence']['previous_profile'],predecessor_launch=prior['launch'],predecessor_terminal=prior['terminal'],
  predecessor_verification=prior['full'],predecessor_poh_drain=prior['full_drain'],predecessor_strict_overlap=prior['strict_result'],
  predecessor_strict_recovery=prior['strict'],predecessor_strict_drain=prior['strict_drain'],predecessor_strict_original_failure=prior['original_failure'],
  predecessor_strict_collector=prior['collector_closure'],tmpfs_bytes=BUDGET['scratch_bytes'],archive_output_cap_bytes=BUDGET['archive_cap_bytes'],
  maximum_root_physical_bytes=BUDGET['home_cap_bytes'],producer_memory_bytes=BUDGET['producer_memory_bytes'],guard_memory_bytes=BUDGET['guard_memory_bytes'],
  controller_memory_bytes=BUDGET['controller_memory_bytes'],excluded_siblings=p['excluded_siblings'],producer_uid_capability_verified=True,
  copied_worker_eof_qualified=True,strict_overlap_verified=False,translation_authorized=False,bank_witness=False,
  resource_envelope_pending=True,control_enrollment_pending=True,production_authorized=False,publication_authorized=False,launch_admitted=False)

def backing_target(target):
 target=Path(target)
 assert target.is_absolute() and '..' not in target.parts
 if target.is_relative_to(VISIBLE/'ledger'):return ROOT/target.relative_to(VISIBLE)
 assert target in {Path(C['BOOTSTRAP']['path']),Path(C['TEMPLATE']['checkpoint_names']['path']),Path(C['TEMPLATE']['predecessor_segment']['path'])}
 return target

def baseline():return A['baseline']()
def capture_alias(proc,layout):
 observed=A['snapshot'](layout['alias_anchor'],int(proc.name),layout['inputs'])
 save(FIXTURE/'private-alias-observation.json',encode(observed))
 return observed
def private_alias(proc,layout,observed):
 assert observed['producer_pid']==int(proc.name)
 proof=A['validate'](layout['alias_anchor'],observed)
 assert A['check_original']()==layout['alias_anchor']['original_host']
 return proof

def closed(unit,iid,cursor,boot):return S['closed'](unit,iid,cursor,boot)
def SOURCE_CHECKOUT():return Path(bound(ref(TOOLS/'source-publication.json'))['checkout'])
def published(source):
 p=runpy.run_path(str(HERE/'publication.py'))
 return p['check'](source)
