"""Prepare an actual accepted helper's stdin and sealer metadata. Never execute it."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
KIT=Path('/var/lib/jetstreamer/horizon212-91656907-runtime-build-dec11-v5')
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation212-namespace-fitter-v5-dec11')
REV='00f716d37b6e07e3503cdb80b6a2180f22a0335c'
RUNNER=TREE/'scripts/horizon_foundation_delivery247_20261124/epoch212_91656907_retained_namespace.py'
RUNNER_SHA='447ab8743d31ad8ecc4856e055f15683eaaae4c6359e58cd4dd815bf1ef4a65e'
FIT=Path('/var/lib/jetstreamer/horizon212-91656907-runtime-build-dec11-v4/admit.py')
FIT_SHA='e94a342adf3164d22ddf34ea566397d588aaa10d7fd41f41e2884e51ad20ee6d'
PARENT=Path('/var/lib/jetstreamer/horizon212-91656907-parent-build-dec11-v1/verified-drain.json')
PARENT_SHA='b0d6c1466ea065f33e12ef7f9b06f09607cd483e597bad15de3a197cc4dda354'
def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def bound(r):
 p=Path(r['path']);s=p.stat();assert p.resolve()==p and s.st_nlink==1 and s.st_uid==0 and not s.st_mode&0o222 and s.st_size<=32<<20
 assert ref(p)==r;return json.loads(p.read_bytes())
def write(p,body):
 with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(body);f.flush();os.fsync(f.fileno())
 return ref(p)
def js(p,obj):return write(p,(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode())
def main():
 assert os.geteuid()==0 and len(sys.argv)==7,'ACCEPTED_PATH SHA NATIVE_RELEASE_PATH SHA FUTURE_HELPER_STAGE REQUEST_DIRECTORY'
 accepted=dict(path=sys.argv[1],sha256=sys.argv[2]);native=dict(path=sys.argv[3],sha256=sys.argv[4]);future=Path(sys.argv[5]);out=Path(sys.argv[6])
 assert accepted['path']==str(KIT/'accepted-build.json')
 a=bound(accepted);m=bound(ref(KIT/'sources.json'))
 assert a['cgroup_drained'] is True and a['tests_passed'] is True and a['normal_tests_passed']==10 and a['ignored_tests_passed']==2
 assert a['actual_retained_input_tests_passed'] is True and a['parent_or_worker_rebuilt'] is False and a['namespace_executed'] is False
 assert a['source_revision']==m['revision']==REV and a['source_manifest']==ref(KIT/'sources.json')
 assert a['source_inputs']==m['source_inputs'] and a['dependencies']==m['dependencies'] and a['commands']==m['commands']
 assert a['artifact']==ref(KIT/'output/runtime-consumer')
 assert a['pid1_success'].startswith('s=') and len(a['invocation_id'])==32 and int(a['invocation_id'],16)>0
 l=bound(a['launch']);assert l['owner']['InvocationID']==a['invocation_id'] and l['admission']==a['admission']
 b=bound(a['build']);assert b['invocation_id']==a['invocation_id'] and b['artifact']==a['artifact'] and b['source_manifest']==a['source_manifest']
 for s,argv in zip(m['ignored_selectors'],m['tests'][1:]):
  test=bound(a['actual_test_receipts'][s]);assert test['argv']==argv and test['returncode']==0 and 'test '+s+' ... ok' in test['stdout'] and '1 passed; 0 failed; 0 ignored;' in test['stdout']
 nr=bound(native);nb=bound(nr['build']);assert nb['artifact']==nr['roster'] and ref(nr['roster']['path'])==nr['roster'] and nb['source_revision']==nr['source_revision'] and nb['tests_passed'] is True
 assert nb['pid1_success'].startswith('s=')
 assert ref(PARENT)['sha256']==PARENT_SHA and a['parent_verified_drain']==ref(PARENT)
 assert ref(FIT)['sha256']==FIT_SHA and ref(RUNNER)['sha256']==RUNNER_SHA
 git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
 assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==REV
 subprocess.run([*git,'merge-base','--is-ancestor',REV,'origin/account-updates'],check=True)
 rel=RUNNER.relative_to(TREE).as_posix();assert subprocess.check_output([*git,'show','origin/account-updates:'+rel])==RUNNER.read_bytes()
 for p in (future,out):assert p.is_absolute() and not p.exists() and p.parent.resolve()==p.parent
 assert not future.is_relative_to(out) and not out.is_relative_to(future)
 assert not Path('/var/lib/jetstreamer/horizon212-91656907-workerless-dec11-v1').exists()
 assert not Path('/var/lib/jetstreamer/horizon212-91656907-replay-preparation-dec11-v1').exists()
 out.mkdir(mode=0o700)
 runner=write(out/'fixture.py',RUNNER.read_bytes());assert runner['sha256']==RUNNER_SHA
 request=dict(parent_verified_drain=ref(PARENT),runtime_consumer=a['artifact'],runner=runner,native_release=native,fit_helper=ref(FIT),stage=str(future))
 rr=js(out/'request.json',request)
 handoff=dict(accepted_build=accepted,request=rr,runner_source=ref(RUNNER),native_release=native,helper_stage_argv=[a['artifact']['path'],'stage'],stdin_path=rr['path'],expected_stage_outputs=[str(future/'preparation-plan.json'),str(future/'fixture-plan.json')],root_sealer=dict(path='/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment',sha256='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'),namespace_argv=['sudo','-n','/usr/bin/python3','-IB','/var/lib/jetstreamer/horizon212-91656907-workerless-dec11-v1/fixture.py','qualify'],helper_executed=False,runtime_sealed=False,namespace_started=False)
 print(json.dumps(js(out/'posthelper-handoff.json',handoff)),flush=True)
if __name__=='__main__':main()
