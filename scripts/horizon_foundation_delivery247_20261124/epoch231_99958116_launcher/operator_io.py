"""Root controller primitives. Import is inert; all host work is explicit."""
from pathlib import Path
import hashlib,json,os,re,stat,subprocess,time
FIELDS=('device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')

def identity(path):
    p=Path(path);s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns,uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))
def ref(path):
    p=Path(path);before=identity(p)
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    assert identity(p)==before
    return dict(path=str(p),sha256=h)
def read(reference,uid=0,limit=32<<20):
    p=Path(reference['path']);before=identity(p)
    assert before['uid']==uid and not before['mode']&0o222 and before['size']<=limit
    raw=p.read_bytes();assert identity(p)==before and hashlib.sha256(raw).hexdigest()==reference['sha256']
    return json.loads(raw)
def save(path,value,mode=0o440,gid=1000):
    p=Path(path);raw=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC|os.O_NOFOLLOW,mode)
    try:
        os.fchown(fd,0,gid);os.fchmod(fd,mode)
        view=memoryview(raw)
        while view:
            n=os.write(fd,view);assert n>0;view=view[n:]
        os.fsync(fd)
    finally:os.close(fd)
    fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return ref(p)
def mkdir(path,uid=0,gid=0,mode=0o700):
    p=Path(path);p.mkdir(mode=mode);os.chown(p,uid,gid);os.chmod(p,mode)
def run(*argv,timeout=60):
    return subprocess.check_output(list(map(str,argv)),text=True,timeout=timeout).strip()
def props(unit,keys):return dict(x.split('=',1) for x in run('systemctl','show','-p',','.join(keys),unit).splitlines())
def until(function,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=function()
        if value:return value
        time.sleep(.1)
    raise TimeoutError('bounded controller phase expired')
def namespace(path):
    s=Path(path).stat();return dict(device=s.st_dev,inode=s.st_ino)
def absent_units(units):
    for unit in units:
        assert props(unit,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job=''),unit
        assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists(),unit

def pid1(unit,iid,boot):
    rows=[json.loads(v) for v in run('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+unit,'INVOCATION_ID='+iid).splitlines() if v]
    return [r for r in rows if r.get('_PID')=='1' and r.get('_UID')=='0' and r.get('UNIT')==unit and r.get('INVOCATION_ID')==iid and r.get('_BOOT_ID')==boot.replace('-','')]
def success(unit,iid,boot):
    rows=[r for r in pid1(unit,iid,boot) if r.get('MESSAGE','').endswith('Deactivated successfully.')]
    assert len(rows)==1
    return rows[0]
def closed(unit):
    p=props(unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])
    return p['ActiveState'] in ('inactive','failed') and all(p[k] in ('0','') for k in ('MainPID','ControlPID','ControlGroup','Job')) and not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
def beneath(value,roots):
    value=value.removesuffix(' (deleted)')
    return any(value==r or value.startswith(r+'/') for r in roots)
def decode_mount(value):return re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),value)
def consumer_rows(root,image,private_namespace=None):
    """All-process namespace/mount/fd/maps check. Unreadable live processes refuse."""
    roots=[str(root),str(image)];matches=[];mounts=[];namespace_pids=[];namespace_handles=[]
    for p in Path('/proc').glob('[0-9]*'):
        try:
            ns=namespace(p/'ns/mnt')
            if private_namespace is not None and ns==private_namespace:namespace_pids.append(int(p.name))
            for line in (p/'mountinfo').read_text().splitlines():
                target=decode_mount(line.split()[4])
                if beneath(target,roots):mounts.append(dict(pid=int(p.name),target=target,namespace=ns))
            for link in ('cwd','root','exe'):
                try:value=os.readlink(p/link)
                except FileNotFoundError:continue
                if beneath(value,roots):matches.append(dict(pid=int(p.name),link=link,path=value))
            for fd in (p/'fd').iterdir():
                try:
                    value=os.readlink(fd)
                    if private_namespace is not None and value.startswith('mnt:[') and namespace(fd)==private_namespace:namespace_handles.append(dict(pid=int(p.name),fd=fd.name,namespace=private_namespace))
                except FileNotFoundError:continue
                if beneath(value,roots):matches.append(dict(pid=int(p.name),fd=fd.name,path=value))
            for line in (p/'maps').read_text().splitlines():
                parts=line.split(None,5)
                if len(parts)==6 and beneath(parts[5],roots):matches.append(dict(pid=int(p.name),mapping=parts[0],path=parts[5]))
        except (FileNotFoundError,ProcessLookupError):
            if not p.exists():
                continue
            # A zombie group leader can still have running siblings. Only a
            # stable, fully exited, single-task group can have no resources.
            try:
                if 'Kthread:\t1' in (p/'status').read_text():
                    continue
                if exited_group(p):
                    continue
            except (FileNotFoundError, ProcessLookupError):
                if not p.exists():
                    continue
            raise RuntimeError('process changed during consumer closure: '+p.name)
    return dict(matching_mounts=mounts,consumers=matches,namespace_pids=namespace_pids,namespace_handles=namespace_handles)
def no_consumers(root,image,private_namespace=None):
    result=consumer_rows(root,image,private_namespace)
    assert all(not value for value in result.values()),result
    return result

def exited_group(p):
    """Check the task group on both sides of the empty kernel references."""
    def sample():
        raw=(p/'stat').read_text()
        pid=raw.split(' ',1)[0]
        row=raw.rsplit(') ',1)[1].split()
        values=dict(a.split(':',1) for a in (p/'status').read_text().splitlines() if ':' in a)
        if pid!=p.name or row[0]!='Z' or int(row[17])!=1 or int(row[19])<=0:
            return None
        for k,v in [('State','Z (zombie)'),('Threads','1'),('Pid',pid),('Tgid',pid),('Kthread','0')]:
            if values.get(k,'').strip()!=v:
                return None
        if sorted(t.name for t in (p/'task').iterdir())!=[pid]:
            return None
        return pid,int(row[19]),p.stat().st_ino
    before=sample()
    if not before:
        return False
    try:
        (p/'ns/mnt').stat()
    except FileNotFoundError:
        pass
    else:
        return False
    if list((p/'fd').iterdir()) or (p/'maps').read_bytes():
        return False
    for link in ('exe','cwd','root'):
        try:
            os.readlink(p/link)
        except FileNotFoundError:
            continue
        return False
    return before==sample()
