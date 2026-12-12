"""Prepare a fresh E264 proof preserving the enrolled E256 and E266 owners."""
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy

if not __debug__:
    raise RuntimeError('E264 proof requires assertions')
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'review_retry_v1001'
assert hashlib.sha256((BASE/'prepare.py').read_bytes()).hexdigest()=='44ada28f403d62157d365264b386c4e4ab0a84f08d10a533e9e66f0cef65dbd2'
R=runpy.run_path(str(BASE/'prepare.py'))
F,C,OLD,TREE,one=(R[n] for n in ('F','C','K','TREE','one'))
D=runpy.run_path(str(HERE/'delivery.py'))
K=OLD.with_name(OLD.name.removesuffix('v3')+'v5')
CHECK=K.parent/'horizon264-114149276-original-shard-ledger-dec12-v6'
UNIT=R['NEW_UNIT'].replace('-v3.service','-v5.service')
MANIFEST=dict(path=str(OLD/'manifest.json'),sha256='8948580a0dfef993a557b144a871ac305d0438cc5bc52cc5206af583c634349e')
SEAL=dict(path=str(OLD/'deployment-seal-receipt.json'),sha256='2c97e7e078ff702ef29eed5ce0ba8c80b2384bb35b135f2696aeef42ee9ef83a')
REPORT=TREE/'scripts/horizon_foundation_delivery247_20261124/epoch256_delivery_reporting/report256.py'
REPORT_SHA='f149d630b7dae3efc9de9d1180fa51cab3c9b5dfb33a80a7eac1aec569fb8721'
FILES=('delivery.py','proof.py','inspect264.py','test_metadata.py','README.md','claim.py','source-bindings.json')


def claim_source():
    text=(HERE/'claim.py').read_text()
    assert D['sha'](text.encode())=='e81f2655f4172b2bb8e6fe32e07e27b25f6064cc6169da5011ae9017ea56aa69'
    return text


def functions(text,name):
    env={'__name__':'metadata','__file__':str(K/name)}
    exec(compile(text,name,'exec'),env)
    return env


H=functions(claim_source(),'claim.py')


def snapshot():
    """Authenticate source only. There is no implicit proof or compiler acceptance."""
    prior=C['bound'](MANIFEST)
    receipt=C['bound'](SEAL)
    assert prior['schema']=='foundation-264-original-reference-review-build-v1'
    assert prior['source_revision']=='c00f4e7e9705cbda678fd9ec2130ee17ff33c16f' and prior['compiler_release']==D['TURNOVER']
    assert prior['actual_e212_compiler_release_required'] is True and prior['prior_proof_reused'] is False
    assert prior['prior_reference_build']==F['ref']('build') and prior['prior_reference_manifest']==F['ref']('manifest')
    assert prior['prior_failure']['v2_proof_invocation']==F['IID'] and prior['prior_failure']['proof_accepted'] is False
    assert prior['disposition_authorized'] is prior['publication_authorized'] is False and prior['bytes_retired']==0
    assert receipt['destination']==str(OLD) and receipt['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert all(receipt[k] is False for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'))
    assert len(receipt['members'])==16 and len(prior['member_hashes'])==15
    expected={**prior['member_hashes'],'manifest.json':MANIFEST['sha256']}
    assert {x['name']:x['sha256'] for x in receipt['members']}==expected
    members={}
    for row in receipt['members']:
        name=row['name']; p=OLD/name
        before=F['stamp'](p.lstat())
        assert p.parent==OLD and p.resolve(strict=True)==p
        assert row['mode']=='0444' and before[2]==0o444 and before[3]==row['bytes']<1<<20
        body=p.read_bytes()
        assert D['sha'](body)==row['sha256'] and before==F['stamp'](p.lstat())
        if name!='manifest.json':
            members[name]=body.decode()
    assert members['failure.py']==(BASE/'failure.py').read_text()
    return prior,members


