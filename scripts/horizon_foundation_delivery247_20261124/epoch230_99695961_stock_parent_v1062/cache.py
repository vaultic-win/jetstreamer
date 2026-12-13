"""Authenticate a single previously drained E231 target and make an independent E230 copy."""
import hashlib,json,os,re,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
Q=HERE if HERE==C['CONTROL'] else HERE.with_name('epoch231_retained99958116_parent_retry_v2')
I=runpy.run_path(str((HERE if HERE==C['CONTROL'] else HERE.with_name('epoch231_99958116_launcher_v4'))/'operator_io.py'))
D=runpy.run_path(str(Q/'donor.py'))
T=runpy.run_path(str(HERE/'retained_protocol.py'))
ref,bound,run=I['ref'],I['read'],I['run']
IMAGE,SEED=C['IMAGE'],C['SEED']


def stamp(path):
    s=path.lstat();assert path.resolve(strict=True)==path and path.is_file()
    return dict(path=str(path),device=s.st_dev,inode=s.st_ino,mode=s.st_mode,uid=s.st_uid,gid=s.st_gid,links=s.st_nlink,
        bytes=s.st_size,allocated_bytes=s.st_blocks*512,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)
def is_image_stat(st,identity):return st.st_dev==identity['device'] and st.st_ino==identity['inode']
def mount_can_expose_image(fields,identity):
    assert len(fields)>=6 and re.fullmatch(r'[0-9]+:[0-9]+',fields[2]), 'invalid mount device'
    return tuple(int(x) for x in fields[2].split(':')) == (os.major(identity['device']),os.minor(identity['device']))
def no_consumers(identity):
    # Resolve every attached loop backing object by identity, including alternate hardlink/bind names.
    assert not run('losetup','-j',identity['path'])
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
    assert not run('losetup','-j',identity['path'])
    return dict(processes_checked=count,mount_namespaces_checked=len(namespaces),loops=0,matching_consumers=0)


def check_donor_image(d,image):
    original=bound(d['original_target_custody'])['image']
    for k in ('path','device','inode','mode','uid','gid','links','bytes'):
        assert original[k]==image[k],k
    assert image['allocated_bytes']==d['target_image_postexit_allocated_bytes']
    import datetime
    cutoff=datetime.datetime.fromisoformat(d['observed_at']).timestamp()
    assert max(image[k] for k in ('mtime_ns','ctime_ns'))/1e9 <= cutoff,'image changed since donor drain'

def products(d,read):
    build=read(d['build']);result={}
    for key in ('cargo_artifacts','test_cargo_artifacts'):
        for row in read(build[key]):
            for f in row['filenames']:
                name=f['image_relative_path'];p=Path(name)
                assert not p.is_absolute() and '..' not in p.parts and p.parts[0]=='target'
                assert result.setdefault(name,f['sha256'])==f['sha256']
    assert len(result)==d['unique_cargo_files_rehashed_from_unmounted_ext4']==1981
    for name,sha in [('build-'+d['invocation']+'.jsonl',d['cargo_build_stream_sha256']),('test-build-'+d['invocation']+'.jsonl',d['cargo_test_stream_sha256']),('target/release/jetstreamer-node.d',d['cargo_source_depfile_sha256']),(d['native_build_script_output_image_path'],d['native_build_script_output_sha256'])]:assert name not in result;result[name]=sha
    cfg=read(d['preparation'])['exact_compiler_recipe']['parent'];result['sealed-native/librocksdb.a']=cfg['static_rocksdb']['sha256']
    return result

