"""UID 1000 test-only compiler. All writes except the inherited stdout pipe stay in private /work."""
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
I=runpy.run_path(str(HERE/'operator_io.py'))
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
    assert int((cg/'memory.max').read_text())==C['RAM'] and int((cg/'memory.swap.max').read_text())==0
    kind,options=fs(W)
    assert kind=='tmpfs' and {'noswap','nosuid','nodev'}<=set(options.split(','))
    assert os.statvfs(W).f_blocks*os.statvfs(W).f_frsize==C['WORK']
    assert W.stat().st_uid==1000 and not list(W.iterdir())
    for p in (HERE,folder,C['REPO'],C['REPO']/'.git',C['TC'],'/home/ubuntu/.cargo/git','/home/ubuntu/.cargo/registry'):
        assert 'ro' in fs(p)[1].split(','),p
    ref=C['pin'](folder/'admission.json',os.environ['FOUNDATION_BUILD_ADMISSION_SHA256'])
    admission=I['read'](ref)
    assert admission['unit']==unit and admission['role']==role and admission['policy']==C['POLICY']
    binding=I['read'](admission['binding'])
    assert admission['binding']==I['ref'](HERE/'binding.json')
    for n,digest in binding['members'].items():
        assert I['ref'](HERE/n)==C['pin'](HERE/n,digest)
    cat=C['manifest'](lambda p:I['read'](I['ref'](p)))
    assert admission['catalog']==binding['catalog']==C['EXPECTED_CATALOG']
    assert admission['source_revision']==cat['roles'][role]['revision']
    permit=folder/'start.json'
    end=time.monotonic()+60
    while not permit.exists():
        assert time.monotonic()<end,'missing root authorization'
        time.sleep(0.05)
    authorization=I['read'](I['ref'](permit))
    assert authorization['admission']==ref and authorization['unit']==unit
    owner=authorization['owner']
    assert owner['InvocationID']==iid and owner['MainPID']==str(os.getpid()) and owner['Id']==unit
    return iid,cat,ref,I['ref'](permit)


def qualified(role):
    iid,cat,admitted,started=loaded(role)
    rec=cat['roles'][role]
    rev=rec['revision']
    C['tools'](cat)
    env=writable_environment(cat)
    cargo=rec['argv']
    assert subprocess.check_output([C['TC']/'rustc','--version'],env=env,text=True).strip()==C['RUST']
    manifest=HERE/(rev+'.json')
    src=W/'source'
    files=runpy.run_path(str(HERE/'source.py'))['materialize'](
        C['REPO'],rev,manifest,src,env,rec['source_manifest'])
    test=src/C['TEST']
    test.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with test.open('xb') as out:
        os.fchmod(out.fileno(),0o400)
        out.write((HERE/test.name).read_bytes())
    assert I['ref'](test)['sha256']==rec['overlay'][C['TEST']]
    raw=I['read'](I['ref'](manifest))
    wanted={row['file']:row['sha256'] for row in raw}|rec['overlay']
    def verify():
        seen={}
        for path in src.rglob('*'):
            assert not path.is_symlink()
            if path.is_dir(): continue
            rel=str(path.relative_to(src))
            assert rel in wanted and I['identity'](path)['uid']==1000
            seen[rel]=I['ref'](path)['sha256']
        assert seen==wanted
        return C['digest'](C['encode'](seen))
    before=verify()
    begin=time.monotonic_ns()
    log=W/'stdout'
    err=W/'stderr'
    with log.open('xb') as out, err.open('xb') as failed:
        proc=subprocess.run(cargo,stdin=subprocess.DEVNULL,cwd=src/rec['cwd'],env=env,
                            stdout=out,stderr=failed,check=False)
    elapsed=time.monotonic_ns()-begin
    if proc.returncode:
        with err.open('rb') as f:
            f.seek(max(0,err.stat().st_size-16384))
            sys.stderr.buffer.write(f.read())
        if log.stat().st_size<65536:sys.stderr.buffer.write(log.read_bytes())
        raise RuntimeError('Cargo failed: '+str(proc.returncode))
    assert 0<log.stat().st_size<=65536
    output=log.read_bytes()
    parsed=runpy.run_path(str(HERE/'native_review.py'))['values'](output,role==C['ROLES'][-1])
    assert verify()==before
    C['tools'](cat)
    harnesses=[p for p in (W/'target/release/deps').glob('epoch230_99695961-*')
               if p.is_file() and os.access(p,os.X_OK) and not p.suffix]
    harness,=harnesses
    assert harness.stat().st_uid==1000 and not harness.is_symlink()
    with harness.open('rb') as f:
        executable=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(schema='foundation-e230-test-result-v1',role=role,unit=C['unit'](role),
        invocation_id=iid,pid=os.getpid(),admission=admitted,authorization=started,
        role_contract=rec,materialized_files=files,materialized_tree=before,exit_code=proc.returncode,
        elapsed_ns=elapsed,rustc=C['RUST'],stdout=output.decode(),stdout_sha256=C['digest'](output),
        stderr_sha256=I['ref'](err)['sha256'],test_executable_sha256=executable,
        synthetic=list(parsed),toolchain=cat['toolchain'],policy=C['POLICY'])


if __name__=='__main__':
    assert len(sys.argv)==2
    print(json.dumps(qualified(sys.argv[1]),sort_keys=True),flush=True)
