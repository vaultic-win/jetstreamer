"""The 10-leaf synthetic trace must exist only in the service mount namespace."""
import base64,hashlib,json,os,re,stat
from pathlib import Path

if not __debug__:raise RuntimeError('Assertions required')
BASE=Path('/home/ubuntu/.jetstreamer-private')
ROOT=BASE/'qualification-230-99698428-stock-diagnostic-v1047'
TRACE=ROOT/'trace'
LEAVES=TRACE/'99695960-leaves'
SIZE=1<<20
TMPFS='TemporaryFileSystem='+str(BASE)+':size='+str(SIZE)+',noswap,nodev,nosuid,noexec,mode=0700,uid=1000,gid=1000'
SIGNED='36745e521f55260790353a66e5c2393a69e66f33ec28cdada6af46d61198bc5e'
KEY_HASH='f91ad6913ebf33bc0a78ac413ffab1282ad0482742f0a61f6de58a8f40c7a14d'
TOKEN='TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'
EXPECTED=['D4Cff8Vc22dM3UNjQRNbZsmokcxFRFWw8efkpb6NcDAi','J4ixBuDPauZvcAfzt3ngbDHb3fGEcWZWGNmAL5UFDeCh',
          '6iLFwS89N9c56PxGMMSrZALYRcfxGw2tzSB8yyCbUtw3']
FLAGS={'rw','noexec','nodev','nosuid','noswap'}
sha=lambda x:hashlib.sha256(x).hexdigest()


def mount_record(text):
    matches=[]
    for line in text.splitlines():
        f=line.split()
        if f[4]==str(BASE):matches.append(f)
        assert not f[4].startswith(str(BASE)+'/'),'nested mount in private proof area'
    fields,=matches
    split=fields.index('-')
    assert fields[3]=='/' and fields[split+1]=='tmpfs'
    assert not any(x.startswith(('shared:','master:','propagate_from:')) for x in fields[6:split])
    flags=set(fields[5].split(','))|set(fields[split+3].split(','))
    assert FLAGS<=flags and 'ro' not in flags
    assert re.fullmatch('[0-9]+:[0-9]+',fields[2]) and int(fields[0])>0
    return dict(mount_id=int(fields[0]),dev=fields[2],kind='tmpfs',flags=sorted(FLAGS))


