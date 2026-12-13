"""Run the exact E212 CLI up to denied execution or a guarded worker EOF with no frames."""
from pathlib import Path
import json,os,runpy,socket,stat,sys,time,re,subprocess,resource
HERE=Path(__file__).resolve().parent;M=runpy.run_path(str(HERE/'common.py'));H=runpy.run_path(str(HERE/'mount_namespace.py'))
def scope(digest):
 assert HERE in M['KITS'].values() and __debug__
 r=dict(path=str(HERE/'scope.json'),sha256=digest);s=M['bound'](r);d=s['profile'];M['layout_fields'](d)
 assert HERE==M['KITS'][d['phase']]
 assert os.sched_getaffinity(0)=={M['CPU']} and Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+d['unit']
 assert {name for _,name in socket.if_nameindex()}=={'lo'}
 return r,s,d

def bootstrap(digest):
 r,s,d=scope(digest)
 proof=H['bootstrap'](s,d['root']);proof.update(scope_sha256=digest,invocation=os.environ['INVOCATION_ID'],pid=os.getpid())
 M['save'](HERE/'bootstrap-proof/remount.json',proof)
 argv=H['drop_argv'](HERE/'fixture.py',digest);os.execv(argv[0],argv)


def denied_worker_exec(log, trace, root):
    """Require the terminal diagnostic and the one kernel exec attempt to name the same path."""
    pattern = (
        re.escape(str(root)) + r"/jetstreamer-historical-parent-[a-zA-Z0-9_-]+/bound-worker/historical-worker"
    )
    [error] = [line for line in log.splitlines() if line.startswith("error:")]
    match = re.fullmatch(
        r"error: historical worker startup failed: failed to spawn historical worker ("
        + pattern
        + r"): Permission denied \(os error 13\)",
        error,
    )
    assert match and error == log.rstrip().splitlines()[-1], error
    executable = match.group(1)
    [attempt] = [
        line for line in trace.splitlines() if 'execve("' in line and '/bound-worker/historical-worker"' in line
    ]
    assert 'execve("' + executable + '",' in attempt and attempt.endswith("= -1 EACCES (Permission denied)"), (
        attempt
    )
    return executable



def scratch(d,mounts):
    directory=Path(d['root'])/'scratch'
    st=directory.stat()
    assert directory.resolve()==directory and stat.S_ISDIR(st.st_mode)
    assert (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(1000,1000,0o700)
    assert st.st_dev==66305 and not list(directory.iterdir())
    return H['scratch_mount'](mounts,d['root'],d['phase'])


def denied_fields(d,code,log,trace):
    assert code==1 and d['phase']=='workerless'
    assert d['environment']['JETSTREAMER_HISTORICAL_WORKER_V1_6_16']==d['worker']['path']
    for marker in ('bootstrap 91635541','91635542..=91692166','snapshot verification: 9 snapshot hash(es)',
                   'selected execution profile solana-v1.6.16 (Candidate) for slots 91635542..91692167',
                   '8 post-bootstrap checkpoint(s) in replay range',
                   'starting isolated solana-v1.6.16 worker '+d['worker']['path']):
        assert marker in log,marker
    expected=Path(d['root'])/'scratch/.historical-runtime'
    denied=denied_worker_exec(log,trace,expected)
    # Trace only execve. The sole parent exec and failed scratch copy must account for every attempt.
    attempted=[line for line in trace.splitlines() if 'execve("' in line]
    assert len(attempted)==2 and 'execve("'+d['node']['path']+'",' in attempted[0]
    assert re.search(r'=\s*0$',attempted[0]) and 'execve("'+denied+'",' in attempted[1]
    return denied


def negative(d):
    root=Path(d['root'])
    assert os.statvfs(root/'scratch').f_flag&os.ST_NOEXEC
    assert resource.getrlimit(resource.RLIMIT_FSIZE)==(16<<20,16<<20)
    trace=HERE/'observer/exec.trace'
    assert not trace.exists()
    argv=['/usr/bin/strace','-f','-qq','-e','trace=execve','-s','512','-o',str(trace),'--',*d['argv']]
    env=dict(d['environment'],PATH='/usr/bin:/bin',HOME=str(root/'scratch'))
    cli=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=40,check=False)
    log=cli.stdout+cli.stderr
    assert len(log)<1<<20 and trace.stat().st_size<1<<20
    raw=trace.read_bytes()
    denied=denied_fields(d,cli.returncode,log,raw.decode())
    assert not list((root/'output').iterdir()) and not list((root/'scratch/.historical-runtime').iterdir())
    assert os.statvfs(root/'scratch').f_flag&os.ST_NOEXEC
    return dict(node_log=log,returncode=cli.returncode,kernel_worker_execve_errno='EACCES',
                denied_bound_executable=denied,bound_worker_noexec=True,exec_trace_sha256=M['sha'](raw),
                worker_started=False,parent_cli_started=True,protocol_frames_sent=0)


