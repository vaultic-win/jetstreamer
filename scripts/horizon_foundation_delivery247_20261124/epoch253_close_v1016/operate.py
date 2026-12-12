"""Root-sequenced E253 terminal tool qualification. No delivery or replay actions."""
from pathlib import Path
from io import BytesIO
import ast,hashlib,json,os,re,runpy,stat,subprocess,sys,time
V=Path('/var/lib/jetstreamer')
BASE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/253-full-terminal-v1016-dec12-v1')
KIT=V/'horizon253-terminal-build-dec12-v1'
UNIT='qa-foundation-253-terminal-build-dec12-v1.service'
PLAN='83ee912bf0e3aa9d828298ab8ba807d68a4d9eac21350a8cbc1c750ad73edbde'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation253-close-v1015-dec12')
REV='a319a73e36140e5482b04d296613a0a952eb1682'
OPERATOR=Path('/home/ubuntu/.jetstreamer-private/foundation253-qualifier-v1016-dec12/scripts/horizon_foundation_delivery247_20261124/epoch253_close_v1016')
RELEASE=V/'horizon-joint-264-229-v1012-dec12-v3-native/native-roster-release.json'
SHA_V3='849e62dbc868a737d73cfa2c35c1ec774a8d6bc5fd3f1e5543315bbc2a77f387'
ACCEPTED=V/'horizon256-terminal-build-dec12-v2/accepted-build.json'
PRIOR_SHA='75862255e7c3229efbfb2d612b3c66153c8a0cb2c33adf36481577a1ccd283d2'
PRIOR_DRAIN='647602e366d8a659a62821f0fb3a777fa9541b3d81c90bd3cacdb34d638662ba'
COMMON=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
SEALER=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
TOOL=V/'horizon253-commit-source-v1'
BIN='horizon-epoch253-commit-source'
GIT=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]

def ref(p):
    p=Path(p);s=p.lstat()
    assert p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o222,p
    with p.open('rb') as stream:return dict(path=str(p),sha256=hashlib.file_digest(stream,'sha256').hexdigest())

def read(p,digest=None):
    p=Path(p);r=ref(p)
    assert digest is None or r['sha256']==digest,(p,digest)
    result=json.loads(p.read_bytes());assert ref(p)==r
    return result

def git(*args):
    return subprocess.check_output([*GIT,*args])

def blobs(revision,mapping):
    requests=''.join(f'{revision}:{p}\n' for p in mapping)
    raw=subprocess.check_output([*GIT,'cat-file','--batch'],input=requests.encode())
    stream=BytesIO(raw)
    for path,digest in mapping.items():
        oid,kind,n=stream.readline().split()
        assert kind==b'blob' and hashlib.sha256(stream.read(int(n))).hexdigest()==digest,path
        assert stream.read(1)==b'\n'
    assert not stream.read()

def check_donor(source):
    accepted=read(ACCEPTED,PRIOR_SHA)
    assert accepted['verified_drain']==ref(ACCEPTED.with_name('verified-drain.json'))
    drain=read(accepted['verified_drain']['path'],PRIOR_DRAIN)
    assert drain['build']==accepted['native_build'] and drain['launch']==accepted['launch']
    assert drain['physically_drained'] and drain['pid1_success']==accepted['pid1_success']
    assert drain['invocation_id']==accepted['invocation_id']=='e182532916e44aa2931c056f04ca88e2'
    assert accepted['tests_passed'] and not accepted['terminal_observed'] and not accepted['publication_authorized']
    old=ACCEPTED.parent
    assert accepted['inputs']==ref(old/'sources.json')
    desc=read(old/'sources.json','7368a31b69936d3293b72a7fb745f108b25c2fb4e68815e638d22f0d9fc6c242')
    assert accepted['commands']==desc['compiler_commands'] and accepted['source_hashes']==desc['source_hashes']
    assert accepted['dependencies']==desc['dependencies'] and accepted['rustc']==desc['compiler']
    moved=json.loads(json.dumps(desc).replace(desc['checkout'],str(TREE)).replace(desc['output_directory'],str(KIT/'output')))
    assert source['compiler_commands'][:4]==moved['compiler_commands']
    assert source['donor_static_command']==moved['static_command']
    for field in ('normal_tests','additional_exact_tests','source_hashes'):
        for key,row in moved[field].items():
            assert source[field][key]==row
    for field in ('compiler','dependencies','prior_evidence','prior_cargo_profiles','features','rustflags','locked_registry_packages'):
        assert source[field]==moved[field]
    assert len(source['compiler_commands'])==6 and len(source['source_hashes'])==27 and len(source['dependencies'])==36
    assert len(source['normal_tests'][BIN]['must_pass'])==13
    assert len(set(t['must_pass'] for t in source['additional_exact_tests'].values()))==3
    return dict(acceptance=ref(ACCEPTED),verified_drain=accepted['verified_drain'])