def mount(pid='self',empty=False):
    """Access the child's view through its root. Never create the mount target on the host."""
    p=Path('/proc')/str(pid)
    ns=(p/'ns/mnt').stat()
    # The credentialless child cannot read PID 1 namespaces. The outer controller compares both.
    base=BASE if pid=='self' else p/'root'/str(BASE).lstrip('/')
    before=mount_record((p/'mountinfo').read_text())
    st=base.lstat()
    info=os.statvfs(base)
    assert stat.S_ISDIR(st.st_mode) and (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(1000,1000,0o700)
    assert info.f_blocks*info.f_frsize==SIZE
    assert before['dev']==f'{os.major(st.st_dev)}:{os.minor(st.st_dev)}'
    assert all(info.f_flag & flag for flag in (os.ST_NOEXEC,os.ST_NOSUID,os.ST_NODEV))
    assert not info.f_flag & os.ST_RDONLY
    if empty:assert not list(base.iterdir())
    assert before==mount_record((p/'mountinfo').read_text())
    assert (p/'ns/mnt').stat().st_ino==ns.st_ino
    return dict(**before,device=st.st_dev,inode=st.st_ino,namespace=dict(device=ns.st_dev,inode=ns.st_ino),
                size=SIZE,root=str(BASE),uid=1000,gid=1000,mode=0o700)


def host():
    assert BASE.resolve(strict=True)==BASE and BASE.is_dir() and not os.path.lexists(ROOT)
    s=BASE.stat()
    return dict(device=s.st_dev,inode=s.st_ino)


def private(row,ns,outer):
    assert row['root']==str(BASE) and row['size']==SIZE and row['namespace']==ns
    assert row['flags']==sorted(FLAGS) and row['kind']=='tmpfs'
    assert row['device']!=outer['device'] and row['inode']>0 and row['mount_id']>0
    assert row['dev']==f"{os.major(row['device'])}:{os.minor(row['device'])}"
    assert (row['uid'],row['gid'],row['mode'])==(1000,1000,0o700)
    return True


def prepare(permit):
    """Create only beneath the already-attested private tmpfs, after the permit."""
    now=mount(empty=True)
    assert now==permit['trace_mount'] and private(now,permit['private_namespace'],permit['host_directory'])
    assert now['device']!=Path('/work').stat().st_dev
    for p in (ROOT,TRACE):p.mkdir(mode=0o700)
    assert snapshot(now,False) is None
    return now


def snapshot(expected,written):
    assert mount()==expected
    for x,items in ((BASE,[ROOT]),(ROOT,[TRACE]),(TRACE,[LEAVES] if written else [])):
        s=x.lstat()
        assert x.resolve(strict=True)==x and stat.S_ISDIR(s.st_mode)
        assert (s.st_uid,s.st_gid,s.st_dev,stat.S_IMODE(s.st_mode))==(1000,1000,expected['device'],0o700)
        assert list(x.iterdir())==items
    if not written:return None
    def check(s):
        assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
        assert (s.st_uid,s.st_gid,s.st_dev,s.st_size,stat.S_IMODE(s.st_mode))==(1000,1000,expected['device'],640,0o400)
        return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mode=0o400,uid=s.st_uid,gid=s.st_gid,
                    links=s.st_nlink,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)
    stamp=check(LEAVES.lstat())
    fd=os.open(LEAVES,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
    try:
        assert check(os.fstat(fd))==stamp
        data=os.read(fd,641)
        assert len(data)==640 and not os.read(fd,1) and check(os.fstat(fd))==stamp==check(LEAVES.lstat())
    finally:os.close(fd)
    return dict(path=str(LEAVES),stamp=stamp,sha256=sha(data),data_hex=data.hex(),command_index=14)


def keyset(signed):
    assert sha(signed)==SIGNED
    record=json.loads(signed)['signed_source']['called_writable']
    assert [record[k] for k in ('slot','transaction','key_index','program')]==[99695960,927,8,TOKEN]
    wire=base64.b64decode(record['wire_base64'],validate=True)
    assert len(wire)==625 and sha(wire)==record['wire_sha256']
    assert wire[:1]==b'\x01' and wire[65:69]==bytes([1,0,4,15])
    keys=[wire[69+32*i:101+32*i] for i in [*range(9),10]]
    assert len(set(keys))==10 and sha(b''.join(sorted(keys)))==KEY_HASH
    return keys


def discriminate(data,keys,nominal):
    """Exactly one fanout-16 parent for 10 leaves and one for its 9-leaf inverse."""
    assert len(data)==640 and len(keys)==len(set(keys))==10 and len(nominal)==32
    rows=[(data[i:i+32],data[i+32:i+64]) for i in range(0,640,64)]
    assert [k for k,_ in rows]==sorted(keys)
    token=keys[8]
    assert (token,nominal) in rows
    inverse=[r for r in rows if r[0]!=token]
    assert len(inverse)==9 and sorted(inverse+[(token,nominal)])==rows
    return [sha(b''.join(h for _,h in x)) for x in (rows,inverse)]


def validate(trace,permit,signed,T,values):
    assert private(permit['trace_mount'],permit['private_namespace'],permit['host_directory'])
    assert trace['mount']==permit['trace_mount'] and trace['initially_empty'] is trace['unchanged_after_stdio'] is True
    assert trace['synthetic_only'] is True and trace['historical_cause_proven'] is False
    leaf=trace['leaf']
    assert leaf['path']==str(LEAVES) and leaf['command_index']==14
    s=leaf['stamp']
    assert (s['uid'],s['gid'],s['mode'],s['size'],s['links'])==(1000,1000,0o400,640,1)
    assert s['device']==trace['mount']['device'] and min(s[k] for k in ('inode','mtime_ns','ctime_ns'))>0
    assert re.fullmatch('[0-9a-f]{1280}',leaf['data_hex'])
    raw=bytes.fromhex(leaf['data_hex'])
    assert sha(raw)==leaf['sha256']=='cede123d61c70487bb39bd6975cc052cb43152900a03e09f9eb6cbc3689b5f3c' and list(values)==EXPECTED
    keys=keyset(signed)
    assert keys[8]==T['decode32'](TOKEN)
    delta,inverse,nominal=map(T['decode32'],EXPECTED)
    assert discriminate(raw,keys,nominal)==[delta.hex(),inverse.hex()]
    assert T['merkle'](T['rows'](raw))==delta
    return dict(leaf_sha256=sha(raw),count=10,without_token=9,signed_keys=KEY_HASH,
                synthetic_store=EXPECTED,historical_cause_proven=False)
