"""Bind the actual accepted pair, preserved historical inputs and exact published source."""
from datetime import datetime
from io import BytesIO
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import stat
import subprocess

V = Path('/var/lib/jetstreamer')
HERE = Path(__file__).resolve().parent
REPO = Path('/home/ubuntu/.jetstreamer-private/foundation229-sixth-qualification-v1000-dec12')
REL = 'scripts/horizon_foundation_delivery247_20261124/epoch229_98989675_worker'
SOURCE = '2c41352a89e42f26d0ee0a344e36763aa760de70'
BASE = 'c2b40c0c8b6cc69a09db9f0c390fb4f9e0210aec'
BRIDGE = 'c82ddb08dad66e12141996ca969a38964c80abb45e155b2c4bbcd76b86446b43'
PREVIOUS = '1b5fab77c97bf2e0213abb00628e14124dda63c0'
E212 = 'horizon212-91677935-controls-retained-v998-dec12-v1-'
OLD = '34e5dca041e304b1cd86156b13f59461df7dcf13'
DIAGNOSTICS = Path('/home/ubuntu/.codex/diagnostics')
RELEASE = dict(path=str(V/(E212+'native')/'native-roster-release.json'),
               sha256='4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111')
ACCEPTED = {k: dict(path=str(V/(E212+k)/'accepted-build.json'),sha256=h) for k,h in {
    'native':'b20f4ee2258afbd0db0e921892209a3f3399117a78b112a9e5e6b1c67a4ccd6f',
    'fleet':'0c653b674e8d7b8c2f54e1b8482087207cb264dee101092f3ea50f675cd25d0d',
    'collector':'c81ebca59a25c94c5865e98e3cd6c28eccd5fed114627279306c97101c93c6b1',
}.items()}
SHARED = V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
SHARED_SHA = 'c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
MODULE = 'tools/singleton211-launch/src/native262/foundation_roster.rs'
SIBLING = MODULE[:-3]+'_delivery256.rs'
ACTOR = MODULE[:-3]+'/publication256.rs'
ADDITIONAL = {'native262::foundation_roster::publication256::tests::'+s for s in (
    'exact_sync', 'exact_reader', 'committed_only', 'correct_sample', 'publisher_only',
    'missing_only', 'exact_capacity', 'matched_playback', 'whole_readback', 'current_build')}
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ref(path):
    p = Path(path)
    before = p.lstat()
    assert p.resolve(strict=True)==p and stat.S_ISREG(before.st_mode), p
    with p.open('rb') as f:
        assert os.path.samestat(before,os.fstat(f.fileno()))
        value = hashlib.file_digest(f,'sha256').hexdigest()
        for name in ('st_dev','st_ino','st_size','st_mode','st_uid','st_gid','st_nlink','st_ctime_ns','st_mtime_ns'):
            assert getattr(before,name)==getattr(os.fstat(f.fileno()),name)==getattr(p.lstat(),name),p
    return dict(path=str(p),sha256=value)


def file(binding):
    p = Path(binding['path'])
    s = p.lstat()
    assert s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222,p
    assert ref(p)==binding,p
    return p


def bound(binding):
    data = file(binding).read_bytes()
    assert sha(data)==binding['sha256']
    return json.loads(data)


def git(*args, request=None):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(REPO),
                                  '-C',str(REPO),*args],input=request,timeout=120)


def origin():
    tip = git('rev-parse','refs/remotes/origin/account-updates^{commit}').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',tip)
    remote = subprocess.check_output(['runuser','-u','ubuntu','--','git','--no-replace-objects','-C',
        '/home/ubuntu/workspace/jetstreamer','ls-remote','origin','refs/heads/account-updates'],timeout=90)
    assert remote.split()==[tip.encode(),b'refs/heads/account-updates']
    return tip


def blobs(revision,mapping):
    assert re.fullmatch('[0-9a-f]{40}',revision) and mapping
    assert all(not Path(p).is_absolute() and '..' not in Path(p).parts and '\n' not in p for p in mapping)
    request = ''.join(revision+':'+p+'\n' for p in mapping).encode()
    f = BytesIO(git('cat-file','--batch',request=request))
    for p,digest in mapping.items():
        oid,kind,n = f.readline().split()
        assert kind==b'blob' and sha(f.read(int(n)))==digest,p
        assert f.read(1)==b'\n'
    assert f.read()==b''


def bridge():
    data = (HERE/'bridge.json').read_bytes()
    assert sha(data)==BRIDGE
    b=json.loads(data)
    assert b['core']==SOURCE and b['base']==BASE and len(b['paths'])==9
    return b['paths']


