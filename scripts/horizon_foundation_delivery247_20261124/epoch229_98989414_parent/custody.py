"""Reuse only the last successfully drained parent image after exact no-consumer custody."""
import json, os, re, runpy, subprocess
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
IMAGE,DONOR,ref,bound,read,run=(M[k] for k in ('IMAGE','DONOR','ref','bound','read','run'))
DONOR_SHA='51743b214d4ba6875680c7cca146be29f28635690bc4c1c2721732bb7387fe44'
EXPECTED={'device': 66305, 'inode': 4084181, 'bytes': 12884901888, 'mode': 33152, 'uid': 0, 'gid': 0, 'links': 1, 'allocated_bytes': 5605908480, 'mtime_ns': 1797051491544664475, 'ctime_ns': 1797051491544664475}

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

def accepted_donor():
    r=ref(DONOR/'verified-drain.json');assert r['sha256']==DONOR_SHA
    d=bound(r)
    assert d['schema']=='foundation-212-91671049-parent-verified-drain-v1'
    assert d['invocation']==M['DONOR_IID'] and d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    assert d['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    for key in ('admission','launch','build','original_target_custody'):bound(d[key])
    M['file'](d['parent'])
    assert d['parent']['sha256']=='08ef44f6e750aea0bacfa1934f2adb144ffb683b876ea8622160295914c59d9b'
    M['success'](d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    current=metadata(IMAGE)
    assert {k:current[k] for k in EXPECTED}==EXPECTED,current
    assert d['target_image_postexit_allocated_bytes']==current['allocated_bytes']
    old=bound(d['original_target_custody'])['image']
    for key in ('device','inode','bytes','mode','uid','gid','links'):assert current[key]==old[key],key
    return r,d,current

def custody():
    donor,d,image=accepted_donor();consumers=no_consumers(image)
    uuid=run('blkid','-p','-s','UUID','-o','value',IMAGE)
    assert uuid==d['image_filesystem_uuid']=='2ec1357b-d0b1-4310-8558-abca28cb2272'
    fsck=subprocess.check_output(['/usr/sbin/e2fsck','-fn',str(IMAGE)],stderr=subprocess.STDOUT).decode()
    assert metadata(IMAGE)==image
    no_consumers(image)
    return dict(schema='foundation-229-98994104-bank98989414-parent-target-custody-v1',donor=donor,
        image=image|dict(filesystem_uuid=uuid),boot_id=d['boot_id'],unmounted_filesystem_check=fsck,
        current_loop_devices=0,direct_consumers=0,consumer_check=consumers,replay_admitted=False)
