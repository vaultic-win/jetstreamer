"""Seal or qualify the E264 dispatch controls alongside the E253 staged delivery under root sequencing."""
from pathlib import Path
import json
import os
import runpy
import subprocess
import stat
import sys
import time

HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operators.py'))
K=O['K']
BASE=O['BASE']
DONOR=runpy.run_path(str(K['ORIGINAL']/'qualify.py'))
Q=K['Q']
B,S=K['B'],K['S']


def pid1(h,drain):
    unit=drain['unit']
    h['drained'](unit)
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    assert h['clean_success'](unit,drain['invocation_id'],boot)==drain['pid1_success']


def current(h):
    ref,bound=h['reference'],h['bound']
    contract=bound(ref(BASE/'contract.json'))
    tip=O['git']('rev-parse','origin/account-updates').decode().strip()
    O['git']('merge-base','--is-ancestor',contract['tip'],tip)
    values,review=O['generate'](contract['base'],contract['private'],contract['restored'],contract['tip'],contract['staged'])
    for name,data in values.items():
        assert (BASE/name).read_bytes()==data,name
    assert ref(BASE/'prepared-kits.json')==review['prepared'] and ref(BASE/'contract.json')==review['contract']
    prepared=bound(review['prepared'])
    prior=bound(B['ORIGINAL']['plan'])
    # Reproduce the frozen bytes at their original reviewed tip. Independently
    # prove their full historical and current paths at today's actual public tip.
    m=runpy.run_path(str(K['QDIR']/'common.py'))
    for name in ('operators.py','compiler_plan.py','qualify.py'):
        path=(HERE/name).relative_to(HERE.parents[2]).as_posix()
        assert O['git']('show',tip+':'+path)==(HERE/name).read_bytes()
    at_tip=Q['current_sources'](HERE.parents[2],B['ORIGINAL'],m['bound'],m['ref'],m['success'])
    assert at_tip['checked_source']==tip
    assert Q['references'](at_tip)==B['ORIGINAL']
    pair=contract['staged']
    assert B['controls253'](pair,m['bound'],m['success'],tip,m['ref'])==contract['controls253']
    B['delivery'](pair,m['bound'])
    for role in K['ROLES']:
        pid1(h,bound(pair[role+'_drain']))
    assert prior['control_drains']==contract['history']
    for role,row in contract['history'].items():
        pid1(h,bound(row['drain']))
    maps={r:K['merge'](prepared[r]['compiled_depfiles']) for r in K['ROLES']}
    maps['collector']=bound(contract['history']['collector']['acceptance'])['source_hashes']
    O['current_paths'](contract,maps,tip,bound)
    assert O['git']('rev-parse','origin/account-updates').decode().strip()==tip
    return prepared,contract


def output_fields(directory,metadata,entries):
    assert directory in {K['kit'](role)/'output' for role in K['ROLES']}
    assert stat.S_ISDIR(metadata.st_mode) and stat.S_IMODE(metadata.st_mode)==0o700
    assert (metadata.st_uid,metadata.st_gid)==(0,0)
    assert not entries


