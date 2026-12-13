"""Render and validate the detached E227 native and fleet source overlay."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
D='scripts/horizon_foundation_delivery247_20261124/'
PACKAGE=D+'epoch227_after229_dispatch_v1/'
DATA=D+'epoch227_98265248_retained/source-preparation.json'
DATA_SHA='8ba42d6cf5c9ab78ba0bfd15e91f9e85c60aca95ef1e8166fdfa0283664f308e'
MAP=D+'epoch229_99001853_retained/prepared/aliases.json'
MAP_SHA='d34eaa5ba0fa73a0a70a58af347348ad843979246e2af28167dccc941f26c77b'
OPERATOR='1a337041987b8f0d9f4cc7c5e89fe85b617f7d71'
PREVIOUS='247ea88fe43315943eaff524756c8aebe20c93f3'
PRIOR=runpy.run_path(str(HERE.parent/'epoch227_98265248_controls/overlay.py'))
E=runpy.run_path(str(HERE/'extensions.py'))
R=PRIOR['R'].copy()
R['SELECTORS']={role:list(rows) for role,rows in R['SELECTORS'].items()}
R['SELECTORS']['native'].extend(('native262::foundation_roster::verification_handoff::tests::'+name,False)
                             for name in E['NATIVE_TESTS'])
names=re.findall(r'    fn (retained_98265248_\w+)\(', (REPO/E['MODULE']).read_text())
assert len(names)==len(set(names))==9
R['SELECTORS']['collector']=[('checkpoint227_overlap::retained98265248::tests::'+n,False) for n in names]
DONOR,RESTORED,NEW,SHA=(R[k] for k in ('DONOR','RESTORED','NEW','sha'))
INSERTS=(E['REGISTRY'],E['MAIN'],E['COMPARE'])
CHANGED=(*PRIOR['CHANGED'],*INSERTS)
EXTENSIONS=(E['VERIFY'],E['PEER'],E['MODULE'],E['DATA'],E['FIXTURE'])
ROOT=Path('/home/ubuntu/.jetstreamer-private')
BUILD=ROOT/'foundation227-triple-private-v1032-dec13'
RESTORE=ROOT/'foundation227-triple-restored-v1032-dec13'
def git(*args,root=REPO,stdin=None):
    return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects',
        '-c','safe.directory='+str(root),'-C',str(root),*args],input=stdin)


def blob(revision,name):
    assert re.fullmatch('[0-9a-f]{40}',revision)
    assert not Path(name).is_absolute() and '..' not in Path(name).parts
    return git('show',revision+':'+name)


def blobs(revision,files,root=None):
    """Rehash published Git blobs in batches, with a separate optional tree check."""
    assert re.fullmatch('[0-9a-f]{40}', revision)
    names=sorted(set(files));out={}
    assert all(n and not Path(n).is_absolute() and '..' not in Path(n).parts
               and all(c not in n for c in ('\n','\r',':','\0')) for n in names)
    for first in range(0,len(names),80):
        block=names[first:first+80]
        data=git('cat-file','--batch',stdin=''.join(revision+':'+n+'\n' for n in block).encode())
        i=0
        for name in block:
            line=data.index(b'\n',i)
            oid,kind,size=data[i:line].split()
            assert kind==b'blob' and len(oid)==40
            i=line+1;raw=data[i:i+int(size)]
            assert len(raw)==int(size) and data[i+len(raw)]==10
            i+=len(raw)+1
            if root is not None:
                path=root/name
                assert path.resolve(strict=True)==path and path.read_bytes()==raw
            out[name]=SHA(raw)
        assert i==len(data)
    return out


def delta(a,b):
    return dict((name,status) for status,name in
        (line.split('\t') for line in git('diff','--name-status','--no-renames',a,b).decode().splitlines()))


def overlay():
    private,retained,public=PRIOR['overlay']()
    for name in PRIOR['CHANGED']:
        alias=public[name]
        assert blob(PREVIOUS,alias)==private[name]
        retained[alias]=SHA(private[name])
    for name in INSERTS:
        retained.setdefault(name,SHA(blob(PREVIOUS,name)))
    delta=E['extend']({n:private.get(n,blob(PREVIOUS,n)) for n in INSERTS})
    private.update(delta)
    for name in INSERTS:public[name]=name[:-3]+'_after227_98265248.rs'
    assert len(private)==len(set(public.values()))==17
    assert all(SHA(raw)!=retained[name] for name,raw in private.items())
    return private,retained,public


def check_basis(base):
    git('merge-base','--is-ancestor',PREVIOUS,base)
    private,retained,public=overlay()
    assert blobs(base,retained)==retained
    assert SHA(blob(base,DATA))==DATA_SHA
    assert not git('ls-tree','-r','--name-only',base,'--',*(public[n] for n in INSERTS))
    assert blobs(base,[*EXTENSIONS,NEW],REPO)==blobs(base,[*EXTENSIONS,NEW])
    assert SHA(blob(base,E['FIXTURE']))=='f8a102d894f9c1b16d6f489ce884a5f5d5a76e0637a9a66052e1e7043df6181d'
    assert json.loads(blob(base,E['DATA']))==json.loads(blob(base,DATA))['observed_checkpoints']
    for name in ('account_controller.py','launch.py','operators.py','controls.py','overlay.py','extensions.py',
                 'dispatch.py','verify_private.py','source_proof.py','prepare_verification.py','install_verification.py'):
        assert blob(base,PACKAGE+name)==(HERE/name).read_bytes()
    return private,retained,public


def summary(base,private,retained,public):
    return dict(schema='foundation-227-98265248-controls-triple-overlay-v1',base=base,
        prior_overlay=PREVIOUS,extensions=blobs(base,EXTENSIONS),
        donor=DONOR,operator=OPERATOR,restored_donor=RESTORED,retained=retained,
        paths={n:dict(compiled_sha256=SHA(raw),compiled_copy=public[n]) for n,raw in private.items()},
        new_module=dict(path=NEW,sha256=SHA((REPO/NEW).read_bytes())),test_fixture=dict(path=DATA,sha256=DATA_SHA),
        selectors=json.loads(json.dumps(R['SELECTORS'])),changes=sorted(CHANGED),compiled=False,admission_issued=False)


def digest(doc):
    return SHA((json.dumps(doc,sort_keys=True,indent=2)+'\n').encode())


def revision_check(base,revision,private):
    assert git('show','-s','--format=%P',revision).decode().strip()==base
    assert delta(base,revision)==dict.fromkeys(private,'M')
    for n,data in private.items():
        assert blob(revision,n)==data,n


def verify(base,revision,restored,tip):
    private,retained,public=check_basis(base)
    revision_check(base,revision,private)
    assert git('show','-s','--format=%P',restored).decode().strip()==revision
    assert delta(base,restored)=={public[n]:'A' for n in INSERTS}
    git('merge-base','--is-ancestor',restored,tip)
    for name,h in retained.items():
        assert SHA(blob(tip,name))==h,name
    for n,data in private.items():
        assert blob(restored,public[n])==blob(tip,public[n])==data,n
    for name in (NEW,DATA,*EXTENSIONS):
        assert blob(tip,name)==blob(base,name)
    scripts=git('ls-tree','-r','--name-only',base,'--',PACKAGE).decode().splitlines()
    assert scripts and blobs(base,scripts,REPO)==blobs(tip,scripts)
    return summary(base,private,retained,public)


def write_detached(root,expected,files):
    assert os.geteuid()!=0 and root in (BUILD,RESTORE) and root.resolve(strict=True)==root
    assert git('rev-parse','HEAD',root=root).decode().strip()==expected
    assert git('rev-parse','--abbrev-ref','HEAD',root=root)==b'HEAD\n'
    assert not git('status','--porcelain',root=root)
    for name in files:
        path=root/name
        assert path.resolve()==path
        if git('ls-tree',expected,'--',name):
            assert path.read_bytes()==blob(expected,name) and path.stat().st_nlink==1
        else:
            assert not path.exists() and not path.is_symlink()
    for name,data in files.items():
        path=root/name
        with path.open('wb' if path.exists() else 'xb') as f:
            f.write(data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('review','private','restore','verify'))
    parser.add_argument('--base',required=True)
    parser.add_argument('--review-sha')
    parser.add_argument('--revision')
    parser.add_argument('--restored')
    args=parser.parse_args()
    assert __debug__
    private,retained,public=check_basis(args.base)
    review=summary(args.base,private,retained,public)
    if args.mode!='review':
        assert args.review_sha==digest(review)
    if args.mode=='private':
        write_detached(BUILD,args.base,private)
    if args.mode=='restore':
        revision_check(args.base,args.revision,private)
        write_detached(RESTORE,args.revision,{**{n:blob(args.base,n) for n in private},
            **{public[n]:private[n] for n in INSERTS}})
    if args.mode=='verify':
        assert verify(args.base,args.revision,args.restored,args.restored)==review
    print(json.dumps(dict(review=review,review_sha=digest(review)),sort_keys=True))


if __name__=='__main__':
    main()
