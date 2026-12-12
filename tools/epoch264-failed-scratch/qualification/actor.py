"""Worker for the one-shot compiler or a single read-only metadata classification."""
import json,os,runpy,subprocess,sys,time
from pathlib import Path
C=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))

def capture(cmd,n,directory,env):
    paths=[directory/f'{n:02d}.{s}' for s in ('stdout','stderr')]
    with paths[0].open('xb') as out,paths[1].open('xb') as err:
        status=subprocess.run(cmd,cwd=directory,env=env,stdout=out,stderr=err,check=False)
        for f in (out,err):
            os.fchmod(f.fileno(),0o400);f.flush();os.fsync(f.fileno())
    if status.returncode:
        print(paths[1].read_text(errors='replace')[:8000],file=sys.stderr,flush=True)
        status.check_returncode()
    return dict(argv=cmd,stdout=C['ref'](paths[0]),stderr=C['ref'](paths[1]),exit_code=0)

def qualified_sources(dep,expected):
    # Each link action uses explicit dep-info and target paths. Both local modules must appear.
    first=dep.read_text().splitlines()[0]
    _,files=first.split(': ',1)
    assert set(files.split())=={str(C['KIT']/n) for n in expected}

def run_phase(phase):
    assert __debug__ and os.geteuid()==0 and phase in C['PHASES']
    kit=C['KIT'];folder=kit/'control'/phase;out=kit/'output'/phase;unit=C['unit'](phase)
    assert Path(__file__).resolve()==kit/'actor.py'
    assert os.sched_getaffinity(0)==C['CPUS'] and Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit
    cg=Path('/sys/fs/cgroup/system.slice')/unit
    assert (cg/'memory.max').read_text().strip()==str(C['RAM']) and (cg/'memory.swap.max').read_text().strip()=='0'
    iid=os.environ['INVOCATION_ID'];assert C['re'].fullmatch('[a-f0-9]{32}',iid) and iid!='0'*32
    until=time.monotonic()+30
    while not (folder/'gate-open').is_dir():
        assert time.monotonic()<until,'admission release timed out'
        time.sleep(0.1)
    permit=C['bound'](C['ref'](folder/'release.json'));launch=C['bound'](permit['launch']);ad=C['bound'](launch['admission'])
    assert permit['launch']==C['ref'](folder/'launch.json') and launch['admission']==C['ref'](folder/'admission.json')
    assert permit['invocation_id']==launch['owner']['InvocationID']==iid and int(launch['owner']['MainPID'])==os.getpid()
    assert launch['unit']==ad['unit']==unit and ad['phase']==phase and ad['actor']==C['ref'](__file__)
    assert ad['manifest']==C['ref'](kit/'manifest.json') and not list(out.iterdir())
    m=C['config']()
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    evidence=dict(phase=phase,unit=unit,invocation_id=iid,boot_id=boot,main_pid=os.getpid(),manifest=ad['manifest'],admission=launch['admission'],
        launch=permit['launch'],selection=ad['selection'],census=ad['census'],fit=ad['fit'],max_memory_bytes=C['RAM'],max_swap_bytes=0,
        disposition_authorized=False,bytes_retired=0,publication_authorized=False)
    scratch=out/'disposable-ext4';scratch.mkdir(mode=0o700)
    assert os.stat(scratch).st_dev==66305 and C['call']('findmnt','-n','-o','FSTYPE','--target',str(scratch))=='ext4'
    env=dict(PATH='/usr/local/bin:/usr/bin:/bin',LANG='C',TMPDIR=str(scratch),RUST_MIN_STACK='67108864')
    if phase=='build':
        recipe=m['recipe']
        donor=C['bound'](m['compiler_donor'])
        assert recipe==C['compiler_vectors'](donor)
        def pins():
            for row in (recipe['compiler'],*recipe['dependencies'].values()):assert C['ref'](row['path'])==row
            assert C['config']()==m
        pins()
        rows=[]
        for n,cmd in enumerate(recipe['commands']):
            row=capture(cmd,n,out,env)
            if 1<=n<=len(C['TESTS']):
                test=C['TESTS'][n-1];text=Path(row['stdout']['path']).read_text()
                assert 'test '+test+' ... ok' in text.splitlines() and '1 passed; 0 failed;' in text
            else:
                basename='native-tests' if n==0 else 'epoch264-failed-scratch'
                qualified_sources(out/(basename+'.d'),C['SOURCES'])
            rows.append(row)
        pins()
        artifact=out/'epoch264-failed-scratch';os.chmod(artifact,0o555)
        evidence.update(compiler=recipe['compiler'],dependencies=recipe['dependencies'],commands=rows,tests_passed=list(C['TESTS']),
            fixture_device=os.stat(scratch).st_dev,fixture_fstype='ext4',artifact=C['ref'](artifact),native_tests=C['ref'](out/'native-tests'))
    else:
        scope=C['SCOPES'][int(phase.split('-')[1])]
        assert ad['acceptance']==C['ref'](kit/'control/build/accepted.json')
        b=C['bound'](ad['acceptance']);artifact=kit/'output/build/epoch264-failed-scratch'
        assert b['artifact']==C['ref'](artifact) and b['tests_passed']==list(C['TESTS']) and b['physical_drain']
        cmd=[str(artifact),'classify',scope]
        row=capture(cmd,0,out,env)
        data=json.loads(Path(row['stdout']['path']).read_bytes())
        check_classification(data,scope)
        assert b['artifact']==C['ref'](artifact)
        evidence.update(classification=data,acceptance=ad['acceptance'],artifact=b['artifact'],commands=[row])
    assert not list(scratch.iterdir()),'disposable fixture still populated'
    print(json.dumps(C['write'](out/'result.json',evidence)),flush=True)

def check_classification(data,scope):
    assert data['bytes_retired']==0 and data['payloads_opened'] is data['consumers_scanned'] is False
    assert data['scope']==scope and data['disposition_authorized'] is False and data['candidate_files']>0
    assert data['leaf_allocated_bytes']>=0 and data['directory_blocks']>=0 and C['re'].fullmatch('[a-f0-9]{64}',data['ledger_sha256'])

if __name__=='__main__':
    assert len(sys.argv)==2
    run_phase(sys.argv[1])
