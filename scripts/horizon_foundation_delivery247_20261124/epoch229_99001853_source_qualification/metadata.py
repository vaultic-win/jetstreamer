"""Stable sealed-metadata reading; no host operation during import."""
import hashlib,json,re,stat
from pathlib import Path
def need(ok,message):
    if not ok:raise ValueError(message)
def sha_ok(s):return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None and int(s,16)!=0
def reference(path):
    p=Path(path);a=p.lstat();need(p.resolve()==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1,'canonical regular input')
    with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
    b=p.lstat();need((a.st_dev,a.st_ino,a.st_ctime_ns,a.st_size)==(b.st_dev,b.st_ino,b.st_ctime_ns,b.st_size),'input drift')
    return dict(path=str(p),sha256=d)
def bound(r):
    p=Path(r['path']);m=p.lstat();need(m.st_uid==0 and not m.st_mode&0o222 and m.st_size<=32<<20,'sealed metadata input')
    need(set(r)=={'path','sha256'} and sha_ok(r['sha256']) and reference(p)==r,'bound metadata digest')
    return json.loads(p.read_bytes())
