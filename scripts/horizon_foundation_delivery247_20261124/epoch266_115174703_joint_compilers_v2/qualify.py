"""Qualify E266 with active E212, closed E264 and the E253 shipment in every quote."""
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
DONOR=runpy.run_path(str(K['PRIOR']['ORIGINAL']/'qualify.py'))
J=O['J']
ACTIVE=O['ACTIVE']
FIRST=J['J']
Q,B,S=J['Q'],J['B'],K['S']
ROLES=K['ROLES']
DEPLOY=runpy.run_path(str(K['PRODUCTION']/'prepare_deployment.py'))
PROFILE=Path('/home/ubuntu/.jetstreamer-private/266-115174703-profile-dec13-v1')
ROOT=PROFILE.parent/'qualification-266-115174703-retained-v1'


def pid1(h,drain):
    unit=drain['unit']
    h['drained'](unit)
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    assert h['clean_success'](unit,drain['invocation_id'],boot)==drain['pid1_success']



def runtime_fields(folder, rows, seal):
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(folder)
    assert seal['sealer_sha256']==K['SEALER_SHA']
    assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'))
    actual={m['name']:m for m in seal['members']}
    assert len(actual)==len(seal['members'])==len(rows)
    entries=[]
    for name,digest,mode in rows:
        m=actual[name]
        assert m['sha256']==digest and m['mode']==f'{mode:04o}' and m['bytes']>0
        entries.append(dict(name=name,source=m['source'],mode=mode,sha256=digest))
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(folder),members=entries)
    assert seal['plan_sha256']==S['digest'](plan)


def runtime(h,tip):
    state=K['PROFILE_PATH']
    assert state==DEPLOY['RUNTIME'] and O['METADATA']==DEPLOY['EXPECTED_METADATA']
    assert not os.path.lexists(ROOT) and not os.path.lexists(state/'admission.json')
    prep=runpy.run_path(str(HERE/'prepare_operator.py'))
    failed=prep['failure'](h['bound'])
    same=prep['original'](h['bound'],h['reference'])
    seals=prep['POLICY']['deployed'](h)
    assert same==seals[:2] and len(seals)==3
    proof=h['bound'](h['reference'](prep['STAGE']/'prepared.json'))
    assert proof['v1_seals']==same and proof['failed_compiler']==failed
    assert proof['compiler_started'] is proof['publication_authorized'] is False
    O['git']('merge-base','--is-ancestor',proof['revision'],tip)
    plan=h['bound'](S['exact'](proof['plan'],prep['STAGE']/'deployment-plan.json'))
    assert plan==prep['plan'](tip)
    seal=h['bound'](seals[-1])
    assert proof['plan']['sha256']==S['digest'](plan)==seal['plan_sha256']
    assert plan['members']==[{k:(int(v,8) if k=='mode' else v) for k,v in item.items() if k!='bytes'}
                             for item in seal['members']]
    runtime_fields(prep['OPERATOR'],[(m['name'],m['sha256'],m['mode']) for m in plan['members']],seal)


def tip_now():
    return O['git']('rev-parse','origin/account-updates').decode().strip()


