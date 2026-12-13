"""Render immutable runtime and asset plans; never seal, admit or start work."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
RUNTIME = Path('/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v1')
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
EXPECTED_METADATA = {'compiled-source.json': 'e472bc403656b9c293db49aac77176961e2f40fb5d90089fff09f595ffff4557', 'preflight.json': '58037abbb1d3b7261ab9ee843c27ff8221b4fec96ac763dde013467503d17d61', 'profile.json': '4d09c3bbb8f2334102dcdcf4930365d0372f80d1b042707178f0740b949301f8', 'prospective-inputs.json': '9a9e8cadf205f6e81a28f179dd8de7ce55b00c610a3aaab342f631c2c1f9fc90', 'recorded-extent.json': 'beda539061ad693f738e8af42ead78b645d86648b61b5c6a844d25fc0da6acbc'}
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
    runtime += [(name,checked_source(HERE/name),0o444) for name in ('launch.py','prepare_verification.py','account_controller.py','basis.json','source_policy.py','source-policy.json')]
    common=HERE.parent
    runtime.append(("source_gate.py",checked_source(common/"epoch264_114156709_after212_dispatch_v1/source_gate.py"),0o444))
    assets=[('disk_startup.py',checked_source(HERE/'disk_startup.py'),0o555),
            ('disk_layout.py',checked_source(common/'epoch230_99633916_disk_runtime/disk_layout.py'),0o444),
            ('epoch227_split_startup.py',checked_source(common/'epoch229_98977566_trace/epoch227_split_startup.py'),0o444),
            ('epoch229_demotion_startup.py',checked_source(common/'epoch229_demotion_startup.py'),0o444)]
    assets += [('mount_namespace.py',checked_source(common/'epoch212_91692166_namespace/mount_namespace.py'),0o444),
               ('worker_exec_probe.py',checked_source(HERE/'worker_exec_probe.py'),0o444)]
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
    assert git('rev-parse','HEAD').decode().strip()==revision and not git('status','--porcelain')
    git('merge-base','--is-ancestor',revision,'origin/account-updates')
    assert not RUNTIME.exists() and not RUNTIME.is_symlink()
    assert args.profile_dir==Path("/home/ubuntu/.jetstreamer-private/212-91692166-profile-from-namespace-dec13-v1")
    for name,digest in EXPECTED_METADATA.items():
        path=args.profile_dir/name
        info=path.lstat()
        assert path.resolve()==path and path.is_file() and info.st_nlink==1 and info.st_uid==0
        assert not info.st_mode&0o222 and sha(path)==digest,name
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