def output(kit,create=False):
    assert kit in {K['kit'](role) for role in K['ROLES']} and kit.resolve(strict=True)==kit
    child=kit/'output'
    if create:
        # Only the new directory is writable in the compiler service.
        child.mkdir(mode=0o700)
        fd=os.open(kit,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    assert child.resolve(strict=True)==child
    output_fields(child,child.lstat(),list(child.iterdir()))


def seal(h):
    prepared,_=current(h)
    ref,save,bound=h['reference'],h['publish'],h['bound']
    sealer=DONOR['SEALER']
    assert ref(sealer)['sha256']==K['SEALER_SHA']
    sealed={}
    for role in K['ROLES']:
        row=prepared[role]
        kit=K['kit'](role)
        assert not os.path.lexists(kit)
        subprocess.run([str(sealer),row['plan']['path'],'--plan-sha256',row['plan']['sha256'],
                        '--self-sha256',K['SEALER_SHA']],check=True,timeout=120)
        receipt=ref(kit/'deployment-seal-receipt.json')
        actual=bound(receipt)
        assert actual['destination']==str(kit) and actual['plan_sha256']==row['plan']['sha256']
        assert actual['sealer_sha256']==K['SEALER_SHA']
        output(kit,create=True)
        sealed[role]=dict(row,seal=receipt,sealed=True)
    current(h)
    return save(BASE/'sealed-kits.json',sealed)


def accepted_native(h,prepared):
    ref,bound=h['reference'],h['bound']
    kit=K['kit']('native')
    acceptance=ref(kit/'accepted-build.json')
    release=ref(kit/'native-roster-release.json')
    result=bound(acceptance)
    drain=bound(ref(kit/'verified-drain.json'))
    pid1(h,drain)
    assert drain['unit']==K['unit']('native') and drain['build']==result['native_build']
    assert drain['launch']==result['launch'] and drain['invocation_id']==result['invocation_id']
    assert drain['pid1_success']==result['pid1_success'] and ref(result['artifact']['path'])==result['artifact']
    assert bound(release)==dict(schema='foundation-private-verification-roster-release-v1',build=acceptance,
        roster=result['artifact'],source_revision=result['source_revision'],producer_admitted=False,publication_authorized=False)
    K['acceptance']('native',result,prepared['native'],bound(K['NATIVE']),drain['pid1_success'])
    return acceptance,result,release


def compile_roles(h,roles,completed=None):
    ref,bound,save=h['reference'],h['bound'],h['publish']
    assert roles in (['native'],['fleet'],['native','fleet'])
    selected=K['controls'](K['DIGESTS'],K['CLAIM'],completed)['staged']
    extras=[] if completed is None else ['--completion253',completed]
    B['delivery'](selected,bound)
    sealed=bound(ref(BASE/'sealed-kits.json'))
    assert set(sealed)==set(K['ROLES'])
    results={}
    for role in roles:
        prepared,contract=current(h)
        row=prepared[role]
        kit=K['kit'](role)
        unit=row['unit']
        assert sealed[role]==dict(row,seal=ref(kit/'deployment-seal-receipt.json'),sealed=True)
        actual=bound(sealed[role]['seal'])
        plan=bound(row['plan'])
        assert actual['destination']==str(kit) and actual['plan_sha256']==row['plan']['sha256']
        assert actual['sealer_sha256']==K['SEALER_SHA']
        assert actual['publication_authorized'] is actual['replay_launch_authorized'] is False
        assert len(actual['members'])==len(plan['members'])==len(K['FILES'])
        assert {x['name']:x['sha256'] for x in actual['members']}=={x['name']:x['sha256'] for x in plan['members']}
        for item in plan['members']:
            assert ref(kit/item['name'])['sha256']==item['sha256']
        donor=bound(row['donor_acceptance'])
        for name in ('admission.json','accepted-build.json','launch.json','verified-drain.json','native-roster-release.json'):
            assert not os.path.lexists(kit/name)
        output(kit)
        if role=='fleet':
            acceptance,native,release=accepted_native(h,prepared)
            prior=donor['native_registry_test_prerequisite']
            assert prior==ref(B['KITS']['fleet']/'native-registry-tests.json')==K['PAIR']['registry']
            registry=K['registry'](bound(prior),acceptance,native,release,prepared['native']['additional_tests'],contract['private'])
            path=kit/'native-registry-tests.json'
            if os.path.lexists(path):
                assert bound(ref(path))==registry
            else:
                save(path,registry)
        subprocess.run(['/usr/bin/python3','-IB',str(kit/'admit.py'),*extras],check=True)
        launch=ref(kit/'launch.json')
        record=bound(launch)
        owner=record['owner']
        iid=owner['InvocationID']
        deadline=time.monotonic()+row['maximum_seconds']+30
        while h['props'](unit,'ActiveState')['ActiveState'] in ('active','activating','deactivating'):
            assert time.monotonic()<deadline
            time.sleep(3)
        h['drained'](unit)
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        cursor=h['clean_success'](unit,iid,boot)
        proof=ref(kit/'output/build.json')
        result=bound(proof)
        admit=bound(record['admission'])
        assert result['admission']==record['admission']==ref(kit/'admission.json')
        assert result['invocation_id']==iid and result['artifact']==ref(result['artifact']['path'])
        assert admit['roster_release']==K['RELEASE'] and admit['unit']==unit
        assert admit['actor']==ref(kit/'build.py') and result['inputs']==admit['source']==ref(kit/'sources.json')
        assert admit['duration_seconds']==row['maximum_seconds'] and admit['private_tmpfs_bytes']==1<<30
        assert owner['AllowedCPUs']=='8-11' and owner['MemoryMax']==str(6<<30) and owner['MemorySwapMax']=='0'
        assert '0 failed;' in result['suite']
        assert admit['fit']['activation']['staged253']==selected
        assert set(owner)=={'AllowedCPUs','ControlGroup','InvocationID','MainPID','MemoryMax','MemorySwapMax'}
        assert owner['ControlGroup']=='/system.slice/'+unit and int(owner['MainPID'])>1
        K['acceptance'](role,result,row,donor,cursor)
        if role=='fleet':
            assert result['native_registry_test_prerequisite']==ref(kit/'native-registry-tests.json')
            assert bound(result['native_registry_test_prerequisite'])==registry
            lib='libhorizon_singleton211_launch.d'
            assert result['per_depfile_source_hashes'][lib]==native['per_depfile_source_hashes'][lib]
        assert current(h)==(prepared,contract)
        drain=save(kit/'verified-drain.json',dict(unit=unit,invocation_id=iid,launch=launch,build=proof,
            pid1_success=cursor,physically_drained=True,publication_authorized=False))
        accepted=save(kit/'accepted-build.json',dict(result,launch=launch,native_build=proof,pid1_success=cursor))
        if role=='native':
            save(kit/'native-roster-release.json',dict(schema='foundation-private-verification-roster-release-v1',
                build=accepted,roster=result['artifact'],source_revision=contract['private'],
                producer_admitted=False,publication_authorized=False))
        results[role]=dict(acceptance=accepted,drain=drain)
    return results


def bindings(ref):
    pair=K['PAIR']
    return dict(native=ref(K['kit']('native')/'accepted-build.json'),
        fleet=ref(K['kit']('fleet')/'accepted-build.json'),
        drains={r:ref(K['kit'](r)/'verified-drain.json') for r in K['ROLES']},
        registry=ref(K['kit']('fleet')/'native-registry-tests.json'),
        roster_release=ref(K['kit']('native')/'native-roster-release.json'),
        staged_native=pair['native'],staged_fleet=pair['fleet'],staged_release=pair['release'],
        staged_registry=pair['registry'],staged_drains={r:pair[r+'_drain'] for r in K['ROLES']})


def final_fields(scope,builds,prepared,read):
    seen={read(K['PAIR'][role])['invocation_id'] for role in K['ROLES']}
    assert len(seen)==2 and set(builds)==set(K['ROLES'])
    for role,row in builds.items():
        assert row['invocation_id'] not in seen
        seen.add(row['invocation_id'])
        drain=read(scope['drains'][role])
        K['acceptance'](role,row,prepared[role],read(K['PAIR'][role]),drain['pid1_success'])
        S['chain'](role,scope[role],row,scope['drains'][role],K['PREFIX'],read)
        admission=read(row['admission'])
        assert admission['roster_release']==K['RELEASE']
        selected=admission['fit']['activation']['staged253']
        assert selected==K['controls'](K['DIGESTS'],K['CLAIM'],
            selected.get('completion',{}).get('sha256'))['staged']
        B['delivery'](selected,read)
    assert builds['native']['per_depfile_source_hashes'][B['LIB']]==builds['fleet']['per_depfile_source_hashes'][B['LIB']]
    S['registry'](scope,builds,read(scope['roster_release']),read)
    return dict(schema='foundation-264-after253-qualified-controls-v1',
        private=S['PRIVATE'],restored=S['RESTORED'],scope_bindings=scope,
        publication_authorized=False,admission_issued=False)


def finish(h):
    prepared,contract=current(h)
    ref,bound=h['reference'],h['bound']
    scope=bindings(ref)
    accepted_native(h,prepared)
    sealed=bound(ref(BASE/'sealed-kits.json'))
    builds={role:bound(scope[role]) for role in K['ROLES']}
    for role,row in builds.items():
        kit=K['kit'](role)
        pid1(h,bound(scope['drains'][role]))
        assert row['artifact']==ref(row['artifact']['path'])
        assert sealed[role]==dict(prepared[role],seal=ref(kit/'deployment-seal-receipt.json'),sealed=True)
        for item in bound(prepared[role]['plan'])['members']:
            assert ref(kit/item['name'])['sha256']==item['sha256']
    result=final_fields(scope,builds,prepared,bound)
    active=dict(scope,private=contract['private'],published=contract['restored'],
                actor=K['pin'](K['GATE']/'dispatch.py',S['OVERLAY'][S['ACTOR']]['compiled_sha256']))
    git=O['git']
    tip=git('rev-parse','origin/account-updates').decode().strip()
    detail=S['verify'](active,builds,bound(scope['roster_release']),bound,git,tip)
    assert detail['compiled']==900 and detail['published_paths']==973 and detail['collector_unchanged'] is True
    assert git('rev-parse','origin/account-updates').decode().strip()==tip
    return h['publish'](BASE/'qualified-controls.json',result)


def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('steps',nargs='+',choices=('seal','native','fleet','finish'))
    p.add_argument('--completion253')
    args=p.parse_args(argv)
    assert __debug__ and os.geteuid()==0
    if args.steps in (['seal'],['finish']):
        assert args.completion253 is None
        return (seal if args.steps==['seal'] else finish)(DONOR['h']())
    assert args.steps in (['native'],['fleet'],['native','fleet'])
    return compile_roles(DONOR['h'](),args.steps,args.completion253)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True))
