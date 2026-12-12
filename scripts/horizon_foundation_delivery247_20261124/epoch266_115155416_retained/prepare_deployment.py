"""Render immutable runtime and asset plans; never seal, admit or start work."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
RUNTIME = Path('/var/lib/jetstreamer/horizon266-115155416-retained-disk-dec12-v1')
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
EXPECTED_METADATA = {
    "bootstrap-continuity.json": "2cf2c145318f9320ea3e53d587ef19772da0aa6d2ba5cd9c2afca63f84a83625",
    "profile.json": "1d037258af4ca9e239d6c39acd6c9ed5c10ea4ef7c89aa39b408781e56eb44e2",
    "preflight.json": "f644b417790fc18172a297b976996acbc6e01f897e195b8fcfecdae4180db5a2",
    "recorded-extent.json": "40dbc5973b0d9109eb667a7619b5e0654ca8cb8d1cf502687b23ff2b584714cb",
}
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

def deployment_rows(profile_dir, checked_source):
    runtime=[(name,profile_dir/name,0o444) for name in EXPECTED_METADATA]
    runtime += [(name,checked_source(HERE/name),0o444) for name in ('launch.py','render_profile.py','prepare_verification.py','account_controller.py')]
    common=HERE.parent
    assets=[('disk_startup.py',checked_source(HERE/'disk_startup.py'),0o555),
            ('worker_exec_probe.py',checked_source(HERE/'worker_exec_probe.py'),0o444),
            ('mount_namespace.py',checked_source(common/'epoch266_115155416_namespace_v2/mount_namespace.py'),0o444),
            ('disk_layout.py',checked_source(common/'epoch230_99633916_disk_runtime/disk_layout.py'),0o444),
            ('epoch227_split_startup.py',checked_source(common/'epoch229_98977566_trace/epoch227_split_startup.py'),0o444),
            ('epoch229_demotion_startup.py',checked_source(common/'epoch229_demotion_startup.py'),0o444)]
    return runtime, assets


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
    for name,digest in EXPECTED_METADATA.items():assert sha(args.profile_dir/name)==digest
    runtime, assets = deployment_rows(args.profile_dir, lambda p: source(p,revision))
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
