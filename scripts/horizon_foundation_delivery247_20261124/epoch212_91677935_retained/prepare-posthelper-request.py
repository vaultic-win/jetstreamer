"""Prepare stdin only after the actual helper and new parent have qualified and drained.

This does not execute the Rust helper, a fixture, resource census, or production.
"""
from pathlib import Path
import hashlib, json, os, re, subprocess, sys
TREE=Path(__file__).resolve().parents[3]
PLAN=Path(__file__).with_name('qualification-plan.json')
KIT=Path('/var/lib/jetstreamer/horizon212-91677935-runtime-build-dec12-v1')
PARENT=Path('/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json')
PARENT_REV='48c3adb152c438cc11cdc23e61fcade1022d22c9'
RUNNER=TREE/'scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained_namespace.py'

def ref(p):
    p=Path(p)
    with p.open('rb') as f:
        before=os.fstat(f.fileno());digest=hashlib.file_digest(f,'sha256').hexdigest();after=os.fstat(f.fileno())
    fields=lambda m:(m.st_dev,m.st_ino,m.st_size,m.st_mtime_ns,m.st_ctime_ns)
    assert fields(before)==fields(after)==fields(p.stat())
    return dict(path=str(p),sha256=digest)

def bound(r):
    p=Path(r['path']);m=p.lstat()
    assert p.resolve()==p and p.is_file() and m.st_nlink==1 and m.st_uid==0 and not m.st_mode&0o222 and m.st_size<=32<<20
    assert ref(p)==r
    return json.loads(p.read_bytes())

def digest(s):return isinstance(s,str) and re.fullmatch('[a-f0-9]{64}',s) is not None

def iid(s):return isinstance(s,str) and re.fullmatch('[a-f0-9]{32}',s) is not None and int(s,16)>0

def acceptance_fields(a,m,q,parent):
    assert parent=={k:q['parent_verified_drain'][k] for k in ('path','sha256')}
    assert a['cgroup_drained'] is True and a['tests_passed'] is True
    assert a['normal_tests_passed']==q['expected_normal_tests']==18 and a['ignored_tests_passed']==q['expected_ignored_tests_run_separately']==3
    assert a['actual_retained_input_tests_passed'] is True
    assert a['parent_or_worker_rebuilt'] is False and a['namespace_executed'] is False
    assert a['source_revision']==m['revision'] and re.fullmatch('[a-f0-9]{40}',a['source_revision'])
    assert a['source_inputs']==m['source_inputs'] and a['dependencies']==m['dependencies']==q['dependencies']
    assert a['commands']==m['commands']==q['commands']
    assert m['source']==q['source'] and m['source_packet']==q['source_packet']
    assert m['normal_selectors']==q['normal_selectors'] and m['ignored_selectors']==q['ignored_selectors']
    assert m['tests']==q['tests']
    assert a['parent_verified_drain']==m['parent_verified_drain']==parent
    assert a['pid1_success'].startswith('s=') and ';b=' in a['pid1_success'] and iid(a['invocation_id'])
    assert a['test_environment']['EPOCH212_PARENT_DRAIN_SHA256']==parent['sha256']
    assert a['artifact']['path']==str(KIT/'output/runtime-consumer') and digest(a['artifact']['sha256'])

def write(p,data):
    with p.open('xb') as f:
        os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
    return ref(p)

def js(p,v):return write(p,(json.dumps(v,indent=2,sort_keys=True)+'\n').encode())

