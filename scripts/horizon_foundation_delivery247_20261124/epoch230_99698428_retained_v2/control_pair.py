"""Exact E266 matched pair. Operational authentication is separate from metadata review."""
import datetime,hashlib,json,re,stat,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
CONTRACT=json.loads((HERE/'control-contract.json').read_bytes())
V=Path('/var/lib/jetstreamer')

def need(ok,message):
    if not ok:raise ValueError(message)
def sha_ok(s):return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None and int(s,16)!=0
def reference(path):
    p=Path(path);a=p.lstat();need(p.resolve()==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1,'canonical regular input')
    with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
    b=p.lstat();need((a.st_dev,a.st_ino,a.st_ctime_ns,a.st_size)==(b.st_dev,b.st_ino,b.st_ctime_ns,b.st_size),'input drift')
    return dict(path=str(p),sha256=d)
def bound(r):
    p=Path(r['path']);m=p.lstat();need(m.st_uid==0 and not m.st_mode&0o222 and m.st_size<=32<<20,'sealed metadata input')
    need(set(r)=={'path','sha256'} and sha_ok(r['sha256']) and reference(p)==r,'bound metadata digest')
    return json.loads(p.read_bytes())
def selectors(kind,build,mode):
    expected=set(CONTRACT['current']['selectors'][kind])
    if mode=='future':expected.update(CONTRACT['future']['new_selectors'][kind])
    need(set(build['additional_exact_tests'])==expected,'complete selector union')
    for name in expected:
        lines=build['additional_exact_tests'][name].splitlines()
        need(lines.count('running 1 test')==lines.count('test '+name+' ... ok')==1,'actual exact test '+name)
        results=[s for s in lines if s.startswith('test result:')]
        need(len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;'),'test result '+name)
    return expected

def validate_pair(mode,refs,docs):
    need(mode == 'current','exact accepted E266 control generation')
    policy=CONTRACT[mode];union=policy['union'];release=docs['release'];builds={k:docs[k] for k in ['native','fleet']}
    need(refs['release']['path']==str(V/(union+'-native')/'native-roster-release.json'),'native release generation')
    if mode=='current':
        for key,name in [('release','native_release.json'),('native','native-accepted-build.json'),('fleet','fleet-accepted-build.json'),('registry','registry.json')]:need(refs[key]==policy['references'][name],'current exact '+key)
    need(release['schema']=='foundation-private-verification-roster-release-v1' and release['source_revision']==policy['revision'],'release source revision')
    need(release['producer_admitted'] is release['publication_authorized'] is False,'release authority')
    need(release['build']==refs['native'] and release['roster']==builds['native']['artifact'],'release artifact/acceptance')
    for kind,b in builds.items():
        directory=V/(union+'-'+kind);unit='qa-foundation-'+directory.name.removeprefix('horizon')+'.service'
        i,l,a,d=[docs[kind+'_'+name] for name in ['inputs','launch','admission','drain']]
        need(refs[kind]['path']==str(directory/'accepted-build.json') and b['source_revision']==i['source_revision']==policy['revision'],'accepted source scope')
        need(b['tests_passed'] is True and b['publication_authorized'] is False and b['source_hashes'],'accepted tests and private authority')
        need(b['inputs']==refs[kind+'_inputs'] and b['launch']==refs[kind+'_launch'] and b['admission']==l['admission']==refs[kind+'_admission'],'compiler chain')
        need(b['invocation_id']==l['owner']['InvocationID']==d['invocation_id'] and re.fullmatch('[0-9a-f]{32}',b['invocation_id']) and int(b['invocation_id'],16),'compiler invocation')
        need(a['unit']==d['unit']==unit and d['build']==b['native_build'] and d['launch']==b['launch'],'PID1 scope chain')
        need(d['physically_drained'] is True and d['publication_authorized'] is False and d['pid1_success']==b['pid1_success'] and b['pid1_success'].startswith('s='),'physical drain receipt')
        need(Path(b['artifact']['path']).parent==directory/'output' and sha_ok(b['artifact']['sha256']),'compiled artifact')
        need(all(i['sources'].get(n)==h and sha_ok(h) for n,h in b['source_hashes'].items()),'compiled source coverage')
        if mode=='current':
            need(len(b['source_hashes'])==policy['source_counts'][kind],'current compiled count')
            for field,name in [('inputs','sources'),('launch','launch'),('admission','admission'),('drain','verified-drain')]:need(refs[kind+'_'+field]==policy['references'][kind+'-'+name+'.json'],'current exact compiler input')
        else:need(len(b['source_hashes'])>=CONTRACT['current']['source_counts'][kind],'future compiled scope retention')
        selectors(kind,b,mode)
    reg=docs['registry'];need(builds['fleet']['native_registry_test_prerequisite']==refs['registry'],'registry prerequisite')
    expected=set(CONTRACT['current']['registry_selectors'])
    if mode=='future':expected.update(CONTRACT['future']['new_selectors']['native'])
    need(set(reg['selectors'])==expected and len(reg['selectors'])==len(expected) and expected<=set(builds['native']['additional_exact_tests']),'registry selector union')
    need(reg['native_release']==refs['release'] and reg['native_acceptance']==refs['native'] and reg['native_launch']==refs['native_launch'],'registry generation')
    need(reg['native_source_revision']==policy['revision'] and reg['compiled_input_count']==len(builds['native']['source_hashes']) and reg['fleet_test_execution_claimed'] is False,'registry proof')
    return dict(mode=mode,revision=policy['revision'],native_release=refs['release'],native_acceptance=refs['native'],fleet_acceptance=refs['fleet'],registry=refs['registry'],projector=CONTRACT['projector'],full_fitter=CONTRACT['full_fitter'],metadata_validated=True,artifact_rehashed=False,live_drain_rechecked=False)

def load_pair(mode,release_ref,fleet_ref,reader=bound):
    release=reader(release_ref);refs=dict(release=release_ref,native=release['build'],fleet=fleet_ref);docs=dict(release=release)
    for kind in ['native','fleet']:
        b=reader(refs[kind]);docs[kind]=b;directory=Path(refs[kind]['path']).parent
        for name,r in [('inputs',b['inputs']),('launch',b['launch']),('admission',b['admission']),('drain',reference(directory/'verified-drain.json'))]:refs[kind+'_'+name]=r;docs[kind+'_'+name]=reader(r)
    refs['registry']=docs['fleet']['native_registry_test_prerequisite'];docs['registry']=reader(refs['registry'])
    validate_pair(mode,refs,docs);return refs,docs

def report(ref,mode,refs,docs,reader=bound):
    match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion\.json',ref['path']);need(match and int(match[1])>=1004,'completed observation generation')
    c=reader(ref);need(c['controls']==dict(native=refs['native'],fleet=refs['fleet']),'same generation completed observation')
    need(c['observer']['path']=='/home/ubuntu/.codex/diagnostics/horizon-resume-observer-20261120-v'+match[1]+'.json' and c['fleet']['path']==str(Path(ref['path']).with_name('fleet.json')),'observation filenames bound to generation')
    o=reader(c['observer']);f=reader(c['fleet']);need(f['observer_receipt']==c['observer']['path'] and f['observer_sha256']==c['observer']['sha256'] and f['sampled_at_utc']==o['recorded_at_utc'],'observation chain')
    need((f['first_epoch'],f['last_epoch'])==(201,300),'Foundation scope')
    cadence=o['cadence'];need(cadence['minimum_interval_seconds']==1800 and cadence['routine_minimum_interval_enforced'] is True,'normal reporting boundary')
    start=datetime.datetime.fromisoformat(o['recorded_at_utc'].replace('Z','+00:00')).timestamp();end=datetime.datetime.fromisoformat(cadence['next_routine_observation_not_before_utc'].replace('Z','+00:00')).timestamp();need(end==start+1800,'reporting deadline')
    return dict(completion=ref,start_unix_seconds=start,deadline_unix_seconds=end)

def authenticate(mode,release_ref,fleet_ref,report_ref,tree,success):
    # Runtime only: caller supplies actual PID1/drain verifier and calls under lock again.
    # This generation is pinned to exact accepted build, registry and drain receipts.
    # Its private build names deliberately differ from restored canonical sources.
    # Check the private compiled-source revision; the current observation must bind
    # this exact pair before census. A later pair requires independent requalification.
    refs,docs=load_pair(mode,release_ref,fleet_ref);result=validate_pair(mode,refs,docs)
    git=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
    for kind in ['native','fleet']:
        b=docs[kind];need(reference(b['artifact']['path'])==b['artifact'],'artifact readback')
        for name,digest in b['source_hashes'].items():
            need(hashlib.sha256(subprocess.check_output([*git,'show',b['source_revision']+':'+name])).hexdigest()==digest,'build source '+name)
        success(docs[kind+'_drain']['unit'],b['invocation_id'],b['pid1_success'])
    result['timing']=report(report_ref,mode,refs,docs);result['artifact_rehashed']=result['live_drain_rechecked']=True
    return result