def readback(image,files):
    for name,digest in files.items():
        assert '"' not in name and not Path(name).is_absolute() and '..' not in Path(name).parts
        with subprocess.Popen(['/usr/sbin/debugfs','-R','cat "/'+name+'"',str(image)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as cmd:
            with cmd.stdout as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
            assert cmd.wait()==0 and actual==digest,(name,actual,digest)
    return hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def map_hash(files):
    return hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def metadata(read):
    d=D['metadata'](D['DONOR'],read)
    prior=read(C['OLD_CUSTODY'])
    assert prior['schema']=='foundation-231-99958116-cache-clone-v1'
    assert prior['donor']==D['DONOR'] and prior['donor_invocation']==D['IID']
    assert prior['copy_cgroup_drained'] is True and prior['copy_pid1_success']
    assert prior['original_image']==C['SEED_FIELDS']|dict(filesystem_uuid=C['SEED_UUID'])
    assert prior['original_sha256']==prior['clone_sha256_before_uuid_change']==C['SEED_SHA']
    inventory=products(d,read)
    expected=dict(files_checked=1986,before_uuid=C['PRODUCTS'],after_uuid=C['PRODUCTS'])
    assert len(inventory)==1986 and map_hash(inventory)==C['PRODUCTS']
    assert prior['declared_cache_products']==expected
    assert prior['image']['filesystem_uuid'] not in (C['SEED_UUID'],C['IMAGE_UUID'])
    assert prior['image']['path']!=str(IMAGE) and prior['image']['inode']!=C['SEED_FIELDS']['inode']
    source=read(read(d['build'])['source_receipt'])
    assert source['registry_package_digests']['sha256']==C['REGISTRY']
    assert C['digest'](C['encode'](read(source['registry_package_digests'])))==C['REGISTRY']
    return dict(drain=D['DONOR'],source=d['source_manifest'],iid=d['invocation'],unit=d['unit'],custody=C['OLD_CUSTODY'],
        protocol=T['from_metadata'](D['DONOR'],d,read),inventory=expected,products=C['PRODUCTS'],seed=C['SEED_FIELDS'],
        uuid=C['SEED_UUID'],sha256=C['SEED_SHA'])


def file_check(r):
    p=Path(r['path'])
    s=stamp(p)
    assert s['uid']==0 and not s['mode']&0o222 and s['links']>0
    with p.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==r['sha256']
    assert stamp(p)==s
    return p


def donor():
    def success(unit,iid,cursor,boot):
        assert I['closed'](unit)
        assert I['success'](unit,iid,boot)['__CURSOR']==cursor
    d=D['inspect_donor'](D['DONOR'],dict(bound=bound,file=file_check,success=success))
    seed=stamp(SEED)
    assert seed==C['SEED_FIELDS']
    check_donor_image(d,seed)
    consumers(seed)
    assert run('blkid','-p','-s','UUID','-o','value',SEED)==C['SEED_UUID']
    assert stamp(SEED)==seed
    return seed


def consumers(identity):
    before=stamp(Path(identity['path']))
    assert identity==before
    result=no_consumers(identity)
    I['no_consumers'](identity['path'],identity['path'])
    assert stamp(Path(identity['path']))==before
    return result


def blocks(image):
    actual=stamp(image)
    assert actual['path']==str(IMAGE) and actual['bytes']==12<<30
    assert (actual['uid'],actual['gid'],actual['mode'],actual['links'])==(0,0,0o100600,1)
    assert actual['device']==C['SEED_FIELDS']['device'] and actual['inode']!=C['SEED_FIELDS']['inode']
    assert 0<actual['allocated_bytes']<=actual['bytes']
    return actual


def inspect(image):
    assert blocks(IMAGE)==image
    consumers(image)
    assert run('blkid','-p','-s','UUID','-o','value',IMAGE)==C['IMAGE_UUID']
    checked=subprocess.check_output(['/usr/sbin/e2fsck','-fn',IMAGE],stderr=subprocess.STDOUT).decode()
    assert blocks(IMAGE)==image
    consumers(image)
    return checked


def copy():
    """Only writable path is the new volume directory. Never attach or alter the donor."""
    assert stamp(SEED)==C['SEED_FIELDS'] and not os.path.lexists(IMAGE) and not list(IMAGE.parent.iterdir())
    d=D['metadata'](D['DONOR'],bound)
    check_donor_image(d,C['SEED_FIELDS'])
    files=products(d,bound)
    assert map_hash(files)==C['PRODUCTS']
    assert ref(SEED)==C['pin'](SEED,C['SEED_SHA']) and stamp(SEED)==C['SEED_FIELDS']
    subprocess.run(['/usr/bin/cp','--sparse=always','--reflink=never','--no-clobber',SEED,IMAGE],check=True)
    assert blocks(IMAGE)['inode']!=C['SEED_FIELDS']['inode']
    assert ref(IMAGE)['sha256']==C['SEED_SHA'] and stamp(SEED)==C['SEED_FIELDS']
    assert readback(IMAGE,files)==C['PRODUCTS']
    assert run('blkid','-p','-s','UUID','-o','value',IMAGE)==C['SEED_UUID']
    subprocess.run(['/usr/sbin/tune2fs','-U',C['IMAGE_UUID'],IMAGE],stdout=subprocess.DEVNULL,check=True)
    checked=subprocess.check_output(['/usr/sbin/e2fsck','-fn',IMAGE],stderr=subprocess.STDOUT).decode()
    assert readback(IMAGE,files)==C['PRODUCTS']
    assert run('blkid','-p','-s','UUID','-o','value',IMAGE)==C['IMAGE_UUID']
    with IMAGE.open('rb') as f:os.fsync(f.fileno())
    fd=os.open(IMAGE.parent,os.O_DIRECTORY|os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
    assert stamp(SEED)==C['SEED_FIELDS']
    return dict(seed=C['SEED_FIELDS'],image=blocks(IMAGE),uuid=C['IMAGE_UUID'],before_uuid_sha256=C['SEED_SHA'],
        inventory=metadata(bound)['inventory'],clean_check=checked,donor=D['DONOR'],copy_only=True)


def check_copy(row,accepted):
    assert row['seed']==C['SEED_FIELDS'] and row['donor']==D['DONOR'] and row['copy_only'] is True
    assert row['uuid']==C['IMAGE_UUID'] and row['before_uuid_sha256']==C['SEED_SHA']
    assert row['inventory']==accepted['inventory'] and row['clean_check']
    image=row['image']
    assert image['path']==str(IMAGE) and image['device']==row['seed']['device'] and image['inode']!=row['seed']['inode']
    assert (image['uid'],image['gid'],image['mode'],image['links'],image['bytes'])==(0,0,0o100600,1,12<<30)
    assert 0<image['allocated_bytes']<=image['bytes']
    return image
