"""Dedicated noexec/EOF actor. It never invokes the parent node or requests replay."""
from pathlib import Path
import errno,json,os,runpy,socket,stat,sys,time
HERE=Path(__file__).resolve().parent;M=runpy.run_path(str(HERE/'common.py'));H=runpy.run_path(str(M['OLD']/'mount_namespace.py'))
V=runpy.run_path(str(HERE/'actor_views.py'))
def scope(digest):
 assert HERE in M['KITS'].values() and __debug__
 r=dict(path=str(HERE/'scope.json'),sha256=digest);s=M['bound'](r);d=s['profile'];M['layout_fields'](d)
 assert HERE==M['KITS'][d['phase']] and V['ROOT']==M['ROOT']
 assert H['namespace_identity']()!=s['host_mount_namespace'] and s['boot_id']==M['G']['BOOT']
 assert M['ref'](HERE/'mount_namespace.py')['sha256']==M['MOUNT_SHA']==V['MOUNT_SHA']
 assert all(os.environ.get(k)==v for k,v in d['environment'].items())
 assert M['digest'](os.environ['INVOCATION_ID'],32)
 assert os.sched_getaffinity(0)=={M['CPU']} and Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+d['unit']
 assert {name for _,name in socket.if_nameindex()}=={'lo'}
 return r,s,d

def bootstrap(digest):
 r,s,d=scope(digest)
 proof=H['bootstrap'](s,d['root']);proof.update(scope_sha256=digest,invocation=os.environ['INVOCATION_ID'],pid=os.getpid())
 # The service has no CAP_CHOWN. The setgid directory supplies GID 1000.
 target=HERE/'bootstrap-proof/remount.json'
 with target.open('xb') as f:
  info=os.fstat(f.fileno());assert (info.st_uid,info.st_gid)==(0,1000)
  os.fchmod(f.fileno(),0o440);f.write(M['encode'](proof));f.flush();os.fsync(f.fileno())
 fd=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 argv=H['drop_argv'](HERE/'fixture.py',digest);os.execv(argv[0],argv)

def deny(path):
 assert os.statvfs(path).f_flag & os.ST_NOEXEC
 pid=os.fork()
 if pid==0:
  try:os.execve(str(path),[str(path),'--namespace-denial-only'],{})
  except OSError as e:os._exit(73 if e.errno==errno.EACCES else 74)
 got,status=os.waitpid(pid,0)
 assert got==pid and os.WIFEXITED(status) and os.WEXITSTATUS(status)==73
 return errno.EACCES

def inside(digest):
 r,s,d=scope(digest);H['assert_dropped_credentials'](H['parse_status'](Path('/proc/self/status').read_text()))
 group=Path('/sys/fs/cgroup/system.slice')/d['unit'];assert int((group/'memory.max').read_text())==2<<30 and int((group/'memory.swap.max').read_text())==0
 remount_ref=M['ref'](HERE/'bootstrap-proof/remount.json');proof=M['bound'](remount_ref)
 H['validate_proof'](proof,s,digest,os.environ['INVOCATION_ID'],os.getpid(),H['namespace_identity']())
 scratch_mount=V['check_views'](d['file_bindings'],d['environment'],H)
 assert os.getpid()>1
 for alias in d['metadata_aliases']:
  assert M['identity'](alias['copy']['path'])==M['identity'](alias['original']['path'])
  assert M['ref'](alias['original']['path'])==alias['original']
 for name in ('node','worker'):assert M['ref'](d[name]['path'])==d[name]
 root=Path(d['root']);assert set(root.iterdir())=={root/'ledger',root/'scratch'}
 assert set((root/'ledger').iterdir())=={root/'ledger/compact-indexes'}
 for directory in (root,root/'ledger'):
  st=directory.stat();assert directory.resolve()==directory and (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(1000,1000,0o700)
 ready=dict(invocation=os.environ['INVOCATION_ID'],pid=os.getpid(),scope_sha256=digest,remount_proof=remount_ref,privileges_dropped=True,scratch_mount=scratch_mount)
 M['publish_once'](HERE/'observer/ready.json',ready,1000)
 deadline=time.monotonic()+35
 while not (HERE/'release.json').is_file():
  assert time.monotonic()<deadline;time.sleep(.2)
 release=M['bound'](M['ref'](HERE/'release.json'));assert release['ready']==ready
 T=runpy.run_path(str(HERE/'guard_proof.py'));T['readable'](release['guard_copy'],HERE,ready,digest,d['unit'],release['guard_plan'],d['guard'])
 assert V['check_views'](d['file_bindings'],d['environment'],H)==scratch_mount
 result=dict(schema='foundation-231-99958116-retry-namespace-result-v1',scope=r,invocation=ready['invocation'],pid=ready['pid'],phase=d['phase'],parent=d['parent'],unit=d['unit'],privileges_dropped=True,scratch_mount=scratch_mount,scratch_no_swap_bytes=M['SCRATCH'],remount_proof=remount_ref,parent_started=False,replay_started=False,publication_authorized=False)
 if d['phase']=='workerless':
  result.update(kernel_exec_denials={name:deny(Path(d[name]['path'])) for name in ('node','worker')},worker_started=False)
 else:
  W=runpy.run_path(str(HERE/'worker_exec_probe.py'));from types import SimpleNamespace
  worker=W['execute'](d,digest,release['guard_copy']['original'],SimpleNamespace(**H))
  result.update(worker_started=True,worker_exec_proof=worker,protocol_frames_sent=0)
 assert V['check_views'](d['file_bindings'],d['environment'],H,d['phase']=='workerless')==scratch_mount
 assert H['namespace_identity']()==proof['private_mount_namespace']
 result.update(actor_views=M['ref'](HERE/'actor_views.py'),environment=d['environment'],guard_release=M['ref'](HERE/'release.json'))
 print(json.dumps(result),flush=True)
if __name__=='__main__':
 assert len(sys.argv)==3 and sys.argv[1] in ('bootstrap','inside')
 (bootstrap if sys.argv[1]=='bootstrap' else inside)(sys.argv[2])
