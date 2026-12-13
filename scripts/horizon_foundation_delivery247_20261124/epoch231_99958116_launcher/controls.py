"""Authenticate the joint dispatcher donor and the separate E231 verifier package."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];STATE=C['STATE'];V=C['V'];VERIFY=C['VERIFY']
JOINT_SOURCE='scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_264_266/dispatch.py'
ENROLLMENT='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/verify_private.py'
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_launcher/'
PRIVATE='a3e46e4c435112bcfa716f604a305508a9ce3084'
CONTROL_ROOT='horizon231-99958116-controls-v1023-dec13-v1-'
COMMON=C['ref'](V/'horizon212-91635541-private-verification-v1/dispatch-v2.py','c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba')

def common():
    s=Path(COMMON['path']).lstat()
    assert s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222
    assert hashlib.sha256(Path(COMMON['path']).read_bytes()).hexdigest()==COMMON['sha256']
    return runpy.run_path(COMMON['path'])


def build_chain(h,reference,b,boot):
    """Bind compiled acceptance to real PID 1 completion and physical closure."""
    base=Path(reference['path']).parent
    assert b['launch']['path']==str(base/'launch.json') and b['native_build']['path']==str(base/'output/build.json')
    assert b['admission']['path']==str(base/'admission.json')
    launch=h['bound'](b['launch']);compiled=h['bound'](b['native_build']);admission=h['bound'](b['admission'])
    assert compiled=={k:v for k,v in b.items() if k not in ('launch','native_build','pid1_success')}
    assert launch['admission']==b['admission'] and launch['owner']['InvocationID']==b['invocation_id']
    unit=admission['unit'];assert launch['owner']['ControlGroup']=='/system.slice/'+unit
    assert int(launch['owner']['MainPID'])>1 and admission['publication_authorized'] is False
    drain_ref=h['reference'](base/'verified-drain.json');drain=h['bound'](drain_ref)
    assert drain['unit']==unit and drain['invocation_id']==b['invocation_id']
    assert drain['launch']==b['launch'] and drain['build']==b['native_build']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    assert drain['pid1_success']==b['pid1_success']==h['clean_success'](unit,b['invocation_id'],boot.replace('-',''))
    h['drained'](unit)
    return drain_ref

def verify_release(reference,r,verify_installed=True):
    h=common()
    assert r['schema']=='foundation-231-99958116-retained-dispatch-release-v1'
    assert r['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert r['publication_authorized'] is r['admission_issued'] is False
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    revision=r['operator_revision'];assert re.fullmatch('[a-f0-9]{40}',revision)
    h['git']('merge-base','--is-ancestor',revision,tip)
    assert set(r['operator_hashes'])==set(T['OPERATOR_FILES'])
    for name,digest in r['operator_hashes'].items():
        path=HERE/name
        assert path.is_relative_to(HERE) and '..' not in Path(name).parts
        assert h['reference'](path)['sha256']==digest
        assert h['git']('show',revision+':'+PACKAGE+name)==path.read_bytes()==h['git']('show',tip+':'+PACKAGE+name)
    builds={name:h['bound'](proof) for name,proof in r['native_builds'].items()}
    assert set(builds)=={'roster','collector','fleet'}
    native=builds['roster'];collector=builds['collector'];fleet=builds['fleet']
    for role,b in builds.items():
        kind='native' if role=='roster' else role
        assert r['native_builds'][role]['path']==str(V/(CONTROL_ROOT+kind)/'accepted-build.json')
        assert b['source_revision']==PRIVATE and b['tests_passed'] and not b['publication_authorized']
        assert b['artifact']==h['reference'](b['artifact']['path'])
        build_chain(h,r['native_builds'][role],b,r['boot_id'])
    assert r['roster']==native['artifact'] and r['fleet']==fleet['artifact']
    assert r['retained231_99958116']['collector']==collector['artifact']
    assert r['retained231_99958116']['profile']==C['PROFILE']
    assert r['retained231_99958116']['launcher']==h['reference'](HERE/'launch.py')
    actor_sha=native['source_hashes'][JOINT_SOURCE]
    assert fleet['source_hashes'][JOINT_SOURCE]==actor_sha
    assert hashlib.sha256(h['git']('show',tip+':'+JOINT_SOURCE)).hexdigest()==actor_sha
    assert set(r['joint_dispatches'])=={'212','264','266'}
    for epoch,row in r['joint_dispatches'].items():
        path=Path(row['scope']['path']);assert path.name=='dispatch-scope.json'
        data=h['bound'](row['scope']);actor=data['actor']
        assert actor['sha256']==actor_sha and actor['path']==str(path.with_name('verify-private.py'))
        assert h['reference'](actor['path'])==actor
        module=runpy.run_path(actor['path'],init_globals={'EPOCH':epoch})
        assert path.parent==module['NEW'] and data['private']==PRIVATE
        assert all(data[k]==r['native_builds']['roster' if k=='native' else k] for k in ('native','collector','fleet'))
        gate=module['checked'](module['NEW']/'source-gate.py',module['GATE'])
        original=module['original']();helper=original['helper']()
        roster,_=module['qualify'](original,helper,data,runpy.run_path(gate['path']))
        assert roster==r['roster']
        module['installed'](original,helper,row['scope'])
        assert row['installation']==helper['reference'](module['NEW']/'installation.json')
    if verify_installed:
        installed=h['bound'](h['reference'](VERIFY/'installation.json'))
        scope=h['bound'](installed['scope'])
        assert scope['roster_release']==reference and scope['guarded_replay_profile']==C['PROFILE']
        assert scope['verification_roster']==r['native_builds']['roster']
        assert scope['actor']==installed['actor']==h['reference'](VERIFY/'verify-private.py')
        assert native['source_hashes'][ENROLLMENT]==scope['actor']['sha256']
        assert scope['handback_unit']==T['DISPATCH'] and scope['collection_unit']==T['COLLECTION']
        assert not scope['publication_authorized']
        for name in (T['DISPATCH'],T['COLLECTION']):
            row=h['props'](name,'LoadState,ActiveState,Job,FragmentPath,DropInPaths,ExecStart')
            assert row['LoadState']=='loaded' and row['ActiveState']=='inactive' and not row['Job'] and not row['DropInPaths']
            assert Path(row['FragmentPath']).resolve()==VERIFY/name and h['reference'](VERIFY/name)==installed['units'][name]
            assert scope['actor']['path'] in row['ExecStart']
            if name==T['DISPATCH']:assert installed['scope']['sha256'] in row['ExecStart']
    return reference,r


def producer_release(digest,verify_installed=True):
    assert re.fullmatch('[0-9a-f]{64}',digest)
    h=common();reference=C['ref'](STATE/('dispatch-release-'+digest+'.json'),digest)
    return verify_release(reference,h['bound'](reference),verify_installed)
