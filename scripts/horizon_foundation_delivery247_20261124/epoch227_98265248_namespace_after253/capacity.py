"""Require the active E264 registration and exact accepted E253 V3 staged controls."""
from datetime import datetime
import hashlib, json, os, runpy, stat, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
PAIR=(
 'd4f99d80f089c8279713703996f6599afc5b3ea64dd44b6236b68c7c33f84465',
 'c4d7d419ddb0298d387382c39f53a1e3b30d02858be1cb69cad3045cac708678',
 'dddb637c836bbb3b7155134e554539e23ea484c44c00c2148a10794ce714cdc5',
 'aa5628f5c442ac132a0e88b7681356bbb0b499ff07a2b932d8c010c83edab1f4',
 '57e65b486406d3fae46aae408af1c152ea698a22056c8a36f588e1c1426ac02a',
 '8d04541548436c7582dc31921de514b4ac6489a7a8798c4087aecc10b5e495c0')
CLAIM='1d905f0e948dfeca89d082e7a967fef848d8d32b6dc96c2469cf8353ae9c3044'
INV='c3bb745e256642c9a1d7aa581ce7c88f'
ADMIT='8d5a0cbe865f83843a7f31691b845d62c96f50ff382d67b631143faf97185b00'
LAUNCH='31288f6b1fcdcc8a5e67991384a6a30e5d73840ba8736081b7dc9b81556fb3d1'
REV='3059499cd61d3c9e7cfbf2a0d111b0f59496d714'
NATIVE_SHA='1bb0eb665237588f5a0e2a2885eada99d6b8e506ce3197df2bd75cd4bec6acb9'
NATIVE=dict(path=str(V/'horizon253-staged-controls-dec13-v3-native/native-roster-release.json'),sha256=PAIR[2])
CPUS={38,39,40,41}
RAM=3<<30
DISK={180:(12<<30)+(144<<20),90:144<<20}
DURATION=180
HEADROOM=90


def identity(p):
    p=Path(p)
    s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns,
                uid=s.st_uid,gid=s.st_gid,mode=stat.S_IMODE(s.st_mode))


def ref(p):
    p=Path(p); before=identity(p)
    assert before['uid']==0 and not before['mode']&0o222 and before['size']<=512<<20
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC),'rb') as stream:
        fd=os.fstat(stream.fileno())
        assert (fd.st_dev,fd.st_ino,fd.st_size)==(before['device'],before['inode'],before['size'])
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    assert identity(p)==before
    return dict(path=str(p),sha256=digest)


def packet(q,read,completion=None):
    refs=q['arguments'](q['ORIGINAL'],PAIR,CLAIM,completion)
    q['checked'](refs)
    pair=refs['staged']
    assert pair['release']==NATIVE
    release=read(NATIVE)
    assert release['source_revision']==REV and release['build']==pair['native']
    assert release['roster']['sha256']==NATIVE_SHA
    assert release['roster']==read(pair['native'])['artifact']
    s=q['STATE']
    c=read(pair['claim'])
    assert c['invocation_id']==INV and c['unit']==q['UNIT']
    assert c['evidence']==[q['pin'](s/'admission.json',ADMIT),q['pin'](s/'launch.json',LAUNCH)]
    return refs


def deadline(value,now,seconds):
    cut=datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
    assert cut-1800<=now<cut-seconds-HEADROOM
    return cut


def check_report(q,report,read,refs,now,seconds):
    assert Path(report['path']).parent.name.startswith('horizon-foundation-seven-lane-v')
    assert int(Path(report['path']).parent.name.split('-v')[-1])>=1037
    return deadline(q['report'](report,refs,read,now),now,seconds)


def review(root,report,read,closed,completion=None,seconds=DURATION):
    q=runpy.run_path(str(HERE/'staged253.py'))
    refs=packet(q,read,completion)
    cut=check_report(q,report,read,refs,time.time(),seconds)
    proof=q['validate'](refs,report,root,read,ref,closed)
    assert proof['staged']==refs['staged'] and proof['roster']==read(NATIVE)['roster']
    assert proof['publication_authorized'] is False and proof['release']==NATIVE
    assert cut==deadline(proof['deadline'],time.time(),seconds)
    return dict(controls=refs,proof=proof,report=report,report_deadline_unix=cut)


def live(basis,kit,cpus,ram,disk,report,read,props,reviewed,seconds=DURATION):
    assert (set(cpus),ram,disk,seconds)==(CPUS,RAM,DISK[seconds],seconds)
    assert reviewed['report']==report
    q=runpy.run_path(str(HERE/'staged253.py'))
    refs=reviewed['controls']
    cut=check_report(q,report,read,refs,time.time(),seconds)
    assert cut==reviewed['report_deadline_unix']
    assert reviewed['proof']['staged']==refs['staged']
    assert basis['completion']==report
    assert 0<=time.time()-basis['recorded_unix_seconds']<90
    run=runpy.run_path(str(HERE/'fit.py'))
    ops=dict(CPUS=set(cpus),props=props,bound=read)
    result=run['guarded'](basis,kit,cpus,ram,disk,refs,report,ops)
    assert reviewed['proof']['checked_source']==q['Q']['origin']()
    assert 0<=time.time()-basis['recorded_unix_seconds']<90 and time.time()+seconds+HEADROOM<cut
    assert result['registered_controller_227'] is None
    return dict(result,report_deadline_unix=cut)
