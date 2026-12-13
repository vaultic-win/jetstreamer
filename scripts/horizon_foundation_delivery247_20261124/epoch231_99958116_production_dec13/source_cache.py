"""Read exact Git blobs in bounded batches. Never cache PID 1, mounts, files or report evidence."""
from pathlib import Path
from hashlib import sha1,sha256
import re
import subprocess

if not __debug__:raise RuntimeError('assertions required')
REPO='/home/ubuntu/workspace/jetstreamer'


def git(*args,raw=None):
    return subprocess.check_output(['/usr/bin/git','--no-replace-objects','--no-optional-locks',
        '-c','safe.directory='+REPO,'-C',REPO,*args],input=raw,timeout=45)


def tip():
    text=git('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[a-f0-9]{40}',text) and int(text,16)
    return text


def corpus(bindings,read,current):
    """Supply source hashes from each submitted compiler manifest and each restored ledger."""
    result={}
    def add(rev,rows):
        assert re.fullmatch('[0-9a-f]{40}',rev) and int(rev,16)
        target=result.setdefault(rev,{})
        for path,digest in rows.items():
            p=Path(path)
            assert not p.is_absolute() and str(p)==path and '..' not in p.parts and not set(path)&set(':\0\r\n')
            assert re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
            assert target.setdefault(path,digest)==digest
    for scope in [bindings]+[read(bindings[k])['scope_bindings'] for k in ('retained227_controls','delivery256_controls','donor_controls')]:
        ledger=read(scope['source_policy'])
        add(current,ledger['published'])
        if 'restored' in ledger:add(ledger['restored'],ledger['published'])
        for role in ('native','collector','fleet'):
            b=read(scope[role])
            add(b['source_revision'],b['source_hashes'])
    return result


def batched(expected,command=git):
    verified={}
    store={}
    for rev,rows in expected.items():
        keys=sorted(rows)
        for i in range(0,len(keys),32):
            group=keys[i:i+32]
            raw=''.join(rev+':'+p+'\n' for p in group).encode()
            returned=command('cat-file','--batch',raw=raw)
            position=0
            for p in group:
                start=returned.index(b'\n',position)
                oid,kind,size=returned[position:start].split()
                assert kind==b'blob' and size.isdigit() and re.fullmatch(b'[0-9a-f]{40}',oid)
                end=start+1+int(size)
                assert returned[end:end+1]==b'\n'
                data=returned[start+1:end]
                assert sha1(b'blob '+size+b'\0'+data,usedforsecurity=False).hexdigest().encode()==oid
                digest=sha256(data).hexdigest()
                assert digest==rows[p] and store.setdefault(digest,data)==data
                verified[rev+':'+p]=digest
                position=end+1
            assert position==len(returned)
    def lookup(*args,**kwargs):
        if len(args)==2 and args[0]=='show' and not kwargs and args[1] in verified:
            return store[verified[args[1]]]
        return command(*args,**kwargs)
    return lookup
