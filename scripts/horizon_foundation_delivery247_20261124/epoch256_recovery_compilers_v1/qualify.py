"""Explicit root-only qualification. Each role independently prices the entire roster."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import time

HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/'compiler_plan.py'))
S=K['S']
BASE=K['BASE_DIR']
ROLES=K['ROLES']
ACCOUNT=S['HELPER']
ACCESS_REV=K['HREV']
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA=S['SEALER']
COMMON=Path('/var/lib/jetstreamer/horizon212-91635541-private-verification-v1/dispatch-v2.py')
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
ACTIVE=('d9b8b1670105dfead3d216efbbadc252d2da4b1333ee33f36f7baeccdeea2fd8',
        'c2a77c0f37571f4eb866baadcc6f8f36c3d716547f2bd50ccd8312dd496e145c',
        '5ee773a7319a0ceedaef23b7fcd62d2fc79659cd760a5540fb14cb6b055ccc7e',
        '4f7a19bb041948e3abe523d4b2c0277db7f2fad120366a2bfe3b63c1f760d29e')

git=K['git']


def origin():
    tip=git('rev-parse','origin/account-updates').decode().strip()
    S['hex_id'](tip,40)
    git('merge-base','--is-ancestor',S['RESTORED'],tip)
    git('merge-base','--is-ancestor',K['CUR_REV'],tip)
    git('merge-base','--is-ancestor','0b375774fa5d00826619b18d6c5d859b1a6565b0',tip)
    git('merge-base','--is-ancestor',K['CLOSED_REV'],tip)
    script=K['CLOSED_PATH']
    assert K['sha'](git('show',tip+':'+str(script.relative_to(K['TOP']))))==K['CLOSED_SHA']
    for d in (HERE,K['PROD']):
        for f in d.iterdir():
            assert f.is_file() and f.resolve(strict=True)==f
            assert git('show',tip+':'+str(f.relative_to(K['TOP'])))==f.read_bytes(),f
    return tip


def review(tip):
    rows,files,policy=K['review'](tip)
    assert S['digest'](policy)==S['POLICY_SHA']
    assert S['digest'](rows)==policy['static_rows_sha256']
    return rows,files,policy


def fresh_dir(path):
    assert path.parent.resolve(strict=True)==path.parent and not os.path.lexists(path)
    path.mkdir(mode=0o700)
    assert path.lstat().st_uid==path.lstat().st_gid==0 and stat.S_IMODE(path.lstat().st_mode)==0o700
    sync(path.parent)


def sync(path):
    fd=os.open(path,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)


def prepare(h):
    tip=origin()
    rows,files,policy=review(tip)
    for role in ROLES:
        path=K['checkout'](role)
        cmd=['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(path),'-C',str(path)]
        assert subprocess.check_output(cmd+['rev-parse','HEAD'],text=True).strip()==K['revision'](role)
        assert not subprocess.check_output(cmd+['status','--porcelain','--untracked-files=all'])
        assert not os.path.lexists(K['kit'](role))
    assert not os.path.lexists(ACCOUNT) and origin()==tip
    fresh_dir(BASE)
    for role in ROLES:fresh_dir(BASE/role)
    for name,raw in sorted(files.items()):
        path=BASE/name
        with path.open('xb') as f:
            os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
        assert simple(path)==S['pin'](path,K['sha'](raw))
    for role in ROLES:sync(BASE/role)
    sync(BASE)
    assert current(h)==(rows,policy)
    return dict(prepared=simple(BASE/'prepared-kits.json'),policy=simple(BASE/'source-policy.json'),
                sealed=False,admission_issued=False,publication_authorized=False)


def current(h):
    tip=origin()
    rows,files,policy=review(tip)
    for name,raw in files.items():
        assert simple(BASE/name)==S['pin'](BASE/name,K['sha'](raw))
    assert origin()==tip
    return rows,policy


def simple(p):
    p=Path(p);s=p.lstat()
    assert p.resolve(strict=True)==p and p.is_file() and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222
    with p.open("rb") as f:return dict(path=str(p),sha256=hashlib.file_digest(f,"sha256").hexdigest())
def publish(p,value):
    with p.open("x") as f:
        os.fchmod(f.fileno(),0o400);json.dump(value,f,sort_keys=True,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    d=os.open(p.parent,os.O_DIRECTORY);os.fsync(d);os.close(d)
    return simple(p)
def create(p):
    p.mkdir(mode=0o700)
    assert p.resolve(strict=True)==p and p.stat().st_uid==0 and p.stat().st_mode&0o777==0o700
def install(h,b,drain,accepted):
    v=Path("/var/lib/jetstreamer")
    name="epoch256-r2-write-preflight"
    assert not os.path.lexists(ACCOUNT)
    assert simple(SEALER)["sha256"]==SEALER_SHA
    assert simple(b["artifact"]["path"])==b["artifact"]
    plan=dict(schema="jetstreamer-sealed-deployment-plan-v1",destination=str(ACCOUNT),
              members=[dict(name=name,source=b["artifact"]["path"],sha256=b["artifact"]["sha256"],mode=0o555)])
    pr=publish(BASE/"helper-runtime-plan.json",plan)
    subprocess.run([str(SEALER),pr["path"],"--plan-sha256",pr["sha256"],"--self-sha256",SEALER_SHA],check=True,timeout=120)
    seal=simple(ACCOUNT/"deployment-seal-receipt.json")
    r=h["bound"](seal)
    assert r["schema"]=="jetstreamer-sealed-deployment-receipt-v1" and r["sealer_sha256"]==SEALER_SHA
    assert r["plan_sha256"]==pr["sha256"] and r["destination"]==str(ACCOUNT)
    assert all(r[k] is False for k in ("publication_authorized","replay_launch_authorized","r2_mutations","remote_mutations"))
    path=ACCOUNT/name
    assert r["members"]==[dict(plan["members"][0],bytes=path.stat().st_size,mode="0555")]
    artifact=simple(path)
    assert artifact["sha256"]==b["artifact"]["sha256"] and path.stat().st_mode&0o777==0o555
    create(ACCOUNT/"output")
    create(ACCOUNT/"state")
    # Preserve the compiler record and publish a separate deployed-path record.
    # The compiled SHA, tests, source hashes, launch and original PID 1 drain
    # are checked before and after the path translation.
    q=h["bound"](accepted)
    d=h["bound"](drain)
    assert d["build"]==q["native_build"] and h["bound"](q["native_build"])==b
    assert q["artifact"]==b["artifact"] and d["launch"]==q["launch"]
    deployed=publish(ACCOUNT/"output/build.json",dict(b,
        schema="foundation-epoch256-deployed-write-helper-build-v1",
        artifact=artifact,build_output=q["native_build"],compiler_acceptance=accepted,installation=seal))
    custody=publish(ACCOUNT/"verified-drain.json",dict(d,build=deployed,compiler_drain=drain))
    verified=publish(ACCOUNT/"accepted-build.json",dict(q,
        schema="foundation-epoch256-write-helper-acceptance-v1",
        artifact=artifact,build=deployed,drain=custody,compiler_acceptance=accepted,installation=seal))
    assert Path(verified["path"]).stat().st_mode&0o777==0o400
    assert simple(path)==artifact and simple(q["artifact"]["path"])==q["artifact"]
    assert h["bound"](verified)["source_hashes"]==h["bound"](deployed)["source_hashes"]
    publish(BASE/"helper-installed.json",dict(
        installation=seal,compiler_acceptance=accepted,compiler_drain=drain,
        deployed_acceptance=verified,deployed_drain=custody,preflight_started=False,
        publication_authorized=False))
    print(json.dumps({"access_acceptance":verified,"preflight_started":False}),flush=True)
def check_helper(h,helper):
    h["drained"](helper["unit"])
    bundle=h["bound"](simple(BASE/"helper-installed.json"))
    approved=h["bound"](bundle["deployed_acceptance"])
    assert approved["artifact"]==simple(ACCOUNT/"epoch256-r2-write-preflight")
    assert approved["installation"]==bundle["installation"]==simple(ACCOUNT/"deployment-seal-receipt.json")
    assert approved["source_revision"]==ACCESS_REV and approved["tests_passed"] and not approved["publication_authorized"]
    assert approved["drain"]==bundle["deployed_drain"]==simple(ACCOUNT/"verified-drain.json")
    original=h["bound"](bundle["compiler_acceptance"])
    drain=h["bound"](bundle["compiler_drain"])
    assert drain["physically_drained"] and drain["pid1_success"]==approved["pid1_success"]==original["pid1_success"]
    assert drain["invocation_id"]==original["invocation_id"]==approved["invocation_id"]
    assert original["artifact"]["sha256"]==approved["artifact"]["sha256"]
    assert original["source_hashes"]==approved["source_hashes"]
def pid1(h,drain):
    unit=drain['unit']
    h['drained'](unit)
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    assert h['clean_success'](unit,drain['invocation_id'],boot)==drain['pid1_success']



def release_record(acceptance,native):
    return dict(schema='foundation-private-verification-roster-release-v1',build=acceptance,
        roster=native['artifact'],source_revision=native['source_revision'],
        producer_admitted=False,publication_authorized=False)


def checked_members(h,role,row,sealed):
    members=S['seal'](role,row,sealed[role],h['bound'])
    for binding in members.values():
        assert h['reference'](binding['path'])==binding
    return members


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



def output(kit,create=False):
    assert kit in {K['kit'](role) for role in ROLES} and kit.resolve(strict=True)==kit
    child=kit/'output'
    if create:fresh_dir(child)
    assert child.resolve(strict=True)==child and child.is_dir()
    assert child.lstat().st_uid==child.lstat().st_gid==0 and stat.S_IMODE(child.lstat().st_mode)==0o700
    assert not list(child.iterdir())


def seal(h):
    prepared,_=current(h)
    assert simple(SEALER)['sha256']==SEALER_SHA
    rows={}
    for role in ROLES:
        row=prepared[role];kit=K['kit'](role)
        assert not os.path.lexists(kit)
        subprocess.run([str(SEALER),row['plan']['path'],'--plan-sha256',row['plan']['sha256'],
                        '--self-sha256',SEALER_SHA],check=True,timeout=120)
        sealed=dict(row,seal=simple(kit/'deployment-seal-receipt.json'),sealed=True)
        rows[role]=sealed
        checked_members(h,role,row,rows)
        output(kit,create=True)
    assert prepared==current(h)[0]
    return publish(BASE/'sealed-kits.json',rows)


def accepted(h,role,rows,sealed):
    row=rows[role]
    members=checked_members(h,role,row,sealed)
    directory=K['kit'](role)
    ref=simple(directory/'accepted-build.json');drain=simple(directory/'verified-drain.json')
    body=h['bound'](ref)
    admitted,proof=S['receipt'](role,ref,body,drain,h['bound'],directory,K['revision'](role))
    S['fields'](role,row,body,h['bound'](row['donor_acceptance']))
    assert admitted['actor']==members['build.py'] and admitted['source']==members['sources.json']
    assert admitted['roster_release']==S['PRIOR_RELEASE'] and admitted['deployment_plan']==row['plan']
    assert simple(body['artifact']['path'])==body['artifact']
    pid1(h,h['bound'](drain))
    if role=='native':
        assert h['bound'](simple(directory/'native-roster-release.json'))==release_record(ref,body)
    return ref,body,drain


def registry_for_fleet(h,rows,previous):
    old=S['previous'](h['bound'])
    ref,body,_=previous['native']
    release=simple(K['kit']('native')/'native-roster-release.json')
    document=S['registry'](h['bound'](old['registry']),old,ref,body,release,rows['native']['additional_tests'])
    assert len(document['selectors'])==266 and document['compiled_input_count']==374
    p=K['kit']('fleet')/'native-registry-tests.json'
    if not os.path.lexists(p):publish(p,document)
    assert h['bound'](simple(p))==document
    return simple(p)


def compile_roles(h,roles,report,completed):
    assert len(report)==2
    submitted=S['pin'](*report)
    sealed=h['bound'](simple(BASE/'sealed-kits.json'))
    assert set(sealed)==set(ROLES)
    initial,_=current(h)
    checked_members(h,'helper',initial['helper'],sealed)
    controls=runpy.run_path(str(K['kit']('helper')/'current266.py'))['A']
    refs=controls['arguments'](*ACTIVE,completion253=completed)
    options=['--completed-report',*report]
    if completed:options+=['--completion253',completed]
    for name,value in zip(controls['KEYS'],ACTIVE,strict=True):options+=['--'+name.replace('_','-'),value]
    result={}
    for role in sequence(roles):
        rows,policy=current(h)
        row=rows[role]
        directory=K['kit'](role)
        members=checked_members(h,role,row,sealed)
        earlier={r:accepted(h,r,rows,sealed) for r in ROLES[:ROLES.index(role)]}
        for name in ('admission.json','accepted-build.json','launch.json','verified-drain.json','native-roster-release.json'):
            assert not os.path.lexists(directory/name)
        if role=='helper':assert not os.path.lexists(ACCOUNT)
        else:check_helper(h,rows['helper'])
        if role=='fleet':registry=registry_for_fleet(h,rows,earlier)
        output(directory)
        subprocess.run(['/usr/bin/python3','-IB',str(directory/'admit.py'),*options,
                        '--deployment-plan',row['plan']['path'],row['plan']['sha256']],check=True)
        launch=simple(directory/'launch.json');l=h['bound'](launch);iid=l['owner']['InvocationID']
        cursor=wait(h,row['unit'],iid,row['maximum_seconds'])
        build=simple(directory/'output/build.json');b=h['bound'](build)
        assert b['admission']==l['admission']==simple(directory/'admission.json')
        assert b['invocation_id']==iid and b['artifact']==simple(b['artifact']['path'])
        admission=h['bound'](l['admission'])
        assert admission['actor']==members['build.py'] and admission['source']==members['sources.json']
        assert admission['roster_release']==S['PRIOR_RELEASE'] and admission['unit']==row['unit']
        assert admission['completed_report']==submitted and admission['controls']==refs
        assert admission['fit']['activation']['staged253']==refs['staged']
        assert admission['control_pair']['scope_bindings']==S['previous'](h['bound'])
        assert admission['deployment_plan']==row['plan'] and admission['private_tmpfs_included_in_memory_max'] is True
        body=S['accept'](role,b,admission['source'],launch,build,cursor)
        S['fields'](role,row,body,h['bound'](row['donor_acceptance']))
        if role=='fleet':
            assert body['native_registry_test_prerequisite']==registry
            assert body['per_depfile_source_hashes'][S['LIB']]==earlier['native'][1]['per_depfile_source_hashes'][S['LIB']]
        if role=='helper':
            spec=h['bound'](admission['source'])
            assert spec==K['helper_description']() and b['manifest_sha256']==K['MANIFEST_SHA']
            assert b['schema']=='foundation-epoch256-write-helper-build-v1' and b['donor']==spec['donor'] and b['recipe']==spec['recipe']
            assert 'test result: ok. 16 passed; 0 failed; 0 ignored;' in b['suite']
        assert current(h)==(rows,policy)
        drain=publish(directory/'verified-drain.json',dict(unit=row['unit'],invocation_id=iid,launch=launch,build=build,
            pid1_success=cursor,physically_drained=True,publication_authorized=False))
        path=directory/'accepted-build.json'
        S['receipt'](role,S['pin'](path,S['digest'](body)),body,drain,h['bound'],directory,K['revision'](role))
        acceptance=publish(path,body)
        if role=='native':publish(directory/'native-roster-release.json',release_record(acceptance,body))
        assert accepted(h,role,rows,sealed)==(acceptance,body,drain)
        if role=='helper':
            install(h,b,drain,acceptance)
            check_helper(h,row)
        result[role]=dict(acceptance=acceptance,drain=drain)
    return result


def finish(h):
    rows,policy=current(h)
    b={k:simple(BASE/name) for k,name in [('prepared','prepared-kits.json'),('sealed','sealed-kits.json'),
                                      ('source_policy','source-policy.json')]}
    b['donor_controls']=S['PRIOR_REF']
    old=S['previous'](h['bound'])
    b['collector']=old['collector'];b['drains']=dict(collector=old['drains']['collector'])
    for role in ROLES:b[role],_,b['drains'][role]=accepted(h,role,rows,h['bound'](b['sealed']))
    check_helper(h,rows['helper'])
    b['access']=simple(ACCOUNT/'accepted-build.json')
    b['registry']=simple(K['kit']('fleet')/'native-registry-tests.json')
    b['roster_release']=simple(K['kit']('native')/'native-roster-release.json')
    tip=origin()
    S['validate_controls'](b,h['bound'],git,tip)
    assert origin()==tip
    record=dict(schema=S['SCHEMA'],private=S['PRIVATE'],restored=S['RESTORED'],scope_bindings=b,
                admission_issued=False,publication_authorized=False)
    return publish(BASE/'qualified-controls.json',record)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('steps',nargs='+',choices=('prepare','seal',*ROLES,'finish'))
    p.add_argument('--completion253')
    p.add_argument('--completed-report',nargs=2)
    args=p.parse_args(argv)
    assert __debug__ and os.geteuid()==0 and simple(COMMON)['sha256']==COMMON_SHA
    h=runpy.run_path(str(COMMON))
    if args.steps in (['prepare'],['seal'],['finish']):
        assert args.completion253 is args.completed_report is None
        return {'prepare':prepare,'seal':seal,'finish':finish}[args.steps[0]](h)
    assert args.completed_report
    return compile_roles(h,sequence(args.steps),args.completed_report,args.completion253)


if __name__=='__main__':
    print(json.dumps(main(),sort_keys=True))