def qualified(text,registry):
    env=functions(text,'qualified_release.py')
    assert env['REVISION']=='34e5dca041e304b1cd86156b13f59461df7dcf13' and env['RELEASE']['sha256']=='4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111'
    assert registry['native_release']==D['RELEASE']
    names=sorted(registry['selectors'])
    assert len(names)==len(set(names))==99 and D['digest'](names)==D['REGISTRY_NAMES']
    # The prior current_sources() cannot validate a literal module relocation.
    # Both maps pass all nine build histories and the 836 restored-path join.
    text=text[:text.index('def current_sources(')]
    for key in ('UNION','REVISION','RELEASE','ACCEPTED','INPUTS','DRAINS','SELECTORS'):
        val=D['BUILD'] if key=='REVISION' else D[key]
        if key=='SELECTORS':
            val={k:tuple(v) for k,v in val.items()}
        text=one(text,key+' = '+repr(env[key]),key+' = '+repr(val))
    text=one(text,'int(match[1]) >= 1001','int(match[1]) >= 1007')
    text=one(text,"{'native': 306, 'fleet': 679}[kind]",repr(D['COUNTS'])+'[kind]')
    def matching(marker):
        return next(line for line in text.splitlines() if marker in line)
    maps=matching('hexdigest() == {')
    text=one(text,maps,maps.split(' == {')[0]+' == '+repr(D['MAP_SHA'])+'[kind]')
    text=one(text,repr({'path':'/var/lib/jetstreamer/horizon212-91677935-controls-retained-v998-dec12-v1-fleet/native-registry-tests.json','sha256':'a64c3c450c953888225d8efed200b9dc4d677355feff148710ab556bb4a4d7f1'}),repr(D['REGISTRY']))
    text=one(text,matching("assert sorted(registry['selectors'])"),"    assert sorted(registry['selectors']) == "+repr(names))
    return one(text,"registry['compiled_input_count'] == 306","registry['compiled_input_count'] == 311")


def package(members,registry):
    out=dict(members)
    # Only absolute identity literals change in the two Rust sources.
    for name in ('driver.rs','scan.rs'):
        out[name]=one(out[name],R['NEW_UNIT'],UNIT)
    out['driver.rs']=one(out['driver.rs'],str(OLD),str(K))
    old=functions(members['common.py'],'common.py')
    text=out['common.py']
    for before,after in [(OLD.name,K.name),("+'-dec12-v3.service'","+'-dec12-v5.service'"),
                         (old['DONOR'].name,D['KIT']['native'].name),
                         (old['BASE_RELEASE'],D['RELEASE']['sha256']),(old['BASE_INPUTS'],D['INPUTS']['native']),
                         (old['BASE_REV'],D['BUILD']),('CPUS = {0,1}','CPUS = {4,5}'),
                         ("'placement.py', 'failure.py')","'placement.py', 'failure.py', 'claim.py', 'delivery.py', 'pair256.py', 'pair266.py', 'pair_cpu.py')")]:
        text=one(text,before,after)
    out['common.py']=one(text,'    return m\n',
        "    assert m['compiler_release']=="+repr(D['TURNOVER'])+"\n"
        "    assert m['sealed_source_manifest']=="+repr(MANIFEST)+"\n"
        "    assert m['sealed_source_receipt']=="+repr(SEAL)+"\n"
        "    assert m['native_release']==m['controls_activation']['release']\n"
        "    runpy.run_path(str(KIT/'delivery.py'))['validate'](m['controls_activation'],runpy.run_path(str(KIT/'claim.py')))\n"
        "    return m\n")
    out['qualified_release.py']=qualified(members['qualified_release.py'],registry)
    out['delivery.py']=(HERE/'delivery.py').read_text()
    out['claim.py']=claim_source()
    for name,(source,expected) in D['MODULES'].items():
        body=(TREE/source).read_text();assert D['sha'](body.encode())==expected;out[name]=body
    out['placement.py']=out['placement.py'].split('def selections(')[0]+"""def selections(C, release_ref, report_ref):
    check = lambda unit, iid, cursor, boot: success(C, unit, iid, cursor, boot)
    delivery = runpy.run_path(str(C['KIT']/'delivery.py'))
    return delivery['placement'](C,check,release_ref,report_ref)
"""
    fit=out['fit.py']
    for before,after in [('{0, 1}','{4, 5}'),('[0, 1]','[4, 5]'),('[64, 65]','[68, 69]')]:
        fit=one(fit,before,after)
    out['fit.py']=fit
    ad=out['admit.py']
    for before,after in [('[0,1]','[4,5]'),('[64,65]','[68,69]'),('AllowedCPUs=0-1','AllowedCPUs=4-5'),
                         ('CPUAffinity=0-1','CPUAffinity=4-5'),("own['AllowedCPUs']=='0-1'","own['AllowedCPUs']=='4-5'")]:
        ad=one(ad,before,after)
    ad=one(ad,"        assert fit['registered_controller_227'] is None",
        "        delivery=runpy.run_path(str(kit/'delivery.py'))\n"
        "        delivery['fresh'](C,basis,selection,fit)\n"
        "        assert fit['registered_controller_227'] is None")
    out['admit.py']=one(ad,"        C['call']('systemd-run'",
        "        assert C['bound'](binding)==basis\n"
        "        delivery['fresh'](C,basis,selection,fit)\n"
        "        assert time.time()+duration+90 < selection['deadline']\n"
        "        C['call']('systemd-run'")
    out['inputs.py']=one(out['inputs.py'],'int(v[1])>=1001','int(v[1])>=1007')
    for name,body in out.items():
        if name.endswith('.py'):
            ast.parse(body,filename=name)
    return out


