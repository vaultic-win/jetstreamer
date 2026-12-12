"""Restore canonical sources after a private V3 commit; retain older live copies.

This changes only an isolated source checkout. It does not build or publish.
"""
import argparse,hashlib,json,os,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
N='tools/singleton211-launch/src/native262/foundation_roster'
FILES=(N+'.rs',N+'/disk230.rs',N+'/focused.rs',N+'/verification_handoff.rs','jetstreamer-r2/src/fleet/focused_foundation.rs')
BASE='a268c51482f4ba82c8ed43854bc6c8ade59b241d'

def git(*args):return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()

def plan(private,read):
    out={};ledger={}
    for name in FILES:
        actual=read(private,name);canonical=read(BASE,name)
        old=name[:-3]+'_retained230_99698428.rs'
        assert read(private,old)==read(BASE,old),'older live compiled copy changed'
        new=name[:-3]+'_startup264_v3.rs'
        out[new]=actual;out[name]=canonical
        ledger[name]=dict(compiled=new,sha256=sha(actual),canonical_sha256=sha(canonical),
                          previous_copy=old,previous_sha256=sha(read(BASE,old)))
    return out,ledger

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--private',required=True);cli.add_argument('--apply',action='store_true')
    args=cli.parse_args();assert git('rev-parse','HEAD').decode().strip()==args.private and not git('status','--porcelain')
    git('merge-base','--is-ancestor',BASE,args.private)
    read=lambda rev,name:git('show',rev+':'+name)
    out,ledger=plan(args.private,read)
    manifest=HERE/'prepared/startup3-relocations.json';assert not manifest.exists()
    for name,body in out.items():
        p=TREE/name
        if name in FILES:assert p.read_bytes()==read(args.private,name)
        else:assert not p.exists(),p
    record=dict(schema='foundation-264-startup3-restored-private-sources-v1',private=args.private,base=BASE,canonical=ledger,
                previous_live_copies_preserved=True,compiled=False,production_admitted=False,publication_authorized=False)
    if args.apply:
        for name,body in out.items():
            p=TREE/name;t=p.with_name('.'+p.name+'.restore264') if name in FILES else p
            with t.open('xb') as f:
                os.fchown(f.fileno(),1000,1000);os.fchmod(f.fileno(),0o644);f.write(body);f.flush();os.fsync(f.fileno())
            if name in FILES:os.replace(t,p)
        with manifest.open('x') as f:
            os.fchown(f.fileno(),1000,1000);os.fchmod(f.fileno(),0o644);json.dump(record,f,sort_keys=True,indent=2);f.write('\n')
        for name in FILES:assert (TREE/(name[:-3]+'_retained230_99698428.rs')).read_bytes()==read(BASE,name[:-3]+'_retained230_99698428.rs')
    print(json.dumps(dict(record,written=args.apply),sort_keys=True))
if __name__=='__main__':main()
