"""Capture/revalidate a future released cache; never access it on import."""
import fcntl,json,os,re,runpy,subprocess,sys
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
IMAGE,ref,bound,read,run=(M[k] for k in ('IMAGE','ref','bound','read','run'))
def metadata(path):
    s=path.lstat();assert path.resolve(strict=True)==path and path.is_file()
    return dict(path=str(path),device=s.st_dev,inode=s.st_ino,mode=s.st_mode,uid=s.st_uid,gid=s.st_gid,links=s.st_nlink,
        bytes=s.st_size,allocated_bytes=s.st_blocks*512,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)
def is_image_stat(st,identity):return st.st_dev==identity['device'] and st.st_ino==identity['inode']
def mount_can_expose_image(fields,identity):
    assert len(fields)>=6 and re.fullmatch(r'[0-9]+:[0-9]+',fields[2]), 'invalid mount device'
    return tuple(int(x) for x in fields[2].split(':')) == (os.major(identity['device']),os.minor(identity['device']))
def no_consumers(identity):
    # Resolve every attached loop backing object by identity, including alternate hardlink/bind names.
    assert not run('losetup','-j',IMAGE)
    for entry in Path('/sys/block').glob('loop*/loop/backing_file'):
        try:
            name=entry.read_text().strip()
            if name:
                path=Path(name if name.startswith('/') else '/'+name)
                assert not is_image_stat(path.stat(),identity),('loop image consumer',entry,path)
        except FileNotFoundError:
            # A disappearing loop is harmless only after its backing_file also disappeared.
            assert not entry.exists(),entry
    count=0;namespaces=set()
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            for leaf in ('cwd','root','exe'):
                try:assert not is_image_stat((proc/leaf).stat(),identity),('process consumer',proc/leaf)
                except FileNotFoundError:pass
            for fd in (proc/'fd').iterdir():
                try:assert not is_image_stat(fd.stat(),identity),('fd image consumer',fd)
                except FileNotFoundError:pass
            for line in (proc/'maps').read_text().splitlines():
                fields=line.split(None,5)
                if len(fields)>=5:
                    dev=tuple(int(x,16) for x in fields[3].split(':'))
                    assert not (dev==(os.major(identity['device']),os.minor(identity['device'])) and int(fields[4])==identity['inode']),('mapped image consumer',proc)
            ns=(proc/'ns/mnt').stat().st_ino
            if ns not in namespaces:
                namespaces.add(ns)
                for line in (proc/'mountinfo').read_text().splitlines():
                    fields=line.split()
                    # File bind aliases retain the backing file's device. Unrelated
                    # credential/tmpfs mounts cannot expose this ext4 image inode.
                    if not mount_can_expose_image(fields,identity):continue
                    target=re.sub(r"\\([0-7]{3})",lambda m:chr(int(m[1],8)),fields[4])
                    # A bind mounted through an unrelated name still exposes the same inode.
                    try:assert not is_image_stat((proc/'root'/target.lstrip('/')).stat(),identity),('bound image consumer',proc,target)
                    except FileNotFoundError:
                        assert not proc.exists(),('unresolved live namespace mount',proc,target)
            count+=1
        except (FileNotFoundError,ProcessLookupError):continue
    assert not run('losetup','-j',IMAGE)
    return dict(processes_checked=count,mount_namespaces_checked=len(namespaces),loops=0,matching_consumers=0)


def check_donor_image(d,image):
    original=bound(d['original_target_custody'])['image']
    for k in ('path','device','inode','mode','uid','gid','links','bytes'):
        assert original[k]==image[k],k
    assert image['allocated_bytes']==d['target_image_postexit_allocated_bytes']
    import datetime
    cutoff=datetime.datetime.fromisoformat(d['observed_at']).timestamp()
    assert max(image[k] for k in ('mtime_ns','ctime_ns'))/1e9 <= cutoff,'image changed since donor drain'
    if d['schema']=='foundation-212-91664048-parent-verified-drain-v1':
        assert image['mtime_ns']==image['ctime_ns']==1797029683377816252

def capture(donor_ref):
    d=M['donor_binding'](donor_ref); image=metadata(IMAGE)
    assert (image['device'],image['inode'],image['mode'],image['uid'],image['gid'],image['links'],image['bytes'])==(66305,6275088,0o100600,0,0,1,M['IMAGE_BYTES'])
    check_donor_image(d,image)
    consumers=no_consumers(image)
    uuid=run('blkid','-p','-s','UUID','-o','value',IMAGE);assert uuid==d['image_filesystem_uuid']==M['IMAGE_UUID']
    fsck=subprocess.check_output(['/usr/sbin/e2fsck','-fn',str(IMAGE)],stderr=subprocess.STDOUT).decode()
    assert metadata(IMAGE)==image
    no_consumers(image);M['donor_binding'](donor_ref)
    c=dict(schema='foundation-227-98257605-cache-custody-v1',donor=donor_ref,donor_invocation=d['invocation'],
        image=image|dict(filesystem_uuid=uuid),boot_id=d['boot_id'],unmounted_filesystem_check=fsck,
        current_loop_devices=0,direct_consumers=0,consumer_check=consumers,replay_admitted=False,
        capture_actor=ref(__file__),capture_common=ref(Path(__file__).resolve().parent/'common.py'),
        cache_artifacts_trusted=False,requires_complete_cargo_readback=True)
    M['released_fields'](c,donor_ref,d);return c

def custody(binding):
    expected=bound(binding['released_custody']);d=M['donor_binding'](binding['donor_drain'])
    M['released_fields'](expected,binding['donor_drain'],d)
    current=capture(binding['donor_drain'])
    # No implicit move to a later cache generation, even if it also passed a compiler.
    assert current['image']==expected['image'] and current['donor']==expected['donor']
    return current

def main():
    assert __debug__ and os.geteuid()==0 and len(sys.argv)==5 and sys.argv[1]=='capture'
    donor={'path':sys.argv[2],'sha256':sys.argv[3]};out=Path(sys.argv[4])
    assert out.is_absolute() and not out.exists() and out.parent.is_dir()
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(json.dumps(M['save'](out,capture(donor))))
if __name__=='__main__':main()
