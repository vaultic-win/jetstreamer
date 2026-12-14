"""UID 1000 diagnostic compiler. Separate test-only tmpfs. Retain its exact proof in the private pipe."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import socket
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
BASE=C['ACTIVE']
T,ISO=C['T'],C['ISO']
I=runpy.run_path(str((BASE if C['DEPLOYED'] else HERE.with_name('epoch231_99958116_launcher_v4'))/'operator_io.py'))
W=Path('/work')


def fs(p):
    return subprocess.check_output(['/usr/bin/findmnt','-T',str(p),'-n','-o','FSTYPE,OPTIONS'],text=True).strip().split()


def writable_environment(catalogue):
    """Independent cargo home for lock bookkeeping. No credential file or host target is inherited."""
    for n in ('tmp','home','cargo','target','source'):
        (W/n).mkdir(mode=0o700)
    for n in ('git','registry'):
        (W/'cargo'/n).symlink_to(Path('/home/ubuntu/.cargo')/n,target_is_directory=True)
    env=dict(catalogue['environment'],HOME=str(W/'home'),TMPDIR=str(W/'tmp'),CARGO_TARGET_DIR=str(W/'target'),
             CARGO_HOME=str(W/'cargo'),CARGO_TERM_COLOR='never',GIT_NO_REPLACE_OBJECTS='1')
    assert env['RUSTC']==str(C['TC']/'rustc') and env['CARGO_NET_OFFLINE']=='true'
    assert env['CARGO_BUILD_JOBS']==env['RAYON_NUM_THREADS']==env['SOLANA_RAYON_THREADS']=='2'
    return env


def loaded(role):
    unit=C['unit'](role)
    folder=C['state'](role)
    iid=C['fixed'](os.environ['INVOCATION_ID'],32)
    assert os.geteuid()==os.getuid()==os.getgid()==os.getegid()==1000 and HERE==C['CONTROL']
    assert os.sched_getaffinity(0)==set(C['CPUS']) and {n for _,n in socket.if_nameindex()}=={'lo'}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit
    status=dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
    assert status['NoNewPrivs'].strip()=='1'
    assert all(int(status[k],16)==0 for k in ('CapInh','CapPrm','CapEff','CapBnd','CapAmb'))
    cg=Path('/sys/fs/cgroup/system.slice')/unit
    assert int((cg/'memory.max').read_text())==C['SERVICE_RAM'] and int((cg/'memory.swap.max').read_text())==0
    kind,options=fs(W)
    assert kind=='tmpfs' and {'noswap','nosuid','nodev'}<=set(options.split(','))
    assert os.statvfs(W).f_blocks*os.statvfs(W).f_frsize==C['WORK']
    assert W.stat().st_uid==1000 and not list(W.iterdir())
    for p in (HERE,BASE,folder,C['REPO'],C['REPO']/'.git',C['TC'],'/home/ubuntu/.cargo/git','/home/ubuntu/.cargo/registry'):
        assert 'ro' in fs(p)[1].split(','),p
    ref=C['pin'](folder/'admission.json',os.environ['FOUNDATION_BUILD_ADMISSION_SHA256'])
    admission=I['read'](ref)
    assert admission['unit']==unit and admission['role']==role and admission['policy']==C['POLICY']
    binding,b,s=C['envelope'](HERE,I,owner=False)
    assert b==admission['binding'] and s==admission['seal']
    assert admission['binding']==I['ref'](HERE/'binding.json')
    for n,digest in binding['members'].items():
        assert I['ref'](HERE/n)==C['pin'](HERE/n,digest)
    cat=C['manifest'](lambda p:I['read'](I['ref'](p)))
    assert admission['catalog']==binding['catalog']==C['EXPECTED_CATALOG']
    assert role in C['ROLES'] and admission['source_revision']==cat['roles']['worker']['revision']
    if role=='worker':
        f=admission['fixture']
        assert f==C['pin'](C['state']('fixture')/'accepted.json',f['sha256'])
        proof=I['read'](f)
        assert proof['unit']==C['unit']('fixture') and proof['binding']==b and proof['seal']==s
        assert proof['physical_drain'] is True and proof['compiler_started'] is False
    else:assert admission['fixture'] is None
    before,proof=ISO['capture'](T)
    permit=folder/'start.json'
    end=time.monotonic()+60
    while not permit.exists():
        assert time.monotonic()<end,'missing root authorization'
        time.sleep(0.05)
    authorization=I['read'](I['ref'](permit))
    assert authorization['admission']==ref and authorization['unit']==unit
    owner=authorization['owner']
    assert owner['InvocationID']==iid and owner['MainPID']==str(os.getpid()) and owner['Id']==unit
    assert authorization['isolation']==proof and authorization['trace_mount']==before
    assert ISO['verify'](proof,before,authorization['host_mount'])
    assert authorization['host_mount']==admission['host_mount']
    assert ISO['capture'](T)==(before,proof)
    return iid,cat,ref,I['ref'](permit),T['prepare'](authorization)


def qualified(role):
    iid,cat,admitted,started,filesystem=loaded(role)
    rec=cat['roles'][role]
    rev=rec['revision']
    C['tools'](cat)
    env=writable_environment(cat)
    commands=rec['argv']
    assert subprocess.check_output([C['TC']/'rustc','--version'],env=env,text=True).strip()==C['RUST']
    manifest=BASE/(rev+'.json')
    src=W/'source'
    files=runpy.run_path(str(BASE/'source.py'))['materialize'](
        C['REPO'],rev,manifest,src,env,rec['source_manifest'])
    raw=I['read'](I['ref'](manifest))
    wanted={r['file']:r['sha256'] for r in raw}
    assert files==len(wanted)==175 and not set(wanted)&rec['test_only'].keys()
    def verify():
        seen={}
        for path in src.rglob('*'):
            assert not path.is_symlink()
            if path.is_dir():continue
            rel=str(path.relative_to(src))
            assert rel in wanted and I['identity'](path)['uid']==1000
            seen[rel]=I['ref'](path)['sha256']
        assert seen==wanted
        return C['digest'](C['encode'](seen))
    before=verify()
    kept=W/'retained'/C['WORKER']
    kept.parent.mkdir(mode=0o700)
    exe=W/'target/release'/C['WORKER']
    start=time.monotonic_ns()
    commands_run=[]
    assert len(commands)==16 and len(rec['tests'])==19
    leaf=None
    for i,argv in enumerate(commands):
        assert T['snapshot'](filesystem,i>14)==leaf
        if i>0:
            assert I['ref'](kept)==retained and I['identity'](kept)==identity
        log,err=W/f'stdout-{i}',W/f'stderr-{i}'
        with log.open('xb') as out,err.open('xb') as failure:
            proc=subprocess.run(argv,stdin=subprocess.DEVNULL,cwd=src/rec['cwd'],env=env,
                                stdout=out,stderr=failure,check=False)
        if proc.returncode:
            for path in (log,err):
                with path.open('rb') as f:
                    f.seek(max(0,path.stat().st_size-32768))
                    sys.stderr.buffer.write(f.read())
            raise RuntimeError('Cargo failed at command '+str(i)+': '+str(proc.returncode))
        current=T['snapshot'](filesystem,i>=14)
        if i==14:
            assert leaf is None and current is not None
            leaf=current
        assert current==leaf
        assert log.stat().st_size<=65536
        output=log.read_bytes()
        commands_run.append(dict(argv=argv,stdout=output.decode(),stdout_sha256=C['digest'](output),
            stderr_sha256=I['ref'](err)['sha256'],exit_code=proc.returncode))
        if i==0:
            assert verify()==before and not exe.is_symlink() and exe.resolve()==exe
            s=exe.stat()
            assert 0<s.st_size<=C['MAX_WORKER'] and s.st_uid==1000 and s.st_mode&0o100
            data=exe.read_bytes()
            assert data.startswith(b'\x7fELF') and C['BACKEND'].encode() in data
            assert C['digest'](data)!=C['OLD_WORKER']
            with kept.open('xb') as f:
                os.fchmod(f.fileno(),0o500)
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            identity=I['identity'](kept)
            retained=I['ref'](kept)
            assert C['digest'](exe.read_bytes())==retained['sha256']==C['digest'](data)
            assert (s.st_dev,s.st_ino)!=(identity['device'],identity['inode'])
            # Add test files only after retaining the unmodified production-source build.
            for rel,h in rec['test_only'].items():
                test=src/rel
                assert test.parent.is_dir()
                with test.open('xb') as f:
                    os.fchmod(f.fileno(),0o400)
                    f.write((BASE/test.name).read_bytes())
                assert I['ref'](test)['sha256']==h
            wanted.update(rec['test_only'])
            testing=verify()
    assert verify()==testing
    C['tools'](cat)
    assert I['identity'](kept)==identity and I['ref'](kept)==retained and data==kept.read_bytes()
    result=dict(schema='foundation-e230-stock-worker-result-v3',role=role,unit=C['unit'](role),
        invocation_id=iid,pid=os.getpid(),admission=admitted,authorization=started,
        role_contract=rec,materialized_files=files,materialized_tree=before,test_tree=testing,
        elapsed_ns=time.monotonic_ns()-start,rustc=C['RUST'],toolchain=cat['toolchain'],
        commands=commands_run,retained=retained,retained_identity=identity,policy=C['POLICY'])
    assert T['snapshot'](filesystem,True)==leaf
    result.update(trace=dict(mount=filesystem,leaf=leaf,initially_empty=True,unchanged_after_stdio=True,
                             synthetic_only=True,historical_cause_proven=False))
    return result,data


def fixture():
    iid,_,admitted,r,filesystem=loaded('fixture')
    permit=I['read'](r)
    assert permit['owner']['InvocationID']==iid
    marker=ISO['fixture_result'](T,admitted,permit,filesystem)
    sys.stdout.buffer.write(C['encode'](marker))


if __name__=='__main__':
    assert len(sys.argv)==2
    if sys.argv[1]=='fixture':
        fixture()
        raise SystemExit(0)
    assert sys.argv[1]=='worker'
    result,data=qualified(sys.argv[1])
    # One private pipe. No host write, transfer or retained mount by the service.
    sys.stdout.buffer.write(json.dumps(result,sort_keys=True).encode()+b'\n')
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()
