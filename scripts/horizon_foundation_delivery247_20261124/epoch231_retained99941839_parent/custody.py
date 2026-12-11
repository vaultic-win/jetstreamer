"""Retain proven cache lineage across one exact timed-out build; all new artifacts require independent validation."""
import json, os, re, runpy, subprocess
from pathlib import Path
M=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
IMAGE,DONOR,ref,bound,read,run=(M[k] for k in ('IMAGE','DONOR','ref','bound','read','run'))
DONOR_SHA='a7646a9907add389daae27f6739852224eea099a5f7ca02a9d23daf7cbfc90d4'
EXPECTED={'device': 66305, 'inode': 6275088, 'mode': 33152, 'uid': 0, 'gid': 0, 'links': 1, 'bytes': 12884901888, 'allocated_bytes': 5150265344, 'mtime_ns': 1796986111669698027, 'ctime_ns': 1796986111669698027}
FAILED_KIT=Path('/var/lib/jetstreamer/horizon231-99941839-retained-parent-build-dec11-v1')
FAILED_CAPTURE={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-parent-timeout-dec11-v1/capture.json','sha256':'8b0641cb72dc636a0a268d69d1906104deb5947628981733ab204b4fe5af0e33'}
FAILED_IID='b049089ea0f74fa5ab4b610eca2918eb'
FAILED_UNIT='qa-foundation-231-99941839-retained-parent-build-dec11-v1.service'

def failed_build_fields(capture,launch,admission,props,old_image,current):
    assert capture['schema']=='foundation-231-parent-timeout-capture-v1' and capture['qualified_parent'] is False
    assert capture['systemd']['InvocationID']==launch['owner']['InvocationID']==props['InvocationID']==FAILED_IID
    assert admission['unit']==FAILED_UNIT and admission['target_image']==str(IMAGE)
    assert admission['revision']=='38a1c0e721b959317a64fd77aa32181ffbe98888'
    assert admission['cpus']==[30,31] and admission['time_limit']==1200 and admission['hard_memory_bytes']==28<<30
    assert all(props[k]==v for k,v in dict(ActiveState='failed',Result='timeout',MainPID='0',ControlPID='0',ControlGroup='',Job='').items())
    assert {k:current[k] for k in EXPECTED}==EXPECTED
    for key in ('device','inode','bytes','mode','uid','gid','links'):assert current[key]==old_image[key],key
    assert current['allocated_bytes']>=old_image['allocated_bytes']
    return True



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
    assert d['schema']=='foundation-epoch229-cold-98985338-parent-verified-drain-v1'
    assert d['invocation']==M['DONOR_IID'] and d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    assert d['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    for key in ('admission','launch','build','original_target_custody'):bound(d[key])
    M['file'](d['parent'])
    assert d['parent']['sha256']=='74e8bc5758630e50f3500648b4b85530f28837f276e5d043f3edf9b442cef4e5'
    M['success'](d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    current=metadata(IMAGE)
    capture=bound(FAILED_CAPTURE)
    launch=bound(capture['launch']);assert capture['launch']==ref(FAILED_KIT/'launch.json')
    admission=bound(launch['admission']);assert capture['admission']==launch['admission']==ref(FAILED_KIT/'admission.json')
    old_image=bound(admission['target_custody'])['image']
    props=M['props'](FAILED_UNIT,['ActiveState','Result','MainPID','ControlPID','ControlGroup','Job','InvocationID'])
    failed_build_fields(capture,launch,admission,props,old_image,current)
    assert not (Path('/sys/fs/cgroup/system.slice')/FAILED_UNIT).exists()
    assert not (FAILED_KIT/'verified-drain.json').exists() and not (FAILED_KIT/'output/build.json').exists()
    M['file'](capture['build_log']);M['file'](capture['journal'])
    events=[json.loads(line) for line in run('journalctl','-b','-u',FAILED_UNIT,'-o','json','--no-pager').splitlines()]
    timeout=[e for e in events if e.get('_PID')=='1' and e.get('INVOCATION_ID')==FAILED_IID and 'Service reached runtime time limit' in e.get('MESSAGE','')]
    assert len(timeout)==1 and timeout[0]['_BOOT_ID']==d['boot_id'].replace('-','')
    old=bound(d['original_target_custody'])['image']
    for key in ('device','inode','bytes','mode','uid','gid','links'):assert current[key]==old[key],key
    return r,d,current

def custody():
    donor,d,image=accepted_donor();consumers=no_consumers(image)
    uuid=run('blkid','-p','-s','UUID','-o','value',IMAGE)
    assert uuid==d['image_filesystem_uuid']=='482cfde7-ae3e-4b37-944d-d392fc8819ed'
    fsck=subprocess.check_output(['/usr/sbin/e2fsck','-fn',str(IMAGE)],stderr=subprocess.STDOUT).decode()
    assert metadata(IMAGE)==image
    no_consumers(image)
    return dict(schema='foundation-231-99941839-parent-target-custody-v2',donor=donor,intervening_failed_build=FAILED_CAPTURE,failed_build_is_qualification=False,
        image=image|dict(filesystem_uuid=uuid),boot_id=d['boot_id'],unmounted_filesystem_check=fsck,
        current_loop_devices=0,direct_consumers=0,consumer_check=consumers,replay_admitted=False)
