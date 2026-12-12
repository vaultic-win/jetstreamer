"""Measure readonly mounts and kernel execution denial; never execute node/worker."""
from pathlib import Path
import ctypes,errno,hashlib,json,os,sys

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def identity(s):return dict(device=s.st_dev,inode=s.st_ino,bytes=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)
def deny(path):
    # ST_NOEXEC is checked before execve; only the denied syscall is attempted.
    assert os.statvfs(path).f_flag & os.ST_NOEXEC
    pid=os.fork()
    if pid==0:
        try:os.execve(str(path),[str(path),'--namespace-denial-only'],{})
        except OSError as e:os._exit(73 if e.errno==errno.EACCES else 74)
    got,status=os.waitpid(pid,0);assert got==pid and os.WIFEXITED(status) and os.WEXITSTATUS(status)==73
    return errno.EACCES

def main():
    path=Path(sys.argv[1]);assert os.geteuid()==1000 and os.getegid()==1000 and os.sched_getaffinity(0)=={7} and __debug__
    assert digest(path)==sys.argv[2];layout=json.loads(path.read_bytes());root=Path(layout['run_root'])
    assert str(root)=='/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99950049-retained-dec12-v1'
    cgroup=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert (cgroup/'memory.max').read_text().strip()==str(128<<20) and (cgroup/'memory.swap.max').read_text().strip()=='0'
    libc=ctypes.CDLL(None,use_errno=True)
    class IfName(ctypes.Structure):_fields_=[('index',ctypes.c_uint),('name',ctypes.c_char_p)]
    libc.if_nameindex.restype=ctypes.POINTER(IfName);libc.if_freenameindex.argtypes=[ctypes.POINTER(IfName)]
    names=libc.if_nameindex();assert names;interfaces=[]
    try:
        i=0
        while names[i].index:interfaces.append(names[i].name.decode());i+=1
    finally:libc.if_freenameindex(names)
    assert interfaces==['lo'],interfaces
    for row in [*layout['indices'],layout['snapshot']]:
        p=Path(row['target']);st=p.stat();assert all(identity(st)[k]==row['identity'][k] for k in identity(st))
        assert os.statvfs(p).f_flag & os.ST_RDONLY and os.statvfs(p).f_flag & os.ST_NOEXEC
        with p.open('rb') as f:assert identity(os.fstat(f.fileno()))==identity(st)
    for r in layout['small_inputs'].values():
        p=Path(r['path']);assert os.statvfs(p).f_flag & os.ST_RDONLY and digest(p)==r['sha256']
    aliases=[]
    for row in layout['metadata_aliases']:
        original=Path(row['original']['path']);copy=Path(row['copy']['path'])
        assert identity(original.stat())==identity(copy.stat()) and original.stat().st_uid==0 and original.stat().st_mode&0o777==0o444
        assert digest(copy)==row['copy']['sha256']==row['original']['sha256']
        assert os.statvfs(original).f_flag & os.ST_NOEXEC
        aliases.append(row)
    denied={}
    for name,r in layout['images'].items():
        p=Path(r['path']);assert os.statvfs(p).f_flag & os.ST_RDONLY and digest(p)==r['sha256'];denied[name]=deny(p)
    scratch=root/'scratch';info=os.statvfs(scratch)
    [mount]=[line.split(' - ',1)[1].split() for line in Path('/proc/self/mountinfo').read_text().splitlines() if line.split()[4]==str(scratch)]
    assert mount[0]=='tmpfs' and 'noswap' in mount[2].split(',') and info.f_blocks*info.f_frsize==96<<30
    assert not list(scratch.iterdir()) and set(root.iterdir())=={root/'ledger',scratch}
    probe=scratch/'namespace-probe';probe.write_bytes(b'retained231');assert probe.read_bytes()==b'retained231';probe.unlink()
    assert not list(scratch.iterdir())
    print(json.dumps(dict(schema='foundation-231-99950049-retained-namespace-fixture-v1',layout_sha256=sys.argv[2],invocation_id=os.environ['INVOCATION_ID'],uid=1000,cpus=[7],indices=3,metadata_aliases=aliases,images=layout['images'],scratch_no_swap_bytes=96<<30,kernel_exec_denials=denied,interfaces=interfaces,worker_execution=False,replay_started=False,publication_authorized=False)))
if __name__=='__main__':main()
