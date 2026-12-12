"""Prepare numeric-only E264 v7 proof using the accepted v5 source and V3 controls.

Import and pure rendering perform no host query, census, payload read or execution.
Only root's explicit prepare command may inspect lifecycle state and seal a new kit.
"""
import argparse,ast,hashlib,json,os,runpy
from pathlib import Path

if not __debug__:
    raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
R=runpy.run_path(str(HERE.parent/'review_retry_v1001/prepare.py'))
F,C,one=(R[n] for n in ('F','C','one'))
D=runpy.run_path(str(HERE/'delivery.py'))
H=runpy.run_path(str(HERE/'claim.py'))
OLD=Path('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v5')
K=OLD.with_name('horizon264-114149276-original-reference-review-dec12-v7')
CHECK=OLD.with_name('horizon264-114149276-original-shard-ledger-dec12-v8')
UNIT='qa-foundation-264-114149276-original-reference-proof-dec12-v7.service'
BUILD=dict(path=str(OLD/'control/build/accepted.json'),sha256='d69d726f5e510447aa4977cacbb1bc52f9453c15ff31dc5915e60a0bbe573b8b')
MANIFEST=dict(path=str(OLD/'manifest.json'),sha256='49c7a8e2a900f9b141e84fca66a899662fee5d63531db864102e3a89af87e811')
SEAL=dict(path=str(OLD/'deployment-seal-receipt.json'),sha256='340800cddc93c9114b9278b4059cf85516566399d9851d0d98cbefb3a2968b0c')
BASE='25f31130d012ba03c9eb3a7943cbb0e036f298c9'
VETO={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-readonly-proof-failure-dec12-v2/failure.json','sha256':'1f0a40f654ba232025f8afc5edd1e850e1fd752038e2c5d3df0d57113fbe97a6'}
JOINT_FILES=('delivery.py','claim.py','paired_joint.py','cpu266.py','delivery_pair.py','controls266.py','bindings.json')


def functions(text,name):
    env={'__name__':'metadata','__file__':str(K/name)}
    exec(compile(text,name,'exec'),env)
    return env


def snapshot():
    """Only pinned source and small build metadata; never opens an artifact or leaf."""
    prior=C['bound'](MANIFEST);seal=C['bound'](SEAL);build=C['bound'](BUILD)
    assert build['manifest']==MANIFEST and build['phase']=='build'
    assert build['invocation_id']=='f05a807032744aadbd354e0203a68b86'
    assert build['tests_passed']==prior['recipe']['tests'] and len(build['tests_passed'])==19
    assert build['physical_drain']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    e=build['pid1_success']
    assert e['_PID']=='1' and e['INVOCATION_ID']==build['invocation_id'] and e['UNIT']==build['unit']
    assert e['MESSAGE']==build['unit']+': Deactivated successfully.' and e['__CURSOR']
    assert prior['source_revision']=='38f43f5059376d45d792280b7531c9b9e5cd9be1'
    assert prior['prior_failure']['failed_proof']==VETO and prior['prior_failure']['proof_accepted'] is False
    assert prior['bytes_retired']==build['bytes_retired']==0
    assert prior['disposition_authorized'] is prior['publication_authorized'] is False
    assert build['disposition_authorized'] is build['publication_authorized'] is False
    assert seal['destination']==str(OLD) and seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert {x['name']:x['sha256'] for x in seal['members']}==dict(prior['member_hashes'],**{'manifest.json':MANIFEST['sha256']})
    members={}
    for name,digest in prior['member_hashes'].items():
        path=OLD/name;before=F['stamp'](path.lstat())
        assert path.parent==OLD and path.resolve(strict=True)==path and before[2]==0o444 and before[3]<1<<20
        raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==digest and F['stamp'](path.lstat())==before
        members[name]=raw.decode()
    assert len(members)==20
    assert members['failure.py']==(HERE.parent/'review_retry_v1001/failure.py').read_text()
    return prior,members


def package(members):
    out=dict(members)
    for name in ('driver.rs','scan.rs'):
        out[name]=one(out[name],UNIT.replace('-v7.service','-v5.service'),UNIT)
    out['driver.rs']=one(out['driver.rs'],str(OLD),str(K))
    common=out['common.py']
    old=functions(common,'common.py')
    for left,right in [(OLD.name,K.name),("+'-dec12-v5.service'","+'-dec12-v7.service'"),
        (old['DONOR'].name,D['KIT']['native'].name),(old['BASE_RELEASE'],D['RELEASE']['sha256']),
        (old['BASE_INPUTS'],D['J']['EXPECTED']['native'][5]),(old['BASE_REV'],D['BUILD']),('CPUS = {4,5}','CPUS = {18,19}'),
        ("'pair_cpu.py')","'pair_cpu.py', 'paired_joint.py', 'cpu266.py', 'delivery_pair.py', 'controls266.py', 'bindings.json')")]:
        common=one(common,left,right)
    previous=runpy.run_path(str(HERE.parent/'activation266/proof.py'))
    common=one(common,repr(previous['MANIFEST']),repr(MANIFEST))
    common=one(common,repr(previous['SEAL']),repr(SEAL))
    out['common.py']=one(common,'    return m\n',"    assert m['v5_accepted_build']=="+repr(BUILD)+"\n    return m\n")
    out['qualified_release.py']='"""The V3 controls are authenticated by the pinned paired helper."""\nimport runpy\nfrom pathlib import Path\nD=runpy.run_path(str(Path(__file__).resolve().parent/\'delivery.py\'))\nRELEASE=D[\'RELEASE\']\nREVISION=D[\'BUILD\']\n'
    for name in JOINT_FILES:out[name]=(HERE/name).read_text()
    for name in ('fit.py','admit.py'):
        text=out[name]
        for left,right in [('{4, 5}','{18, 19}'),('[4, 5]','[18, 19]'),('[68, 69]','[82, 83]'),
            ('[4,5]','[18,19]'),('[68,69]','[82,83]'),('AllowedCPUs=4-5','AllowedCPUs=18-19'),
            ('CPUAffinity=4-5','CPUAffinity=18-19'),("own['AllowedCPUs']=='4-5'","own['AllowedCPUs']=='18-19'")]:
            if left in text:text=one(text,left,right)
        out[name]=text
    out['inputs.py']=one(out['inputs.py'],'int(v[1])>=1007','int(v[1])>=1014')
    for name,text in out.items():
        if name.endswith('.py'):ast.parse(text,filename=name)
    assert out['scan.rs'].replace(UNIT,UNIT.replace('-v7.service','-v5.service'))==members['scan.rs']
    for name in ('evidence.rs','kernel_view.rs','reproduction.rs','failure.py','actor.py','finish.py','placement.py'):
        assert out[name]==members[name],name
    return out


def recipe(out,prior,bound=None):
    env=functions(out['common.py'],'common.py')
    assert env['KIT']==K and env['CPUS']=={18,19} and env['RAM']==2<<30 and env['DISK']==512<<20
    assert env['unit']('proof')==UNIT and set(out)==set(env['SOURCES']+env['CONTROLS']) and len(out)==25
    original=prior['recipe']
    donor={'compiler':original['compiler'],'dependency_hashes':{v['path']:v['sha256'] for v in original['dependencies'].values()}}
    result=env['compiler_vectors'](donor)
    assert result==json.loads(json.dumps(original).replace(str(OLD),str(K)))
    assert len(result['tests'])==19 and len(result['commands'])==21 and len(result['dependencies'])==6
    return result


def identity(prior):
    names=('original_compiler_acceptance','original_manifest','compiler_donor','prior_reference_build','prior_reference_manifest',
      'preserved_prior_members','prior_failure','reference_reviewer_build','reference_reviewer_proof','compiler_release')
    result={name:prior[name] for name in names}
    return dict(result,sealed_source_manifest=MANIFEST,sealed_source_receipt=SEAL,v5_accepted_build=BUILD,
        native_release=D['RELEASE'],actual_e212_compiler_release_required=True,prior_proof_reused=False,
        disposition_authorized=False,publication_authorized=False,bytes_retired=0)


def source_paths(prior):
    result=dict(prior['source_hashes'])
    for p in HERE.iterdir():
        assert p.is_file() and p.suffix in ('.py','.rs','.md','.json'),p
        result[str(p.relative_to(TREE))]=C['sha'](p)
    return result


def retained():
    prior,members=snapshot()
    assert F['closed'](C)==prior['prior_failure']
    b=C['bound'](BUILD)
    assert C['ref'](b['artifact']['path'])==b['artifact']
    C['read_module'](C['COMMON'],C['COMMON_SHA'])['success'](b['unit'],b['invocation_id'],b['pid1_success']['__CURSOR'],b['boot_id'])
    return prior,members


def authenticate(members,packet,native,fleet,report,head,tip):
    assert packet==D['REFS']
    C['git'](TREE,'merge-base','--is-ancestor',BASE,head)
    place=functions(members['placement.py'],'placement.py')
    success=lambda u,i,c,b:place['success'](C,u,i,c,b)
    actual,_=D['authenticate'](C,H,None,success,native,report,tip)
    return actual


def prepare(stage,seal,packet,native,fleet,report):
    assert __debug__ and os.geteuid()==0
    D['paths'](packet,native,fleet,report)
    head,tip=R['ancestry']()
    prior,old=retained();members=package(old)
    activation=authenticate(members,packet,native,fleet,report,head,tip)
    paths=source_paths(prior);commands=recipe(members,prior)
    R['verify_paths'](paths,tip,commands)
    fields=dict(schema='foundation-264-original-reference-review-build-v1',source_revision=head,published_tip=tip,
        source_hashes=paths,recipe=commands,controls_activation=activation,**identity(prior))
    assert C['tip']()==tip and F['closed'](C)==prior['prior_failure']
    print(json.dumps(R['deploy'](stage,seal,K,members,fields)))


def arguments(extra=()):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stage',type=Path,required=True);ap.add_argument('--seal',action='store_true')
    for key in ('native','collector','fleet','release','native-drain','collector-drain','fleet-drain'):
        ap.add_argument('--'+key,required=True)
    ap.add_argument('--completed-report',nargs=2,required=True)
    for key in extra:ap.add_argument('--'+key,nargs=2,required=True)
    a=ap.parse_args();d=vars(a)
    refs=D['J']['arguments'](**{k:d[k] for k in ('native','collector','fleet','release','native_drain','collector_drain','fleet_drain')})
    assert refs==D['REFS']
    pair=lambda x:dict(zip(('path','sha256'),x,strict=True))
    return (a.stage,a.seal,*(pair(d[k.replace('-','_')]) for k in extra),refs,refs['release'],refs['fleet'],pair(a.completed_report))


if __name__=='__main__':prepare(*arguments())