def current(h):
    ref,bound=h['reference'],h['bound']
    contract=bound(ref(BASE/'contract.json'))
    tip=tip_now()
    O['git']('merge-base','--is-ancestor',contract['tip'],tip)
    O['operators'](tip)
    values,review=O['generate'](*O['REVISIONS'],contract['tip'],contract['donor_controls'])
    for name,data in values.items():
        assert ref(BASE/name)==S['pin'](BASE/name,K['sha'](data)),name
    assert ref(BASE/'prepared-kits.json')==review['prepared'] and ref(BASE/'contract.json')==review['contract']
    prepared=bound(review['prepared'])
    policy=bound(contract['source_policy'])
    assert O['blobs'](tip,policy['published'])==policy['published']
    # Revalidate the original controls, the E253 shipment and the inactive first attempt.
    m=runpy.run_path(str(K['PRIOR']['QDIR']/'common.py'))
    original=Q['current_sources'](HERE.parents[2],B['ORIGINAL'],m['bound'],m['ref'],m['success'])
    assert original['checked_source']==tip and Q['references'](original)==B['ORIGINAL']
    assert contract['donor_controls']==S['PRIOR_REF']
    controls=bound(contract['donor_controls'])['scope_bindings']
    previous=bound(controls['contract'])
    assert controls['donor_controls']==FIRST['arguments'](*FIRST['ACTUAL'])['qualified']
    first=bound(bound(controls['donor_controls'])['scope_bindings']['contract'])
    assert bound(contract['source_policy'])['peers']==O['PEERS']
    refs=J['arguments'](*ACTIVE)
    retry=J['launch'](refs,m['bound'],O['PEERS']['watcher'])
    assert retry['invocation']==O['PEERS']['invocation']
    baseline=bound(S['pin'](K['P']['BASE']/'contract.json','fbf1a9d4dbeef0638b074cc328a835aac0de037d440324649a3cfb812162ae67'))
    FIRST['historical_failure'](m['bound'])
    FIRST['failed_inert'](m['bound'](FIRST['arguments'](*FIRST['ACTUAL'])['handoff']),m['bound'])
    assert B['controls253'](contract['staged'],m['bound'],m['success'],tip,m['ref'])==baseline['controls253']
    B['delivery'](contract['staged'],m['bound'])
    for role in ('native','fleet'):
        pid1(h,bound(contract['staged'][role+'_drain']))
    correction=bound(contract['source_policy'])['observer_correction']
    original=correction['original']
    assert original==dict(acceptance=controls['fleet'],drain=controls['drains']['fleet'])
    pid1(h,bound(original['drain']))
    assert ref(bound(original['acceptance'])['artifact']['path'])==bound(original['acceptance'])['artifact']
    recovered=S['FLEET_DONOR']
    body=bound(recovered['acceptance'])
    admission,proof=S['receipt']('fleet',recovered['acceptance'],body,recovered['drain'],bound,
                                   S['FLEET_DIR'],S['FLEET_REVISION'])
    assert admission['census']==S['FLEET_BOOTSTRAP']
    assert admission['actor']==ref(S['FLEET_DIR']/'build.py')==S['FLEET_RECIPE']['actor']
    assert admission['source']==ref(S['FLEET_DIR']/'sources.json')==S['FLEET_RECIPE']['source']
    assert admission['fleet_acceptance']==controls['fleet'] and admission['roster_release']==controls['roster_release']
    assert bound(body['native_registry_test_prerequisite'])==dict(bound(controls['registry']),source_revision=S['FLEET_REVISION'])
    S['source_manifest']('fleet',body,admission,proof,bound)
    for phase in (baseline,first,previous,contract):
        for item in phase['history'].values():
            drain=bound(item['drain'])
            pid1(h,drain)
            body=bound(item['acceptance'])
            assert drain['build']==body['native_build'] and drain['invocation_id']==body['invocation_id']
            assert ref(body['artifact']['path'])==body['artifact']
    runtime(h,tip)
    assert tip_now()==tip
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


def release_record(acceptance,native):
    return dict(schema='foundation-private-verification-roster-release-v1',build=acceptance,
        roster=native['artifact'],source_revision=native['source_revision'],
        producer_admitted=False,publication_authorized=False)


def checked_members(h,role,row,sealed):
    members=S['seal'](role,row,sealed[role],h['bound'])
    for binding in members.values():
        assert h['reference'](binding['path'])==binding
    return members


