"""Render immutable runtime and asset plans; never seal, admit or start work."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
RUNTIME = Path('/var/lib/jetstreamer/horizon264-114149276-retained-disk-v3')
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
EXPECTED_METADATA = {
    "profile.json": "c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8",
    "preflight.json": "bcd6948c78c7f43da43de6c28e531cb27630b683c45a7ceadb88154f8ba1372c",
    "recorded-extent.json": "e98b9fc93e005b102dc0e5d3013b575364d1889606d9d6e92093281a2e33ed15",
    "production-slot-ranges.json": "3b105b6f10cf59d8171d99d6f55151176929674cd5cb99c25a67f2d4c6901f2c",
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
    runtime += [(name,checked_source(HERE/name),0o444) for name in ('launch.py','render_profile.py','prepare_verification.py','account_controller.py','retry_policy.py','source_gate.py','epoch-hashes.txt','mount_policy.py','failure_policy.py')]
    common=HERE.parent
    assets=[('disk_startup.py',checked_source(HERE/'disk_startup.py'),0o555),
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