def provenance(tip,operator_revision,operator_sources,rows):
    for rev in (SOURCE,PREVIOUS,operator_revision):
        assert re.fullmatch('[a-f0-9]{40}',rev)
        git('merge-base','--is-ancestor',rev,tip)
    blobs(operator_revision,operator_sources)
    blobs(tip,operator_sources)
    relocation = bridge()
    assert set(git('diff','--diff-filter=M','--name-only',BASE,SOURCE).decode().splitlines())==set(relocation)
    original={p:r['original'] for p,r in relocation.items()}
    candidate={p:r['compiled'] for p,r in relocation.items()}
    published={r['published']:r['compiled'] for p,r in relocation.items()}
    assert len(published)==9 and all(r['published']==REL+'/candidate-bytes/'+p+'.blob' for p,r in relocation.items())
    blobs(BASE,original)
    blobs(SOURCE,candidate)
    blobs(tip,original|published)
    files={r['file']:r['sha256'] for r in rows}
    assert len(files)==len(rows) and all(files[p]==candidate[p] for p in set(files)&set(candidate))
    blobs(SOURCE,files)
    blobs(tip,{p:v for p,v in files.items() if p not in candidate})
    assert git('rev-parse','origin/account-updates').decode().strip()==tip


def selector_outputs(build):
    checks=build['additional_exact_tests']
    assert checks
    for name,output in checks.items():
        lines=output.splitlines()
        assert lines.count('running 1 test')==lines.count('test '+name+' ... ok')==1,name
        results=[s for s in lines if s.startswith('test result:')]
        assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;'),name


def physical_success(unit,iid,cursor):
    assert ref(SHARED)['sha256']==SHARED_SHA
    helper=runpy.run_path(str(SHARED))
    helper['drained'](unit)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    assert cursor==helper['clean_success'](unit,iid,boot)


def build_proof(kind,acceptance,success):
    directory=Path(acceptance['path']).parent
    assert directory.parent==V and acceptance['path']==str(directory/'accepted-build.json')
    b=bound(acceptance)
    assert b['tests_passed'] is True and b['publication_authorized'] is False
    selector_outputs(b)
    binaries={'native':'horizon-native262-foundation-roster','fleet':'jetstreamer-r2','collector':'horizon266-overlap-compare'}
    assert file(b['artifact'])==directory/'output'/binaries[kind]
    assert b['launch']==ref(directory/'launch.json') and b['native_build']==ref(directory/'output/build.json')
    launch=bound(b['launch'])
    assert launch['admission']==ref(directory/'admission.json')
    admission=bound(launch['admission'])
    build=bound(b['native_build'])
    drain=bound(ref(directory/'verified-drain.json'))
    unit=admission['unit']
    assert unit=='qa-foundation-'+directory.name.removeprefix('horizon')+'.service'
    assert drain['launch']==b['launch'] and drain['build']==b['native_build']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    own=launch['owner']
    assert own['ControlGroup']=='/system.slice/'+unit and int(own['MainPID'])>1
    iid=b['invocation_id']
    assert re.fullmatch('[a-f0-9]{32}',iid) and int(iid,16)
    assert iid==drain['invocation_id']==own['InvocationID']==build['invocation_id'] and drain['unit']==unit
    assert drain['pid1_success']==b['pid1_success'] and b['pid1_success']
    assert build['artifact']==b['artifact'] and build['admission']==launch['admission']
    if kind!='collector':
        assert b['admission']==launch['admission'] and b['inputs']==ref(directory/'sources.json')
        assert bound(b['inputs'])['source_revision']==b['source_revision']
        assert all(b[k]==build[k] for k in ('artifact','invocation_id','admission','additional_exact_tests',
            'source_revision','source_hashes','per_depfile_source_hashes','publication_authorized','tests_passed'))
    else:
        assert acceptance==ACCEPTED['collector']
    success(unit,iid,b['pid1_success'])
    return b


def upgraded(kind,prior,current,module,actor):
    def overlay(source):
        assert not ({ACTOR,SIBLING}&set(source))
        if MODULE not in source:
            return source
        assert source[MODULE]!=module
        return source|{MODULE:module,ACTOR:actor}
    assert all(re.fullmatch('[a-f0-9]{64}',s) and int(s,16) for s in (module,actor))
    assert current['source_hashes']==overlay(prior['source_hashes'])
    assert current['per_depfile_source_hashes']=={
        p:overlay(v) for p,v in prior['per_depfile_source_hashes'].items()}
    required=set(prior['additional_exact_tests'])|(ADDITIONAL if kind=='native' else set())
    assert set(current['additional_exact_tests'])==required
    selector_outputs(current)


def release_fields(release,proof,native,fleet,registry):
    assert release['schema']=='foundation-private-verification-roster-release-v1'
    assert release['producer_admitted'] is release['publication_authorized'] is False
    assert release['roster']==native['artifact'] and release['build']==registry['native_acceptance']
    assert registry['native_release']==proof and registry['native_launch']==native['launch']
    rev=release['source_revision']
    assert native['source_revision']==fleet['source_revision']==registry['native_source_revision']==rev
    assert re.fullmatch('[0-9a-f]{40}',rev)
    return rev