def inside(digest):
 r,s,d=scope(digest);H['assert_dropped_credentials'](H['parse_status'](Path('/proc/self/status').read_text()))
 group=Path('/sys/fs/cgroup/system.slice')/d['unit'];assert int((group/'memory.max').read_text())==2<<30 and int((group/'memory.swap.max').read_text())==0
 remount_ref=M['ref'](HERE/'bootstrap-proof/remount.json');proof=M['bound'](remount_ref)
 H['validate_proof'](proof,s,digest,os.environ['INVOCATION_ID'],os.getpid(),H['namespace_identity']())
 mounts=H['parse_mountinfo'](Path('/proc/self/mountinfo').read_text());H['file_mounts'](d['file_bindings'],mounts,True)
 for row in d['file_bindings']:
  assert H['exact_metadata'](row)=={k:row[k] for k in H['FIELD_NAMES']}
  with Path(row['destination']).open('rb') as f:assert f.fileno()>=0
 for alias in d['metadata_aliases']:
  assert M['identity'](alias['copy']['path'])==M['identity'](alias['destination'])
  assert M['stable'](alias['destination'])==M['stable'](alias['copy']['path'])
  assert M['ref'](alias['copy']['path'])==alias['copy']
 for name in ('node','worker'):assert M['ref'](d[name]['path'])==d[name]
 root=Path(d['root']);assert set(root.iterdir())=={root/k for k in ('ledger','input','scratch','metadata','state','output')}
 assert set((root/'ledger').iterdir())=={root/'ledger/compact-indexes',root/'ledger/genesis.tar.bz2'}
 for directory in (root,root/'ledger'):
  st=directory.stat();assert directory.resolve()==directory and (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(1000,1000,0o700)
 assert os.statvfs(root/'ledger/compact-indexes').f_flag&os.ST_RDONLY
 assert resource.getrlimit(resource.RLIMIT_FSIZE)==(16<<20,16<<20)
 assert not list((root/'output').iterdir())
 scratch_mount=scratch(d,mounts)
 assert proof['exec_child']==scratch_mount
 ready=dict(invocation=os.environ['INVOCATION_ID'],pid=os.getpid(),scope_sha256=digest,remount_proof=remount_ref,privileges_dropped=True,scratch_mount=scratch_mount)
 with (HERE/'observer/ready.part').open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(ready,f);f.flush();os.fsync(f.fileno())
 os.rename(HERE/'observer/ready.part',HERE/'observer/ready.json')
 deadline=time.monotonic()+35
 while not (HERE/'release.json').is_file():
  assert time.monotonic()<deadline;time.sleep(.2)
 release=M['bound'](M['ref'](HERE/'release.json'));assert release['ready']==ready
 T=runpy.run_path(str(HERE/'guard_proof.py'));T['readable'](release['guard_copy'],HERE,ready,digest,d['unit'],release['guard_plan'],d['guard'])
 assert scratch(d,H['parse_mountinfo'](Path('/proc/self/mountinfo').read_text()))==scratch_mount
 result=dict(schema='foundation-212-91692166-namespace-result-v1',scope=r,invocation=ready['invocation'],pid=ready['pid'],phase=d['phase'],parent=d['parent'],unit=d['unit'],privileges_dropped=True,scratch_mount=scratch_mount,scratch_fstype='ext4',readonly_inputs=4,readonly_inputs_noexec=True,metadata_readonly_noexec=True,worker_source_sha256=d['worker']['sha256'],uid1000_input_opens=True,remount_proof=remount_ref,replay_started=False,publication_authorized=False)
 if d['phase']=='workerless':
  result.update(negative(d))
 else:
  W=runpy.run_path(str(HERE/'worker_exec_probe.py'));from types import SimpleNamespace
  worker=W['execute'](d,digest,release['guard_copy']['original'],SimpleNamespace(**H))
  result.update(parent_cli_started=False,worker_started=True,worker_exec_proof=worker,protocol_frames_sent=0)
 assert not list((root/'output').iterdir())
 H['file_mounts'](d['file_bindings'],H['parse_mountinfo'](Path('/proc/self/mountinfo').read_text()),True)
 for row in d['file_bindings']:H['exact_metadata'](row)
 assert M['ref'](d['worker']['path'])==d['worker']
 print(json.dumps(result),flush=True)
if __name__=='__main__':
 assert len(sys.argv)==3 and sys.argv[1] in ('bootstrap','inside')
 (bootstrap if sys.argv[1]=='bootstrap' else inside)(sys.argv[2])
