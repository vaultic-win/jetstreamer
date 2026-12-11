"""Render/seal the accepted-input inert startup controls; never admit a service."""
import argparse,hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
C=runpy.run_path(str(HERE/'contract.py'));ref,bound=C['ref'],C['bound']
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment');SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'

def write(p,v):
 raw=(json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
 with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
 return ref(p)
def main():
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--revision',required=True);cli.add_argument('--stage',type=Path,required=True);cli.add_argument('--seal',action='store_true');a=cli.parse_args();assert os.geteuid()==0 and __debug__
 git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
 def g(*x):return subprocess.check_output([*git,*x])
 assert g('rev-parse','HEAD').decode().strip()==a.revision and not g('status','--porcelain','--untracked-files=all')
 g('merge-base','--is-ancestor',a.revision,'origin/account-updates')
 for p in HERE.iterdir():assert p.is_file() and g('show',a.revision+':'+str(p.relative_to(REPO)))==p.read_bytes()
 d,s,source=C['accepted_inputs']();draft=C['profile_draft'](d,s,source)
 method=json.loads((HERE/'method-donor.json').read_bytes());donor=bound(method['fixture']);assert donor['fixture_drained'] and donor['actual_historical_worker_started'] is False
 assert ref(method['inert']['path'])==method['inert']
 assert not C['TOOLS'].exists() and not C['FIXTURE'].exists() and not C['STATE'].exists()
 assert a.stage.is_absolute() and not a.stage.exists() and not a.stage.is_relative_to(REPO)
 a.stage.mkdir(mode=0o700)
 write(a.stage/'profile-inputs.json',draft);write(a.stage/'capability.json',s['expected_capability'])
 write(a.stage/'layout-intent.json',dict(schema='foundation-epoch227-98249569-retained-layout-intent-v1',root=str(C['ROOT']),inputs=draft['inputs'],initial_empty=['scratch','output','ledger/compact-indexes/226','ledger/compact-indexes/227']))
 files={name:HERE/name for name in ['startup-controller.py','fixture_support.py','contract.py','source-preparation.json','method-donor.json','epoch227_checkpoint_startup.py','epoch227_split_startup.py']}
 files.update({n:a.stage/n for n in ['profile-inputs.json','capability.json','layout-intent.json']});files['inert']=Path(method['inert']['path']);files['fit.py']=Path(C['FIT']['path'])
 helpers={'auxiliary.py':'4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c','prepare-230.py':'3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609'}
 for name,h in helpers.items():
  p=Path(C['FIT']['path']).parent/name;assert ref(p)['sha256']==h;files[name]=p
 write(a.stage/'asset-bindings.json',{n:ref(p)['sha256'] for n,p in files.items()});files['asset-bindings.json']=a.stage/'asset-bindings.json'
 members=[]
 for name,path in files.items():
  # Source files may be writable Git checkouts; freeze exact metadata copies before Rust sealing.
  staged=a.stage/('sealed-source-'+name)
  with staged.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(path.read_bytes());f.flush();os.fsync(f.fileno())
  members.append(dict(name=name,source=str(staged),sha256=ref(staged)['sha256'],mode=0o555 if name=='inert' else 0o444))
 plan=write(a.stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(C['TOOLS']),members=members))
 if a.seal:
  assert ref(SEALER)['sha256']==SEALER_SHA
  subprocess.run([str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],check=True)
  ctl=runpy.run_path(str(C['TOOLS']/'startup-controller.py'));support=runpy.run_path(str(C['TOOLS']/'fixture_support.py'));ops=runpy.run_path(str(ctl['HELPER']))
  assert ctl['KIT']==ctl['DEPLOYED']==C['TOOLS'] and ctl['ROOT']==C['ROOT'] and ctl['FIXTURE_CPUS']=={28,36}
  ctl['checked_assets'](ops,support)
 result=dict(schema='foundation-227-98249569-startup-controls-prepared-v1',source_revision=a.revision,guard_acceptance=C['GUARD_ACCEPTANCE'],namespace=C['NAMESPACE'],plan=plan,sealed=a.seal,
  command=['sudo','-n','/usr/bin/python3','-IB',str(C['TOOLS']/'startup-controller.py'),'qualify'],new_census=False,fixture_started=False,replay_admitted=False)
 print(json.dumps(write(a.stage/'prepared.json',result)),flush=True)
if __name__=='__main__':main()