def recipe(out,prior,bound):
    common=functions(out['common.py'],'common.py')
    assert common['KIT']==K and common['unit']('proof')==UNIT and common['CPUS']=={4,5}
    assert common['unit']('build')==UNIT.replace('-proof-','-build-')
    assert common['BASE_RELEASE']==D['RELEASE']['sha256'] and common['BASE_INPUTS']==D['INPUTS']['native']
    assert common['BASE_REV']==D['BUILD'] and common['DONOR']==D['KIT']['native']
    assert common['RAM']==2<<30 and common['DISK']==512<<20
    assert common['PROJECT_SHA']=='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
    assert common['FITTER_SHA']=='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
    assert tuple(common['TESTS'])==tuple(R['P']['R']['NATIVE_TESTS'])
    assert set(out)==set(common['SOURCES']+common['CONTROLS']) and len(out)==20
    result=common['compiler_vectors'](bound(prior['compiler_donor']))
    assert result==json.loads(json.dumps(prior['recipe']).replace(str(OLD),str(K)))
    assert len(result['tests'])==19 and len(result['commands'])==21 and len(result['dependencies'])==6
    return result


def source_paths(prior):
    result=dict(prior['source_hashes'])
    for p in [REPORT,*(HERE/name for name in FILES),*(TREE/source for source,_ in D['MODULES'].values())]:
        result[str(p.relative_to(TREE))]=C['sha'](p)
    return result


def retained():
    """Re-open all earlier compiler and failed proof bindings during real preparation."""
    prior,members=snapshot()
    history=F['closed'](C)
    build,earlier,source=R['previous']()
    assert history==prior['prior_failure'] and members==R['package'](source,prior['controls_activation'])
    assert R['source_paths'](earlier)==prior['source_hashes']
    assert R['recipe'](members,earlier,prior['controls_activation'],C['bound'])==prior['recipe']
    assert R['links'](build,earlier)==prior['preserved_prior_members']
    C['read_module'](C['COMMON'],C['COMMON_SHA'])['success'](
        build['unit'],build['invocation_id'],build['pid1_success']['__CURSOR'],build['boot_id'])
    placement=functions(members['placement.py'],'placement.py')
    for phase in ('build','proof'):
        name=R['NEW_UNIT'].replace('-proof-','-'+phase+'-')
        assert C['props'](name,list(placement['IDLE']))==placement['IDLE']
        assert not (Path('/sys/fs/cgroup/system.slice')/name).exists()
    return prior,members


def authenticate(members,packet,native,fleet,report,head,tip):
    D['paths'](packet,native,fleet,report)
    C['git'](TREE,'merge-base','--is-ancestor',D['BASE'],head)
    placement=functions(members['placement.py'],'placement.py')
    Q=functions(members['qualified_release.py'],'qualified_release.py')
    success=lambda unit,iid,cursor,boot:placement['success'](C,unit,iid,cursor,boot)
    actual,_=D['authenticate'](C,H,Q,success,native,report,tip)
    D['validate'](actual,H)
    return actual


def identity(prior):
    return dict(original_compiler_acceptance=prior['original_compiler_acceptance'],
        original_manifest=prior['original_manifest'],compiler_donor=prior['compiler_donor'],
        sealed_source_manifest=MANIFEST,sealed_source_receipt=SEAL,
        prior_reference_build=F['ref']('build'),prior_reference_manifest=F['ref']('manifest'),
        preserved_prior_members=prior['preserved_prior_members'],prior_failure=prior['prior_failure'],
        reference_reviewer_build=prior['reference_reviewer_build'],reference_reviewer_proof=prior['reference_reviewer_proof'],
        native_release=D['RELEASE'],compiler_release=D['TURNOVER'],actual_e212_compiler_release_required=True,
        prior_proof_reused=False,disposition_authorized=False,publication_authorized=False,bytes_retired=0)


def prepare(stage,seal,packet,native,fleet,report):
    assert __debug__ and os.geteuid()==0
    D['paths'](packet,native,fleet,report)
    head,tip=R['ancestry']()
    prior,old=retained()
    members=package(old,C['bound'](D['REGISTRY']))
    activation=authenticate(members,packet,native,fleet,report,head,tip)
    paths=source_paths(prior)
    commands=recipe(members,prior,C['bound'])
    R['verify_paths'](paths,tip,commands)
    fields=dict(schema='foundation-264-original-reference-review-build-v1',
                source_revision=head,published_tip=tip,source_hashes=paths,recipe=commands,
                controls_activation=activation,**identity(prior))
    assert C['tip']()==tip and F['closed'](C)==prior['prior_failure']
    result=R['deploy'](stage,seal,K,members,fields)
    assert retained()==(prior,old)
    print(json.dumps(result))


if __name__=='__main__':
    prepare(*R['arguments']())