def inputs(root):
    assert root==OPERATOR or root==BASE
    data=(root/'plan.json').read_bytes()
    assert hashlib.sha256(data).hexdigest()==PLAN
    plan=json.loads(data)
    assert plan['destination']==str(KIT) and len(plan['members'])==4
    bodies={'plan.json':data}
    for m in plan['members']:
        name=m['name']
        assert m['source']==str(BASE/name) and m['mode']==0o444
        src=(TREE/'tools'/BIN/'qualification-plan.json') if root==OPERATOR and name=='sources.json' else root/name
        assert src.resolve(strict=True)==src and src.stat().st_nlink==1
        content=src.read_bytes()
        assert hashlib.sha256(content).hexdigest()==m['sha256']
        bodies[name]=content
    assert set(bodies)=={'admit.py','build.py','sources.json','joint_gate.py','plan.json'}
    return bodies


def prepare():
    assert Path(__file__).resolve()==OPERATOR/'operate.py'
    files=inputs(OPERATOR)
    files['operate.py']=Path(__file__).read_bytes()
    for name,body in files.items():
        if name!='sources.json':
            assert git('show','origin/account-updates:'+str((OPERATOR/name).relative_to(OPERATOR.parents[2])))==body
    source=json.loads(files['sources.json'])
    blobs(REV,source['source_hashes'])
    blobs('origin/account-updates',source['source_hashes'])
    check_donor(source)
    BASE.mkdir(mode=0o700)
    for name,body in files.items():
        with (BASE/name).open('xb') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
        assert ref(BASE/name)['sha256']==hashlib.sha256(body).hexdigest()
    fd=os.open(BASE,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return dict(operator=ref(BASE/'operate.py'),plan=ref(BASE/'plan.json'),source_revision=REV,compiler_started=False)


def source_review():
    assert Path(__file__).resolve()==BASE/'operate.py'
    assert git('rev-parse','HEAD').decode().strip()==REV and not git('status','--porcelain')
    origin=git('rev-parse','origin/account-updates').decode().strip()
    bodies=inputs(BASE)
    for name,body in dict(bodies,**{'operate.py':Path(__file__).read_bytes()}).items():
        assert ref(BASE/name)['sha256']==hashlib.sha256(body).hexdigest()
        if name!='sources.json':
            assert git('show',origin+':'+str((OPERATOR/name).relative_to(OPERATOR.parents[2])))==body
    source=read(BASE/'sources.json')
    assert source['checkout']==str(TREE) and source['output_directory']==str(KIT/'output')
    prior=check_donor(source)
    blobs(REV,source['source_hashes'])
    changed=git('diff','--name-status',REV+'^',REV).decode().splitlines()
    assert len(changed)==12 and all(a.startswith('A\ttools/'+BIN+'/') for a in changed)
    added={s.split('\t')[1]:hashlib.sha256(git('show',REV+':'+s.split('\t')[1])).hexdigest() for s in changed}
    current={**source['source_hashes'],**added}
    blobs(origin,current)
    gate=runpy.run_path(str(BASE/'joint_gate.py'))
    proof=gate['sources'](TREE)
    assert proof['checked_source']==origin and proof['release']==ref(RELEASE)
    assert ref(RELEASE)['sha256']==SHA_V3 and proof['compiled_unique']==852
    assert git('rev-parse','origin/account-updates').decode().strip()==origin
    assert ref(COMMON)['sha256']==COMMON_SHA and ref(SEALER)['sha256']==SEALER_SHA
    return dict(origin=origin,source_revision=REV,release=proof['release'],fleet=proof['controls']['fleet'],
        controls=proof,collector_donor=prior,publication_checked=True,published_input_count=len(current))


def seal(plan_path,digest,destination,create):
    plan=read(plan_path,digest)
    assert plan['schema']=='jetstreamer-sealed-deployment-plan-v1' and plan['destination']==str(destination)
    if create and not destination.exists():
        subprocess.run([str(SEALER),str(plan_path),'--plan-sha256',digest,'--self-sha256',SEALER_SHA],check=True,timeout=120)
    receipt=destination/'deployment-seal-receipt.json'
    info=read(receipt)
    assert info['schema']=='jetstreamer-sealed-deployment-receipt-v1' and info['destination']==str(destination)
    assert info['plan_sha256']==digest and info['sealer_sha256']==SEALER_SHA
    assert all(info[k] is False for k in ['publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'])
    members={row['name']:row for row in info['members']}
    assert len(members)==len(info['members'])==len(plan['members'])
    for row in plan['members']:
        p=destination/row['name']
        assert ref(p)['sha256']==row['sha256'] and stat.S_IMODE(p.stat().st_mode)==row['mode']
        assert p.stat().st_nlink==1 and members[p.name]==dict(row,mode=f"{row['mode']:04o}",bytes=p.stat().st_size)
    return ref(receipt)

def check_envelope(folder):
    h=runpy.run_path(str(folder/'admit.py'))
    assert (h['KIT'],h['UNIT'],h['CPUS'],h['RAM'],h['DISK'],h['DURATION'])==(KIT,UNIT,{20,21,22,23},4<<30,512<<20,180)
    assert h['RELEASE']==RELEASE and ref(RELEASE)['sha256']==SHA_V3
    actor=runpy.run_path(str(folder/'build.py'))
    assert (actor['KIT'],actor['UNIT'],actor['TREE'],actor['REV'])==(KIT,UNIT,TREE,REV)
    assert actor['RELEASE']==SHA_V3 and ref(folder/'sources.json')['sha256']==actor['PLAN']
    actor['verify'](read(folder/'sources.json'))

def finish(h,proof,kit_seal):
    launch=ref(KIT/'launch.json');owner=read(launch['path'])
    iid=owner['owner']['InvocationID'];assert re.fullmatch('[0-9a-f]{32}',iid)
    assert owner['admission']==ref(KIT/'admission.json') and owner['owner']['AllowedCPUs']=='20-23'
    admission=read(KIT/'admission.json')
    assert admission['unit']==UNIT and admission['roster_release']==ref(RELEASE)
    assert admission['source']==ref(KIT/'sources.json') and admission['actor']==ref(KIT/'build.py')
    h['drained'](UNIT)
    cursor=h['clean_success'](UNIT,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
    build=ref(KIT/'output/build.json');b=read(build['path']);m=read(KIT/'sources.json')
    assert b['admission']==owner['admission'] and b['invocation_id']==iid
    assert b['source_revision']==REV and b['source_hashes']==m['source_hashes']
    assert b['commands']==m['compiler_commands'] and b['dependencies']==m['dependencies'] and b['rustc']==m['compiler']
    assert b['inputs']==admission['source'] and b['tests_passed'] and not b['publication_authorized'] and not b['terminal_observed']
    for label,row in m['normal_tests'].items():
        text=b['normal_tests'][label]
        assert '0 failed; 1 ignored;' in text and all('test '+name+' ... ok' in text.splitlines() for name in row['must_pass'])
    for row in m['additional_exact_tests'].values():
        k=row['must_pass'];text=b['additional_exact_tests'][k]
        assert '1 passed; 0 failed; 0 ignored;' in text and 'test '+k+' ... ok' in text.splitlines()
    assert b['static_custody']['state']=='static-custody-verified' and b['static_custody']['terminal_checked'] is False
    assert b['artifact']==ref(KIT/'output'/BIN)
    assert b['schema']=='foundation-epoch253-terminal-compiler-v1'
    assert b['static_custody']['epoch']==253 and b['static_custody']['control_count']==17
    assert b['donor_static_custody']==read(ACCEPTED,PRIOR_SHA)['static_custody']
    assert len(b['additional_exact_tests'])==3 and len(b['artifacts'])==len(b['compiled_depfiles'])==6
    assert admission['joint_gate']==ref(KIT/'joint_gate.py') and admission['fit']['cpus']==[20,21,22,23]
    assert admission['fit']['siblings']==[84,85,86,87] and admission['duration_seconds']==180
    for a in b['artifacts'].values():assert a==ref(a['path'])
    check_envelope(KIT)
    after=source_review()
    assert proof['source_revision']==after['source_revision'] and proof['release']==after['release']
    save=h['publish']
    drain=save(KIT/'verified-drain.json',dict(unit=UNIT,invocation_id=iid,launch=launch,build=build,
        pid1_success=cursor,physically_drained=True,publication_authorized=False))
    result=dict(b,verified_drain=drain,launch=launch,native_build=build,pid1_success=cursor,compiler_kit=kit_seal,origin_review=after)
    acceptance=save(KIT/'accepted-build.json',result)
    return dict(acceptance=acceptance,drain=drain,artifact=b['artifact'],publication_authorized=False)

def install(h):
    accepted=ref(KIT/'accepted-build.json');b=read(accepted['path'])
    assert b['source_revision']==REV and b['tests_passed'] and b['pid1_success']
    assert b['verified_drain']==ref(KIT/'verified-drain.json') and read(KIT/'verified-drain.json')['physically_drained']
    assert b['artifact']==ref(KIT/'output'/BIN) and b['terminal_observed'] is False
    entries=[(BIN,b['artifact'],0o555),('accepted-build.json',accepted,0o444),('verified-drain.json',b['verified_drain'],0o444)]
    plan=h['publish'](BASE/'tool-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(TOOL),
        members=[dict(name=n,source=r['path'],sha256=r['sha256'],mode=mode) for n,r,mode in entries]))
    receipt=seal(plan['path'],plan['sha256'],TOOL,True)
    return h['publish'](BASE/'tool-installed.json',dict(artifact=ref(TOOL/BIN),acceptance=accepted,
        verified_drain=b['verified_drain'],seal=receipt,publication_authorized=False,terminal_observed=False))

def main():
    assert __debug__ and os.geteuid()==0
    if sys.argv[1:]==['prepare']:
        print(json.dumps(prepare(),sort_keys=True))
        return
    assert sys.argv[1:] in (['seal'],['finish'],['install']) or len(sys.argv)==4 and sys.argv[1]=='qualify'
    action=sys.argv[1];proof=source_review()
    h=runpy.run_path(str(COMMON))
    kit_seal=seal(BASE/'plan.json',PLAN,KIT,action=='seal')
    check_envelope(KIT)
    if action=='seal':
        out=KIT/'output'
        if not out.exists():out.mkdir(mode=0o700)
        assert out.resolve()==out and out.stat().st_uid==0 and stat.S_IMODE(out.stat().st_mode)==0o700 and not list(out.iterdir())
        assert not (KIT/'launch.json').exists() and not (KIT/'admission.json').exists()
        result=h['publish'](BASE/'sealed-kit.json',dict(proof=proof,seal=kit_seal,compiler_started=False))
    else:
        assert read(BASE/'sealed-kit.json')['seal']==kit_seal
        if action=='install':
            result=install(h)
        else:
            if action=='qualify':
                assert not any((KIT/n).exists() for n in ['admission.json','launch.json','accepted-build.json'])
                subprocess.run(['/usr/bin/python3','-IB',str(KIT/'admit.py'),*sys.argv[2:]],check=True)
                deadline=time.monotonic()+210
                while h['props'](UNIT,'ActiveState')['ActiveState'] in ('active','activating','deactivating'):
                    assert time.monotonic()<deadline
                    time.sleep(2)
            result=finish(h,proof,kit_seal)
    print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