def accepted(h,role,prepared,sealed):
    ref,read=h['reference'],h['bound']
    row=prepared[role]
    members=checked_members(h,role,row,sealed)
    kit=K['kit'](role)
    acceptance=ref(kit/'accepted-build.json')
    drain=ref(kit/'verified-drain.json')
    body=read(acceptance)
    admitted,proof=S['receipt'](role,acceptance,body,drain,read,kit,S['PRIVATE'])
    S['fields'](role,row,body,read(row['donor_acceptance']))
    S['source_manifest'](role,body,admitted,proof,read)
    assert admitted['actor']==members['build.py'] and admitted['source']==members['sources.json']
    assert admitted['roster_release']==K['RELEASE']
    assert ref(body['artifact']['path'])==body['artifact']
    active=admitted['fit']['activation']['staged253']
    assert active==K['controls'](active.get('completion',{}).get('sha256'))
    B['delivery'](active,read)
    pid1(h,read(drain))
    if role=='native':
        assert read(ref(kit/'native-roster-release.json'))==release_record(acceptance,body)
    return acceptance,body,drain


def registry_for_fleet(h,contract,prepared,earlier):
    ref,read=h['reference'],h['bound']
    prior=read(contract['donor_controls'])['scope_bindings']
    native_ref,native,_=earlier['native']
    release=ref(K['kit']('native')/'native-roster-release.json')
    row=S['registry'](read(prior['registry']),prior,native_ref,native,release,prepared['native']['additional_tests'])
    assert len(row['selectors'])==K['REGISTRY'] and row['compiled_input_count']==K['COUNTS']['native'][0]
    path=K['kit']('fleet')/'native-registry-tests.json'
    if not os.path.lexists(path):
        h['publish'](path,row)
    binding=ref(path)
    assert read(binding)==row
    return binding


def sequence(roles):
    assert roles and roles[0] in ROLES
    start=ROLES.index(roles[0])
    assert tuple(roles)==ROLES[start:start+len(roles)]
    return roles


def wait(h,unit,iid,seconds):
    deadline=time.monotonic()+seconds+30
    while h['props'](unit,'ActiveState')['ActiveState'] in ('active','activating','deactivating'):
        assert time.monotonic()<deadline
        time.sleep(3)
    h['drained'](unit)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    return h['clean_success'](unit,iid,boot)


def compile_roles(h,roles,report,completed=None):
    ref,bound,save=h['reference'],h['bound'],h['publish']
    selected=K['controls'](completed)
    extras=[] if completed is None else ['--completion253',completed]
    assert report and len(report)==2
    B['delivery'](selected,bound)
    assert J['arguments'](*ACTIVE,completion253=completed)['staged']==selected
    for k,d in zip(J['KEYS'],ACTIVE,strict=True):
        extras+=['--'+k,d]
    extras+=['--completed-report',*report]
    sealed=bound(ref(BASE/'sealed-kits.json'))
    assert set(sealed)==set(ROLES)
    results={}
    for role in sequence(roles):
        prepared,contract=current(h)
        row=prepared[role]
        kit=K['kit'](role)
        unit=row['unit']
        members=checked_members(h,role,row,sealed)
        earlier={r:accepted(h,r,prepared,sealed) for r in ROLES[:ROLES.index(role)]}
        donor=bound(row['donor_acceptance'])
        for file in ('admission.json','accepted-build.json','launch.json','verified-drain.json','native-roster-release.json'):
            assert not os.path.lexists(kit/file)
        output(kit)
        if role=='fleet':
            registry=registry_for_fleet(h,contract,prepared,earlier)
        subprocess.run(['/usr/bin/python3','-IB',str(kit/'admit.py'),*extras,
            '--deployment-plan',row['plan']['path'],row['plan']['sha256']],check=True)
        launch=ref(kit/'launch.json')
        record=bound(launch)
        iid=record['owner']['InvocationID']
        cursor=wait(h,unit,iid,row['maximum_seconds'])
        proof=ref(kit/'output/build.json')
        result=bound(proof)
        admit=bound(record['admission'])
        assert result['admission']==record['admission']==ref(kit/'admission.json')
        assert result['invocation_id']==iid and result['artifact']==ref(result['artifact']['path'])
        assert admit['roster_release']==K['RELEASE'] and admit['unit']==unit
        assert admit['actor']==members['build.py'] and admit['source']==members['sources.json']
        assert admit['duration_seconds']==row['maximum_seconds'] and admit['private_tmpfs_bytes']==1<<30
        assert admit['fit']['activation']['staged253']==selected
        assert admit['completed_report']==S['pin'](*report)
        assert admit['deployment_plan']==row['plan'] and admit['controls']==J['arguments'](*ACTIVE,completion253=completed)
        assert admit['control_pair']['scope_bindings']==bound(S['PRIOR_REF'])['scope_bindings']
        body=S['accept'](role,result,admit['source'],launch,proof,cursor)
        S['fields'](role,row,body,donor)
        S['source_manifest'](role,body,admit,result,bound)
        if role=='fleet':
            assert body['native_registry_test_prerequisite']==registry
            assert body['per_depfile_source_hashes'][S['LIB']]==earlier['native'][1]['per_depfile_source_hashes'][S['LIB']]
        assert current(h)==(prepared,contract)
        drain=save(kit/'verified-drain.json',dict(unit=unit,invocation_id=iid,launch=launch,build=proof,
            pid1_success=cursor,physically_drained=True,publication_authorized=False))
        path=kit/'accepted-build.json'
        S['receipt'](role,S['pin'](path,S['digest'](body)),body,drain,bound,kit,S['PRIVATE'])
        acceptance=save(path,body)
        if role=='native':
            save(kit/'native-roster-release.json',release_record(acceptance,body))
        assert accepted(h,role,prepared,sealed)==(acceptance,body,drain)
        results[role]=dict(acceptance=acceptance,drain=drain)
    return results


