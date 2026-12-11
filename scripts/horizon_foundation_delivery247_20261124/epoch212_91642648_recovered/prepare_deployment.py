"""Render immutable runtime and asset plans; never seal, admit or start work."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
RUNTIME = Path('/var/lib/jetstreamer/horizon212-91642648-recovered-disk-dec11-v1')
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def ref(path): return dict(path=str(path),sha256=sha(path))
def put(path,body):
    data=(json.dumps(body,indent=2,sort_keys=True)+'\n').encode()
    with path.open('xb') as out:
        os.fchmod(out.fileno(),0o400);out.write(data);out.flush();os.fsync(out.fileno())
    return ref(path)
def git(*args):
    return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=30)
def source(path,revision):
    assert git('show',revision+':'+str(path.relative_to(TREE)))==path.read_bytes(),path
    return path

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--revision',required=True)
    cli.add_argument('--profile-dir',required=True,type=Path)
    cli.add_argument('--stage',required=True,type=Path)
    args=cli.parse_args()
    assert os.geteuid()==0 and __debug__
    revision=git('rev-parse',args.revision).decode().strip()
    assert args.stage.is_absolute() and args.stage.resolve()==args.stage and not args.stage.exists()
    args.stage.mkdir(mode=0o700)
    expected={'profile.json':'1049bba38d91eefa049eef0c7f003d53d1ff25f74b9baedf8fda07445897298a',
              'preflight.json':'655e6518f34b6de89d37a735d6d9bdacffcdcedf0b7d5b1935395a8a4b8122a9',
              'recorded-extent.json':'1a408ad4b26a53552af10b95bdb25bf0e1eace057b810bc46b65595fa4f2ae8e',
              'compiled-source.json':'c9f6921ca85fb91852b244016a2a2243ef51ba6c5651c0145a0b9a0dc0a8e0a4'}
    for name,digest in expected.items():assert sha(args.profile_dir/name)==digest
    runtime=[(name,args.profile_dir/name,0o444) for name in expected]
    runtime += [(name,source(HERE/name,revision),0o444) for name in ('seal_profile.py','launch.py','prepare_verification.py')]
    common=HERE.parent
    assets=[('disk_startup.py',source(HERE/'disk_startup.py',revision),0o555),
            ('disk_layout.py',source(common/'epoch230_99633916_disk_runtime/disk_layout.py',revision),0o444),
            ('epoch227_split_startup.py',source(common/'epoch229_98977566_trace/epoch227_split_startup.py',revision),0o444),
            ('epoch229_demotion_startup.py',source(common/'epoch229_demotion_startup.py',revision),0o444)]
    plans={}
    for kind,destination,rows in [('runtime',RUNTIME,runtime),('assets',RUNTIME/'assets',assets)]:
        doc=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(destination),members=[dict(name=name,source=str(path),sha256=sha(path),mode=mode) for name,path,mode in rows])
        plans[kind]=put(args.stage/(kind+'-plan.json'),doc)
    assert sha(SEALER)==SEALER_SHA
    result=dict(plans=plans,source_revision=revision,sealer=ref(SEALER),canonical_state_created=False,compiler_started=False,production_admitted=False,
                commands=[[str(SEALER),v['path'],'--plan-sha256',v['sha256'],'--self-sha256',SEALER_SHA] for v in plans.values()])
    proof=put(args.stage/'prepared.json',result)
    print(json.dumps(dict(prepared=proof,**result)))
if __name__=='__main__':main()
