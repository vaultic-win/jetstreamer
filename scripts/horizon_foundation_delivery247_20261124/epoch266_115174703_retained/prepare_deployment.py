"""Render immutable runtime and asset plans; never seal, admit or start work."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
RUNTIME = Path('/var/lib/jetstreamer/horizon266-115174703-retained-disk-dec13-v1')
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
EXPECTED_METADATA = {'bootstrap-continuity.json': 'b39a49944ea704b569d4e63cc89b50632169e4041a6604a55099325e35dad96e',
 'budget-evidence.json': 'f911ee047634aeda5e3edd7e68286583f9adcdef9b3ffe9b895c78c62dc8932e',
 'preflight.json': 'dfc173e0fb59dfb6830860ebe8291d2b4558d2ac125809e75d11bdab52c7df1c',
 'profile.json': '8572c18eabef0ea3a95a92e8dd5987792148fcd46078ac41520053b23dcd5c48',
 'recorded-extent.json': 'cc4cb92a2f0b20019912378d18656efabeb33015467ddca9cb344eff8484f70c'}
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
    runtime += [(name,checked_source(HERE/name),0o444) for name in ('launch.py','prepare_verification.py','account_controller.py','account_controller_v1.py','render_profile.py','source_policy.py','source-policy.json')]
    common=HERE.parent
    runtime.append(("source_gate.py",checked_source(common/"epoch266_115174703_peer_dispatch_v1/source_gate.py"),0o444))
    assets=[('disk_startup.py',checked_source(HERE/'disk_startup.py'),0o555),
            ('disk_layout.py',checked_source(common/'epoch230_99633916_disk_runtime/disk_layout.py'),0o444),
            ('epoch227_split_startup.py',checked_source(common/'epoch229_98977566_trace/epoch227_split_startup.py'),0o444),
            ('epoch229_demotion_startup.py',checked_source(common/'epoch229_demotion_startup.py'),0o444)]
    assets += [('mount_namespace.py',checked_source(HERE/'mount_namespace.py'),0o444),
               ('worker_exec_probe.py',checked_source(HERE/'worker_exec_probe.py'),0o444)]
    expected={name:EXPECTED_METADATA[name] if name in EXPECTED_METADATA else sha(path) for name,path,_ in runtime}
    assert expected['account_controller.py']=='714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a'
    assert expected['account_controller_v1.py']=='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'
    for file in ('launch.py','verify_private.py'):
        assert (HERE/file).read_text().count(expected['source_policy.py'])==1
    assert len(expected)==len(runtime)==13 and len(assets)==6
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
    assert args.profile_dir==Path("/home/ubuntu/.jetstreamer-private/266-115174703-profile-dec13-v1")
    for name,digest in EXPECTED_METADATA.items():
        path=args.profile_dir/name
        info=path.lstat()
        assert path.resolve()==path and path.is_file() and info.st_nlink==1 and info.st_uid==0
        assert not info.st_mode&0o222 and sha(path)==digest,name
    args.stage.mkdir(mode=0o700)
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