def controls(tip,selection=None,*,success=physical_success):
    previous={k:build_proof(k,item,success) for k,item in ACCEPTED.items()}
    retained={}
    for kind,b in previous.items():
        assert b['source_revision']==OLD
        for path,digest in b['source_hashes'].items():
            assert retained.setdefault(path,digest)==digest,path
    assert len(retained)==823
    git('merge-base','--is-ancestor',OLD,tip)
    blobs(OLD,retained)
    blobs(tip,retained)
    refs=dict(ACCEPTED)
    chosen=previous
    proof=RELEASE
    if selection:
        proof,refs['fleet']=selection
        assert proof!=RELEASE and refs['fleet']!=ACCEPTED['fleet']
        assert Path(proof['path']).name=='native-roster-release.json'
        refs['native']=bound(proof)['build']
        assert Path(proof['path']).with_name('accepted-build.json')==Path(refs['native']['path'])
        chosen={k:build_proof(k,refs[k],success) for k in ('native','fleet')}
    n,f=chosen['native'],chosen['fleet']
    r=bound(proof)
    registry_ref=f['native_registry_test_prerequisite']
    assert registry_ref==ref(Path(refs['fleet']['path']).with_name('native-registry-tests.json'))
    revision=release_fields(r,proof,n,f,bound(registry_ref))
    assert refs['native']==r['build']
    if selection:
        git('merge-base','--is-ancestor',OLD,revision)
        git('merge-base','--is-ancestor',revision,tip)
        module,actor=n['source_hashes'][MODULE],n['source_hashes'][ACTOR]
        for k in ('native','fleet'):
            upgraded(k,previous[k],chosen[k],module,actor)
            blobs(revision,chosen[k]['source_hashes'])
        blobs(revision,{SIBLING:module})
        blobs(tip,{MODULE:retained[MODULE],SIBLING:module,ACTOR:actor})
    else:
        assert revision==OLD
    return dict(accepted=refs,release=proof,published_tip=tip,source_revision=revision,
                checked_prior_inputs=len(retained),delivery_pair=bool(selection)),r


def report_fields(reference,c,obs,fleet,accepted,now):
    path=Path(reference['path'])
    match=re.fullmatch(r'horizon-foundation-seven-lane-v([0-9]+)',path.parent.name)
    assert path.parent.parent==DIAGNOSTICS and path.name=='completion.json' and match and int(match[1])>=1001
    assert c['controls']=={k:accepted[k] for k in ('native','fleet')}
    assert c['observer']['path']==str(DIAGNOSTICS/f'horizon-resume-observer-20261120-v{match[1]}.json')
    assert c['fleet']['path']==str(path.with_name('fleet.json'))
    assert (fleet['observer_receipt'],fleet['observer_sha256'])==(c['observer']['path'],c['observer']['sha256'])
    assert fleet['first_epoch']==201 and fleet['last_epoch']==300 and fleet['sampled_at_utc']==obs['recorded_at_utc']
    cad=obs['cadence']
    assert cad['observation_reason']=='routine' and cad['routine_minimum_interval_enforced'] is True
    assert cad['minimum_interval_seconds']==1800
    ts=lambda v:datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
    assert ts(cad['next_routine_observation_not_before_utc'])==ts(obs['recorded_at_utc'])+1800
    assert ts(obs['recorded_at_utc'])<=now
    return cad['next_routine_observation_not_before_utc']


def report(reference,accepted,now):
    c=bound(reference)
    return report_fields(reference,c,bound(c['observer']),bound(c['fleet']),accepted,now)


def seal(plan,plan_ref):
    assert file(dict(path=str(SEALER),sha256=SEALER_SHA))==SEALER
    assert bound(plan_ref)==plan
    destination=Path(plan['destination'])
    assert not os.path.lexists(destination)
    subprocess.run([str(SEALER),plan_ref['path'],'--plan-sha256',plan_ref['sha256'],
                    '--self-sha256',SEALER_SHA],check=True,timeout=120)
    return sealed(destination,plan_ref,plan)


def sealed(destination,plan_ref=None,plan=None):
    proof=ref(destination/'deployment-seal-receipt.json')
    receipt=bound(proof)
    assert receipt['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert receipt['destination']==str(destination) and receipt['sealer_sha256']==SEALER_SHA
    assert all(receipt[k] is False for k in ('publication_authorized','r2_mutations','remote_mutations','replay_launch_authorized'))
    rows=receipt['members']
    assert len({r['name'] for r in rows})==len(rows)
    if plan is not None:
        assert receipt['plan_sha256']==plan_ref['sha256']
        assert len(plan['members'])==len(rows)
        declared_members={r['name']:r for r in plan['members']}
        assert len(declared_members)==len(rows)
        for item in rows:
            declared=declared_members[item['name']]
            assert item==dict(declared,mode=f"{declared['mode']:04o}",bytes=item['bytes'])
    for row in rows:
        path=destination/row['name']
        assert path.parent==destination and path.name==row['name'] and ref(path)['sha256']==row['sha256']
        st=file(ref(path)).stat()
        assert st.st_size==row['bytes'] and stat.S_IMODE(st.st_mode)==int(row['mode'],8)
    return proof