def bindings(ref):
    roles={r:ref(K['kit'](r)/'accepted-build.json') for r in ROLES}
    return dict(**roles,drains={r:ref(K['kit'](r)/'verified-drain.json') for r in ROLES},
        registry=ref(K['kit']('fleet')/'native-registry-tests.json'),
        roster_release=ref(K['kit']('native')/'native-roster-release.json'),
        source_policy=ref(BASE/'source-policy.json'),prepared=ref(BASE/'prepared-kits.json'),
        sealed=ref(BASE/'sealed-kits.json'),contract=ref(BASE/'contract.json'),
        donor_controls=ref(S['DONOR_DIR']/'qualified-controls.json'))


def final_fields(scope,prepared,read,git,tip):
    verdict=S['validate_controls'](scope,read,git,tip)
    proof=verdict['proof']
    assert proof['compiled_unique']==926 and proof['published_paths']==1022
    assert proof['registry']==scope['registry'] and len(read(scope['registry'])['selectors'])==K['REGISTRY']
    assert set(verdict['builds'])==set(ROLES)
    assert read(scope['prepared'])==prepared
    return dict(schema=S['SCHEMA'],private=S['PRIVATE'],restored=S['RESTORED'],scope_bindings=scope,
                admission_issued=False,publication_authorized=False)


def finish(h):
    prepared,contract=current(h)
    ref,bound=h['reference'],h['bound']
    scope=bindings(ref)
    assert scope['donor_controls']==contract['donor_controls']
    sealed=bound(scope['sealed'])
    for role in ROLES:
        record,_,drain=accepted(h,role,prepared,sealed)
        assert record==scope[role] and drain==scope['drains'][role]
    tip=tip_now()
    result=final_fields(scope,prepared,bound,O['git'],tip)
    assert tip_now()==tip and bindings(ref)==scope
    return h['publish'](BASE/'qualified-controls.json',result)


def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('steps',nargs='+',choices=('seal',*ROLES,'finish'))
    p.add_argument('--completion253')
    p.add_argument('--completed-report',nargs=2)
    args=p.parse_args(argv)
    assert __debug__ and os.geteuid()==0
    if args.steps in (['seal'],['finish']):
        assert args.completion253 is args.completed_report is None
        return (seal if args.steps==['seal'] else finish)(DONOR['h']())
    assert args.completed_report
    return compile_roles(DONOR['h'](),sequence(args.steps),args.completed_report,args.completion253)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True))
