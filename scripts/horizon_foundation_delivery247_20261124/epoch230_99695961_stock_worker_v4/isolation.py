"""Prove a private UID-1000 service. Only the authorized fixture creates an empty scratch layout."""
from pathlib import Path
import os
import re
import stat

if not __debug__:raise RuntimeError('Assertions required')
FIELDS=('CapInh','CapPrm','CapEff','CapBnd','CapAmb')
OPTIONS=['PrivateMounts=yes','MountFlags=private']
BAD=('shared:','master:','propagate_from:')
HOST=dict(device=66305,inode=542357)


def identity(raw):
    status=dict(line.split(':',1) for line in raw.splitlines() if ':' in line)
    assert all(status[n].split()==['1000']*4 for n in ('Uid','Gid'))
    assert status['NoNewPrivs'].strip()=='1'
    assert all(int(status[k],16)==0 for k in FIELDS)
    return dict(uid=1000,gid=1000,no_new_privileges=True,capabilities={k:0 for k in FIELDS})


def table(text,T):
    lines=[line.split() for line in text.splitlines()]
    assert lines and len(lines)==len({r[0] for r in lines})
    for row in lines:
        flags=row[6:row.index('-')]
        assert not any(x.startswith(BAD) for x in flags),('propagation fields',row[0],flags)
    marker=T['mount_record'](text)
    tmp,=[r for r in lines if r[4]==str(T['BASE'])]
    work,=[r for r in lines if r[4]=='/work']
    assert work[2]!=tmp[2] and work[3]=='/' and work[work.index('-')+1]=='tmpfs'
    flags=set(work[5].split(','))|set(work[work.index('-')+3].split(','))
    assert {'rw','nosuid','nodev','noswap'}<=flags and 'ro' not in flags
    assert sum(r[2]==tmp[2] for r in lines)==1
    assert sum(r[2]==work[2] for r in lines)==1
    assert not any(r[4].startswith('/work/') for r in lines)
    return dict(trace=marker,work_mount_id=int(work[0]),work_device=work[2],propagation='private',aliases=0)


def host(T):
    outer=T['host']()
    assert outer==HOST
    fd=os.open(T['BASE'],os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        st=os.fstat(fd)
        assert (st.st_dev,st.st_ino)==(outer['device'],outer['inode'])
        fields=Path('/proc/self/fdinfo/'+str(fd)).read_text().splitlines()
        m,=[int(r.split()[1]) for r in fields if r.startswith('mnt_id:')]
        assert m>0
    finally:os.close(fd)
    p=Path('/proc/1/ns/mnt').stat()
    assert T['host']()==outer
    return dict(**outer,mount_id=m,namespace=dict(device=p.st_dev,inode=p.st_ino))


def verify(row,mount,host):
    assert row['identity']==dict(uid=1000,gid=1000,no_new_privileges=True,capabilities={k:0 for k in FIELDS})
    table=row['table']
    assert table['trace']=={k:mount[k] for k in ('mount_id','dev','kind','flags')}
    assert table['propagation']=='private' and table['aliases']==0
    assert table['work_device']!=mount['dev'] and re.fullmatch(r'[0-9]+:[0-9]+',table['work_device'])
    assert table['work_mount_id']>0 and table['work_mount_id']!=mount['mount_id']
    assert host['device']==HOST['device'] and host['inode']==HOST['inode']
    assert mount['namespace']!=host['namespace'] and host['namespace']['inode']>0
    assert mount['mount_id']!=host['mount_id']>0 and mount['device']!=host['device']
    assert mount['inode']>0 and mount['inode']!=host['inode']
    assert row['initially_empty'] is True and row['work_empty'] is True
    return True


def capture(T,pid='self'):
    proc=Path('/proc')/str(pid)
    wd=Path('/work') if pid=='self' else proc/'root/work'
    creds=identity((proc/'status').read_text())
    record=table((proc/'mountinfo').read_text(),T)
    now=T['mount'](pid,empty=True)
    info=wd.stat()
    assert stat.S_ISDIR(info.st_mode) and not list(wd.iterdir())
    assert info.st_uid==info.st_gid==1000 and stat.S_IMODE(info.st_mode)==0o700
    assert record['work_device']==f'{os.major(info.st_dev)}:{os.minor(info.st_dev)}'
    assert record==table((proc/'mountinfo').read_text(),T) and creds==identity((proc/'status').read_text())
    return now,dict(identity=creds,table=record,initially_empty=True,work_empty=True)


def fixture_result(T,admission,permit,stamp):
    """Only after the fixture start. Test the two directories, never execute a compiler."""
    assert stamp==permit['trace_mount'] and T['snapshot'](stamp,False) is None
    assert verify(permit['isolation'],stamp,permit['host_mount'])
    return dict(schema='foundation-230-stock-worker-v4-isolation-fixture-v1',unit=permit['unit'],
                invocation_id=permit['owner']['InvocationID'],admission=admission,
                mount=stamp,proof=permit['isolation'],empty_trace=True,compiler_started=False,
                payload_opened=False,publication_authorized=False,replay_admitted=False)
