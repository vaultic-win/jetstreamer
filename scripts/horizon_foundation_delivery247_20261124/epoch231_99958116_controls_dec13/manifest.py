"""Exact private revision coverage for all three compilers, prior paths included."""
from pathlib import Path
from hashlib import sha256
import re
import subprocess

if not __debug__:raise RuntimeError('assertions required')
# The original five roots plus the overlap collector's source root.
ROOTS=('tools/horizon257-source-profile','tools/singleton211-launch','jetstreamer-r2/src',
       'jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124',
       'tools/horizon266-overlap-compare')
ROLES=('native','collector','fleet')
PREVIOUS='59ae57f4e689415471f171ed5345bc65149a3c19'


def checked(path):
    assert isinstance(path,str) and path and str(Path(path))==path and not Path(path).is_absolute()
    assert not set(Path(path).parts)&{'.','..'} and not set('\n\r\0\t:')&set(path)
    return path


def carried(contract):
    assert contract['private']==PREVIOUS and set(contract['roles'])==set(ROLES)
    inventories=[]
    for role in ROLES:
        row=contract['roles'][role]
        spec=row['source_manifest']
        assert row['source_revision']==spec['revision' if role=='collector' else 'source_revision']==PREVIOUS
        manifest=spec['source_paths' if role=='collector' else 'sources']
        assert len(manifest)==6189 and all(re.fullmatch('[0-9a-f]{64}',h) and int(h,16) for h in manifest.values())
        inventories.append(manifest)
    assert all(x==inventories[0] for x in inventories)
    return {checked(p) for p in inventories[0]}


def indexed(data):
    assert data.endswith(b'\0')
    fields=data[:-1].decode().split('\0')
    assert len(fields)==len(set(fields))
    names={checked(p) for p in fields}
    assert all(any(p.startswith(root+'/') for root in ROOTS) for p in names)
    assert all(any(p.startswith(root+'/') for p in names) for root in ROOTS)
    return names


def source_set(contract,index,tracked):
    fresh=indexed(index)
    assert fresh==indexed(tracked)
    return carried(contract)|fresh


def decode(names,blobs):
    result={}
    start=0
    for path in sorted(names):
        end=blobs.index(b'\n',start)
        oid,kind,size=blobs[start:end].split()
        assert re.fullmatch(b'[0-9a-f]{40}',oid) and kind==b'blob' and size.isdigit()
        start=end+1;end=start+int(size)
        assert blobs[end:end+1]==b'\n'
        result[checked(path)]=sha256(blobs[start:end]).hexdigest()
        start=end+1
    assert start==len(blobs)
    return result


def mapping(tree,private,contract):
    assert tree.is_absolute() and tree.resolve(strict=True)==tree
    assert re.fullmatch('[0-9a-f]{40}',private) and int(private,16)
    def git(*args,data=None):
        return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(tree),
                '-C',str(tree),*args],input=data,timeout=120)
    def fixed():
        assert git('rev-parse','HEAD').decode().strip()==private
        assert not git('status','--porcelain','--untracked-files=all')
    fixed()
    tracked=git('ls-tree','-rz','--name-only',private,'--',*ROOTS)
    names=source_set(contract,git('ls-files','-z','--',*ROOTS),tracked)
    request=''.join(private+':'+path+'\n' for path in sorted(names)).encode()
    out=decode(names,git('cat-file','--batch',data=request))
    fixed()
    return out
