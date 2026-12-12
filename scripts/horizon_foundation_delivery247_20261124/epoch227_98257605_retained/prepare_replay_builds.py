"""Render and check two compiler kits after the genuine 227 startup and profile exist."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import runpy
import subprocess

V = Path('/var/lib/jetstreamer')
A = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
DONOR = A / '230-next-99689371/controls-dec12-v1'
DONOR_PREFIX = '230-99689371-controls-dec12-v1-'
PREFIX = '227-98257605-replay-build-dec12-v1-'
TOOLS = V / 'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
RELEASE = V / ('horizon'+DONOR_PREFIX+'native/native-roster-release.json')
RELEASE_SHA = 'a7fc3f05bb94319be3ff577fbe59b81971214385c41837ae6bc109d9a4927407'
FIT_SHA = 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
OLD_TREE = '/home/ubuntu/.jetstreamer-private/foundation230-231-integration-dec12'
OLD_REV = '281d6b06fbc7319ac2386888055863d2c41a7357'
DONOR_PINS = {
    'native': ('0f16a1463b881edabb932322ebf5074a766289154ff6592822b25321ec3cc349','5f7e9e803faac0010c05f711f016d5746dff701197cafdb5a4dde9c14a6abcdc','229f56019a910cad12ba6d0fdf33b56a888fffbce99be467f44bf7bb010534ef'),
    'fleet': ('c2e9c4bfa387204f5c4218d7af4fb9b1d7d11d4c741ba4407c8b737f5b04599d','7b78f35ef4a581a3d4edc7b5d7a648bb0f6271576bd412d6ef0e75637f7c5fdc','371ad14308a1079bdb252cae95ee7e4434c4052f4eed23e8cf124192381b385c')}
SELECTORS = {
    'native': ['native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_'+suffix for suffix in (
        'prices_the_full_span_and_preserves_historical_placement','requires_every_raw_checkpoint_field',
        'namespace_rejects_foreign_runtime_mounts_and_missing_drain','semantics_reject_cursor_normalization_and_incomplete_checkpoints',
        'predecessor_success_uses_the_recorded_boot_and_cursor','revalidates_actual_namespace_startup_and_profile')],
    'fleet': ['fleet::checkpoint227::tests::retained_98257605_progress_is_bound_to_the_full_span_and_append_owner']}
IGNORE = SELECTORS['native'][-1]
NEW_MODULE = 'tools/singleton211-launch/src/native262/foundation_roster/checkpoint227/retained98257605.rs'
PROFILE_ENV = 'JETSTREAMER_EPOCH227_98257605_RETAINED_PROFILE_SHA256'

def ref(path):
    path=Path(path)
    with path.open('rb') as f:return {'path':str(path),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}

def put(path,data):
    with path.open('xb') as f:
        f.write(data.encode());os.fchmod(f.fileno(),0o400);f.flush();os.fsync(f.fileno())
    return ref(path)

def save(path,obj):return put(path,json.dumps(obj,sort_keys=True,indent=2)+'\n')

def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def build_text(kind,tree,rev,profile):
    old=V/('horizon'+DONOR_PREFIX+kind);src=(old/'build.py').read_text()
    s=src.replace(DONOR_PREFIX+kind,PREFIX+kind).replace(OLD_TREE,str(tree)).replace(OLD_REV,rev)
    s=once(s,'os.sched_getaffinity(0)=={28,29,30,31}','os.sched_getaffinity(0)=={38,39}')
    prev="{'JETSTREAMER_EPOCH227_98249569_RETAINED_PROFILE_SHA256': '578c09181694c727a0de1064c09f7f30a504046b34f26984ce3f81e021c2ed63'}"
    assert s.count(prev)==2
    s=s.replace(prev,repr(dict(ast.literal_eval(prev),**{PROFILE_ENV:profile})))
    block=[]
    for name in SELECTORS[kind]:
        args=['--exact',name,'--test-threads=1']+(['--ignored'] if name==IGNORE else [])
        block += ['output=run(tests,*'+repr(args)+')',"assert "+repr('test '+name+' ... ok')+" in output.splitlines() and '1 passed; 0 failed; 0 ignored' in output,output",'additional_tests['+repr(name)+']=output']
    return once(s,'\ncompiled={}','\n'+'\n'.join(block)+'\ncompiled={}')

def admit_text(kind):
    s=(V/('horizon'+DONOR_PREFIX+kind)/'admit.py').read_text().replace(DONOR_PREFIX+kind,PREFIX+kind)
    s=s.replace('230-99689371-'+kind+'-compile-', '227-98257605-'+kind+'-compile-')
    s=once(s,'horizon266-115150480-controls-union229-dec12-v1-native/native-roster-release.json',str(RELEASE.relative_to(V)))
    s=once(s,'9592a878e20e5e9cd72f7e5fecfc644c02c4900b82b41b900c4dc65a4ced9590',RELEASE_SHA)
    s=once(s,'{28,29,30,31}','{38,39}').replace('28-31','38-39')
    s=once(s,'/var/lib/jetstreamer/horizon230-99689371-retained-source-build-dec12-v2/fit.py',str(TOOLS/'fit.py'))
    s=once(s,'0fd83ff24aa200ccb80c46fd05abb90264ebd755bd27cb3db1c68ab155d3619b',FIT_SHA)
    # Bind the two helper paths to the sealed startup tools exactly as its admission did.
    s=once(s,"assert fitter['RELEASE']==RELEASE",f"fitter['live'].__globals__['KIT']=Path({str(TOOLS)!r})")
    return s

def main():
    cli=argparse.ArgumentParser();cli.add_argument('tree',type=Path);cli.add_argument('revision');cli.add_argument('stage',type=Path);cli.add_argument('profile_sha');cli.add_argument('fixture_sha');x=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    git=['git','-c','safe.directory='+str(x.tree),'-C',str(x.tree)]
    assert subprocess.check_output(git+['rev-parse','HEAD'],text=True).strip()==x.revision and not subprocess.check_output(git+['status','--porcelain'])
    ns=runpy.run_path(str(TOOLS/'contract.py'));assert ref(RELEASE)==ns['NATIVE'] and ns['NATIVE']['sha256']==RELEASE_SHA
    assert ref(TOOLS/'fit.py')['sha256']==ns['FIT']['sha256']==FIT_SHA
    profile=ns['bound'](dict(path=str(ns['STATE']/'profile.json'),sha256=x.profile_sha))
    fixture=dict(path=str(ns['FIXTURE']/'startup-fixture.json'),sha256=x.fixture_sha)
    assert profile['startup_fixture']==fixture and ns['bound'](fixture)['fixture_drained'] and profile['terminal_slot']==98257605
    x.stage.mkdir(mode=0o700)
    prepared={};reviews={}
    for kind,pins in DONOR_PINS.items():
        old=V/('horizon'+DONOR_PREFIX+kind);kit=V/('horizon'+PREFIX+kind);unit='qa-foundation-'+PREFIX+kind+'.service'
        for name,sha in zip(('accepted-build.json','build.py','admit.py'),pins):assert ref(old/name)['sha256']==sha
        acc=ns['bound'](ref(old/'accepted-build.json'));assert acc['tests_passed'] and acc['pid1_success'] and acc['source_revision']==OLD_REV
        stage=x.stage/kind;stage.mkdir(mode=0o700)
        put(stage/'build.py',build_text(kind,x.tree,x.revision,x.profile_sha));put(stage/'admit.py',admit_text(kind))
        desc=json.loads(subprocess.check_output(['/usr/bin/python3','-IB',str(stage/'build.py'),'--describe']))
        prior=json.loads((old/'sources.json').read_bytes());norm=lambda cmds,p:[[arg.replace(str(p),'TREE') for arg in c] for c in cmds]
        assert norm(desc['commands'],x.tree)==norm(prior['commands'],OLD_TREE) and desc['dependency_hashes']==prior['dependency_hashes']
        assert set(prior['sources'])<=set(desc['sources']) and NEW_MODULE in desc['sources'] and desc['additional_env']==dict(prior['additional_env'],**{PROFILE_ENV:x.profile_sha})
        source=save(stage/'sources.json',desc)
        loaded=runpy.run_path(str(stage/'admit.py'));assert loaded['KIT']==kit and loaded['UNIT']==unit and loaded['RELEASE']==RELEASE and loaded['CPUS']=={38,39} and loaded['RAM']==6<<30 and loaded['DISK']==128<<20
        testfile=NEW_MODULE if kind=='native' else 'jetstreamer-r2/src/fleet/checkpoint227.rs'
        tests=[]
        for name in SELECTORS[kind]:
            assert 'fn '+name.split('::')[-1]+'()' in (x.tree/testfile).read_text();tests.append({'name':name,'ignored':name==IGNORE})
        plan=save(stage/'deployment-plan.json',{'schema':'jetstreamer-sealed-deployment-plan-v1','destination':str(kit),'members':[dict(name=n,source=str(stage/n),sha256=ref(stage/n)['sha256'],mode=292) for n in ('build.py','admit.py','sources.json')]})
        prepared[kind]=dict(kit=str(kit),unit=unit,worktree=str(x.tree),source_revision=x.revision,plan=plan,donor_acceptance=ref(old/'accepted-build.json'),maximum_seconds=loaded['DURATION'],additional_tests=tests)
        reviews[kind]=dict(manifest=source,compiler_vectors=len(desc['commands']),deps=len(desc['dependency_hashes']),sources=len(desc['sources']),selectors=tests,profile=x.profile_sha,fixture=fixture,native=ref(RELEASE))
    p=save(x.stage/'prepared-kits.json',prepared);save(x.stage/'review.json',reviews)
    qualifier=once((DONOR/'qualify.py').read_text(),str(DONOR),str(x.stage)).replace("set(prepared)=={'native','collector','fleet'}","set(prepared)=={'native','fleet'}")
    prev='horizon266-115150480-controls-union229-dec12-v1-fleet/native-registry-tests.json';reg=V/('horizon'+DONOR_PREFIX+'fleet/native-registry-tests.json')
    qualifier=once(qualifier,prev,str(reg.relative_to(V)));qualifier=once(qualifier,'f61f65345ad8e6d8d40ca04c5b569765a3f4c1871ac3692d90aa043fa42cb158',ref(reg)['sha256']);put(x.stage/'qualify.py',qualifier)
    seal=once((DONOR/'seal-kits.py').read_text(),str(DONOR),str(x.stage)).replace('3d55d566daff8846aaf8267bc948ddcc7c10123809ee866e3526dae30c897417',p['sha256']).replace('{28,29,30,31}','{38,39}')
    seal=once(seal,'horizon266-115150480-controls-union229-dec12-v1-native/native-roster-release.json',str(RELEASE.relative_to(V)))
    seal=once(seal,'9592a878e20e5e9cd72f7e5fecfc644c02c4900b82b41b900c4dc65a4ced9590',RELEASE_SHA)
    put(x.stage/'seal-kits.py',seal)
    assert runpy.run_path(str(x.stage/'qualify.py'))['REGISTRY_DONOR']==reg and runpy.run_path(str(x.stage/'seal-kits.py'))['PREPARED_SHA']==p['sha256']
    print(json.dumps({'prepared':p,'review':ref(x.stage/'review.json'),'seal':ref(x.stage/'seal-kits.py'),'qualify':ref(x.stage/'qualify.py')}))
if __name__=='__main__':main()
