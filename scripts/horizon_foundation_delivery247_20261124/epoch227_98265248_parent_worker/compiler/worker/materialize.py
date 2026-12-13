"""Materialize the pinned Git blobs into the compiler's new, private tmpfs and verify every byte."""
from pathlib import Path
import hashlib,json,os,subprocess
def materialize(checkout,revision,scope_path,source,env,expected):
    data=scope_path.read_bytes();assert hashlib.sha256(data).hexdigest()==expected['sha256']
    scope=json.loads(data)
    listing=subprocess.check_output(['git','-c','safe.directory='+str(checkout),'-C',checkout,'ls-tree','-r',revision,'--','.cargo/config.toml','historical-runtime/v1_6_25','historical-runtime/fixtures','historical-runtime/protocol-schema'],env=env,text=True)
    tree={p:(mode,oid) for line in listing.splitlines() for header,p in [line.split('\t',1)] for mode,kind,oid in [header.split()] if kind=='blob'}
    assert len(tree)==len(scope)==expected['files'] and sum(s['bytes'] for s in scope)==expected['bytes'] and not list(source.iterdir())
    assert set(tree)=={s['file'] for s in scope}
    with subprocess.Popen(['git','-c','safe.directory='+str(checkout),'-C',checkout,'cat-file','--batch'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as git:
        for s in scope:
            path=Path(s['file'])
            assert not path.is_absolute() and '..' not in path.parts and tree[str(path)]==(s['mode'],s['git']) and s['mode'] in ('100644','100755')
            git.stdin.write(s['git'].encode()+b'\n');git.stdin.flush()
            oid,kind,length=git.stdout.readline().split()
            assert (oid.decode(),kind,int(length))==(s['git'],b'blob',s['bytes'])
            data=git.stdout.read(int(length));assert git.stdout.read(1)==b'\n' and hashlib.sha256(data).hexdigest()==s['sha256']
            dest=source/path;dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            with dest.open('xb') as f:f.write(data)
            dest.chmod(0o500 if s['mode']=='100755' else 0o400)
        git.stdin.close();assert git.wait()==0
    for s in scope:assert hashlib.sha256((source/s['file']).read_bytes()).hexdigest()==s['sha256']
    return len(scope)
