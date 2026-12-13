"""Prepare exact runtime and asset deployment plans. Never seal or run the candidate."""
import argparse,hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;TREE=HERE.parents[2]
R=runpy.run_path(str(HERE/'render.py'));C=R['C'];P=R['X']['P'];STATE=C['STATE']
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=45)
def rows(revision,files):
 def source(path):
  name=str(path.relative_to(TREE));data=path.read_bytes()
  assert git('show',revision+':'+name)==data
  if name in files:assert data==files[name].encode()
  return path
 metadata=('profile.json','preflight.json','recorded-extent.json','production-slot-ranges.json','resource-selection.json')
 runtime=[(name,source(HERE/'prepared'/name),0o444) for name in metadata]
 runtime += [(name,source(HERE/name),0o444) for name in ('launch.py','prepare_verification.py','account_controller.py','source_gate.py','epoch-hashes.txt','mount_policy.py','peer_dispatch.py','peer227_dispatch.py','peer229_strict.py','peer_transition.py','peer_policy.py')]
 common=HERE.parent
 assets=[('disk_startup.py',source(HERE/'disk_startup.py'),0o555),('disk_layout.py',source(common/'epoch230_99633916_disk_runtime/disk_layout.py'),0o444),('epoch227_split_startup.py',source(common/'epoch229_98977566_trace/epoch227_split_startup.py'),0o444),('epoch229_demotion_startup.py',source(common/'epoch229_demotion_startup.py'),0o444)]
 return runtime,assets

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--revision',required=True);parser.add_argument('--stage',required=True,type=Path);args=parser.parse_args()
 assert __debug__ and os.geteuid()==0
 tip=git('rev-parse','origin/account-updates').decode().strip();git('merge-base','--is-ancestor',args.revision,tip)
 files,overlay=R['render']();runtime,assets=rows(args.revision,files)
 for _,path,_ in runtime+assets:assert git('show',tip+':'+str(path.relative_to(TREE)))==path.read_bytes()
 assert args.stage.is_absolute() and args.stage.resolve()==args.stage and not args.stage.exists()
 assert not STATE.exists();args.stage.mkdir(mode=0o700)
 def save(name,doc):
  data=C['encode'](doc);path=args.stage/name
  with path.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
  return C['pin'](path,C['sha'](data))
 plans={}
 for label,destination,members in [('runtime',STATE,runtime),('assets',STATE/'assets',assets)]:
  plans[label]=save(label+'-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(destination),members=[dict(name=n,source=str(path),sha256=C['sha'](path.read_bytes()),mode=mode) for n,path,mode in members]))
 assert C['sha'](SEALER.read_bytes())==SEALER_SHA
 commands=[[str(SEALER),r['path'],'--plan-sha256',r['sha256'],'--self-sha256',SEALER_SHA] for r in plans.values()]
 result=dict(schema='foundation-264-114156709-runtime-deployment-preparation-v1',source_revision=args.revision,checked_tip=tip,plans=plans,commands=commands,canonical_state_created=False,compiler_started=False,production_admitted=False,publication_authorized=False)
 print(json.dumps(dict(prepared=save('prepared.json',result),**result),sort_keys=True))
if __name__=='__main__':main()
