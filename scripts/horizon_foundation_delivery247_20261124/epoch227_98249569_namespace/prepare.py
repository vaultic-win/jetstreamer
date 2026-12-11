"""Render/seal a workerless namespace only from an actual accepted parent; never launch."""
import argparse,hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
C=runpy.run_path(str(HERE/'contract.py'))
ref,bound=C['ref'],C['bound']
def save(p,d):
 with p.open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(d,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
 return ref(p)
def main():
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--parent-drain',nargs=2,required=True);cli.add_argument('--revision',required=True);cli.add_argument('--stage',type=Path,required=True);cli.add_argument('--seal',action='store_true');a=cli.parse_args()
 assert __debug__ and os.geteuid()==0
 parent_ref=dict(zip(('path','sha256'),a.parent_drain))
 assert parent_ref==C['PARENT_DRAIN']
 parent=bound(parent_ref);build=bound(parent['build']);cap=C['parent_fields'](parent,build)
 git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
 def g(*x):return subprocess.check_output([*git,*x])
 assert g('ls-remote','origin','refs/heads/account-updates').decode().split()[0]==g('rev-parse','origin/account-updates').decode().strip()
 assert g('rev-parse','HEAD').decode().strip()==a.revision and not g('status','--porcelain','--untracked-files=all')
 g('merge-base','--is-ancestor',a.revision,'origin/account-updates');g('merge-base','--is-ancestor',parent['source_revision'],'origin/account-updates')
 execution_sources={name:(REPO/name).read_text() for name in C['EXECUTION_FILES']}
 C['execution_order_fields'](execution_sources,parent['native_registered_checkout_inputs'])
 for name,digest in parent['native_registered_checkout_inputs'].items():assert hashlib.sha256(g('show','origin/account-updates:'+name)).hexdigest()==digest,name
 for f in HERE.iterdir():assert f.is_file() and g('show','origin/account-updates:'+str(f.relative_to(REPO)))==f.read_bytes()
 for r in (parent['parent'],C['PARENT']['worker'],C['GUARD'],C['FIT']):assert ref(r['path'])==r
 assert Path(C['PARENT']['worker']['path']).stat().st_size==C['WORKER_BYTES']
 worker=bound(C['PARENT']['worker_acceptance']);assert worker['artifact']==C['PARENT']['worker'] and worker['cgroup_drained'] is worker['private_mount_namespace_drained'] is True
 names=C['PARENT']['checkpoint_names'];predecessor=C['PARENT']['predecessor_segment']
 for r in (names,predecessor):assert ref(r['path'])==r
 donor=bound(C['DONOR']);rows=C['held_rows'](donor,names,predecessor)
 for row in rows:
  assert C['identity'](row['path'])=={k:row[k] for k in C['identity'](row['path'])}
  if row['kind'] in ('genesis','checkpoint_names','predecessor_manifest'):assert ref(row['path'])['sha256']==row['sha256']
 kit=C['KIT'];assert not kit.exists() and not C['ROOT'].exists()
 node=dict(path=str(kit/'node'),sha256=parent['parent']['sha256']);worker=dict(path=str(kit/'worker'),sha256=C['PARENT']['worker']['sha256'])
 env={'PATH':'/usr/bin:/bin','LANG':'C','RUST_LOG':'info','RUST_MIN_STACK':'67108864','RAYON_NUM_THREADS':'2','SOLANA_RAYON_THREADS':'2','TOKIO_WORKER_THREADS':'2','JETSTREAMER_ALLOW_CANDIDATE_RUNTIME':'1','JETSTREAMER_HISTORICAL_WORKER_V1_6_25':worker['path'],'JETSTREAMER_NETWORK':'mainnet','JETSTREAMER_PRIVATE_RUN_ROOT':str(C['ROOT']/'state'),'JETSTREAMER_SKIP_SNAPSHOT_VERIFY':'0','JETSTREAMER_VERIFY_SNAPSHOTS':'1','JETSTREAMER_FORCE_LEGACY_INDEX':'1','CLOUDSDK_CONFIG':str(C['ROOT']/'scratch/empty-gcloud'),'CLOUDSDK_CORE_DISABLE_PROMPTS':'1','TMPDIR':str(C['ROOT']/'scratch')}
 runner=dict(path=str(kit/'fixture.py'),sha256=ref(HERE/'fixture.py')['sha256'])
 d=dict(resources=C['LIMITS'],semantic_contract=C['SEMANTICS'],execution_source_hashes={name:parent['native_registered_checkout_inputs'][name] for name in C['EXECUTION_FILES']},schema='foundation-227-98249569-retained-workerless-scope-v1',node=node,worker=worker,argv=C['exact_argv'](node['path']),environment=env,bindings=rows,metadata_aliases=[],checkpoint_names=names,predecessor_segment=predecessor,guard=C['GUARD'],worker_cpu=28,guard_cpu=31,expected_capability=cap|{'worker_path':worker['path']},source=dict(native_release=C['NATIVE'],fit_helper=C['FIT'],runner=runner,parent_verified_drain=parent_ref),worker_started=False,production_admitted=False,publication_authorized=False)
 C['scope_fields'](d)
 stage=a.stage;assert stage.is_absolute() and not stage.exists() and not stage.is_relative_to(REPO);stage.mkdir(mode=0o700)
 prospective=save(stage/'prospective-inputs.json',d)
 source=save(stage/'source.json',dict(schema='foundation-227-98249569-retained-namespace-source-v1',source_revision=a.revision,parent_verified_drain=parent_ref,worker_acceptance=C['PARENT']['worker_acceptance'],held_input_donor=C['DONOR'],prospective_inputs=dict(path=str(kit/'prospective-inputs.json'),sha256=prospective['sha256'])))
 members=[]
 for name in ['fixture.py','contract.py','parent-contract.json','source-preparation.json','held-input-donor.json']:
  f=HERE/name;members.append(dict(name=name,source=str(f),sha256=ref(f)['sha256'],mode=0o444))
 for name in ['source.json','prospective-inputs.json']:
  f=stage/name;members.append(dict(name=name,source=str(f),sha256=ref(f)['sha256'],mode=0o444))
 for name,r in [('node',parent['parent']),('worker',C['PARENT']['worker'])]:members.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o555))
 plan=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=members))
 if a.seal:
  sealer=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment');expected='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853';assert ref(sealer)['sha256']==expected
  subprocess.run([str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',expected],check=True)
 result=dict(plan=plan,sealed=a.seal,fixture_started=False,payload_scanned=False,root_command=['sudo','-n','/usr/bin/python3','-IB',str(kit/'fixture.py'),'qualify'])
 print(json.dumps(save(stage/'prepared.json',result)))
if __name__=='__main__':main()