def main():
    assert os.geteuid()==0 and len(sys.argv) in (9,12), 'ACCEPTED_PATH SHA ACTUAL_PARENT_DRAIN_SHA FUTURE_STAGE REQUEST_DIRECTORY PREDECESSOR_DRAIN_SHA CURRENT_NATIVE_PATH CURRENT_NATIVE_SHA [E231_BUILD_REV FLEET_ACCEPTANCE_PATH SHA]'
    accepted={'path':sys.argv[1],'sha256':sys.argv[2]};parent={'path':str(PARENT),'sha256':sys.argv[3]}
    future=Path(sys.argv[4]);out=Path(sys.argv[5])
    assert digest(parent['sha256']) and accepted['path']==str(KIT/'accepted-build.json')
    q=json.loads(PLAN.read_bytes());a=bound(accepted);manifest=ref(KIT/'sources.json');m=bound(manifest)
    acceptance_fields(a,m,q,parent)
    assert a['source_manifest']==manifest and a['artifact']==ref(KIT/'output/runtime-consumer')
    l=bound(a['launch']);ad=bound(a['admission']);build=bound(a['build'])
    assert l['owner']['InvocationID']==a['invocation_id'] and l['admission']==a['admission']
    assert build['invocation_id']==a['invocation_id'] and build['artifact']==a['artifact'] and build['source_manifest']==manifest
    assert ad['unit']=='qa-foundation-212-91677935-runtime-build-dec12-v1.service'
    normal=bound(a['normal_test_receipt'])
    assert normal['test_environment']==m['test_environment'] and normal['stdout']==a['test_output']
    assert normal['returncode']==0 and normal['argv']==q['tests'][0]
    assert '18 passed; 0 failed; 3 ignored;' in normal['stdout']
    for name in q['normal_selectors']:assert normal['stdout'].splitlines().count('test '+name+' ... ok')==1
    for selector,argv in zip(q['ignored_selectors'],q['tests'][1:]):
        test=bound(a['actual_test_receipts'][selector])
        assert test['test_environment']==m['test_environment'] and test['stdout']==a['actual_test_outputs'][selector]
        assert test['argv']==argv and test['returncode']==0
        assert test['stdout'].splitlines().count('test '+selector+' ... ok')==1
        assert '1 passed; 0 failed; 0 ignored;' in test['stdout']
    d=bound(parent)
    assert d['schema']=='foundation-212-91677935-parent-verified-drain-v1' and d['source_revision']==PARENT_REV
    assert d['tests_passed'] is True and d['cgroup_drained'] is True and d['mount_drained'] is True
    assert len(d['tests'])==19 and iid(d['invocation']) and d['pid1_success_cursor'].startswith('s=')
    assert d['replay_admitted'] is False and d['publication_authorized'] is False
    git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
    subprocess.run([*git,'merge-base','--is-ancestor',a['source_revision'],'origin/account-updates'],check=True)
    # Source plus embedded files must match the actual compiled revision and shared branch.
    for r in [q['source'],q['source_packet'],ref(RUNNER),ref(PLAN)]:
        p=Path(r['path']);rel=p.relative_to(TREE).as_posix();assert ref(p)==r
        assert subprocess.check_output([*git,'show',a['source_revision']+':'+rel])==p.read_bytes()
        assert subprocess.check_output([*git,'show','origin/account-updates:'+rel])==p.read_bytes()
    for r in [q['fit_helper'],q['controller227'],q['controller227_binding']]:assert ref(r['path'])==r
    native={'path':sys.argv[7],'sha256':sys.argv[8]}
    import runpy
    authority=runpy.run_path(str(KIT/'native_binding.py'))
    route=authority['verify_native'](authority['route_for'](native,sys.argv[9:]),TREE)
    assert a['native_route']==m['native_route'] and m['current_native_release']==ad['roster_release']==a['native_route']['release']
    authority['inspect_route'](m['native_route'])
    assert runpy.run_path(str(KIT/'source_gate.py'))['parent_gate'](parent,authority)==d
    nr=bound(native);nb=bound(nr['build'])
    assert nr['roster']==nb['artifact']==ref(nr['roster']['path']) and nr['source_revision']==nb['source_revision']
    assert nb['tests_passed'] is True and nb['pid1_success'].startswith('s=')
    pre={'path':'/var/lib/jetstreamer/horizon212-91671049-retained-private-verification-v1/verified-drain.json','sha256':sys.argv[6]}
    assert pre==q['predecessor_drain'] and digest(pre['sha256'])
    # Ask the already qualified Rust helper to consume the complete real closure
    # before creating the stage request. This mode only reads retained metadata.
    actual=json.loads(subprocess.check_output([a['artifact']['path'],'prospective'],input=json.dumps(
        dict(parent_verified_drain=parent,predecessor_drain=pre)).encode()))
    assert actual['verified_overlap']['drain']==pre and actual['production_admitted'] is False
    for p in (future,out):assert p.is_absolute() and not p.exists() and p.parent.resolve()==p.parent
    assert not future.is_relative_to(out) and not out.is_relative_to(future)
    for p in ('horizon212-91677935-workerless-dec12-v1','horizon212-91677935-replay-preparation-dec12-v1'):
        assert not (Path('/var/lib/jetstreamer')/p).exists(), 'preserve existing generation'
    # Every actual prerequisite was consumed above. Only metadata is written below.
    out.mkdir(mode=0o700)
    runner=write(out/'fixture.py',RUNNER.read_bytes())
    request=dict(parent_verified_drain=parent,predecessor_drain=pre,runtime_consumer=a['artifact'],runner=runner,native_release=native,native_route=route,
        fit_helper=q['fit_helper'],controller227=q['controller227'],controller227_binding=q['controller227_binding'],stage=str(future))
    rr=js(out/'request.json',request)
    handoff=dict(accepted_build=accepted,parent_verified_drain=parent,request=rr,runner_source=ref(RUNNER),native_release=native,native_route=route,
        helper_stage_argv=[a['artifact']['path'],'stage'],stdin_path=rr['path'],
        expected_stage_outputs=[str(future/'preparation-plan.json'),str(future/'fixture-plan.json')],
        root_sealer=dict(path='/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment',sha256='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'),
        namespace_argv=['sudo','-n','/usr/bin/python3','-IB','/var/lib/jetstreamer/horizon212-91677935-workerless-dec12-v1/fixture.py','qualify'],
        profile_after_actual_fixture=dict(consumer='/var/lib/jetstreamer/horizon212-91677935-workerless-dec12-v1/runtime-consumer',command='profile',
            namespace_drain_path='/var/lib/jetstreamer/horizon212-91677935-workerless-dec12-v1/verified-drain.json',actual_digest_required=True),
        helper_executed=False,runtime_sealed=False,namespace_started=False,production_admitted=False)
    print(json.dumps(js(out/'posthelper-handoff.json',handoff)),flush=True)
if __name__=='__main__':main()
