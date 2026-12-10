"""Root-only metadata deployment after actual Bank drain; never admit a fixture."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

BASE=Path('/var/lib/jetstreamer')
PREP=BASE/'horizon264-114135306-replay-preparation-dec10-v1'
KIT=BASE/'horizon264-114135306-workerless-dec10-v1'
SOURCE='scripts/horizon_foundation_delivery247_20261124/'
FILES={'fixture.py':SOURCE+'epoch264_114135306_namespace.py',
       'seal_profile.py':SOURCE+'epoch264_114135306_standalone/seal_profile.py',
       'prepare_inputs.py':SOURCE+'epoch264_114135306_standalone/prepare_inputs.py',
       'seal_namespace.py':SOURCE+'epoch264_114135306_standalone/seal_namespace.py'}
SEALER=BASE/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
def ref(p):return {'path':str(p),'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest()}
def encoded(d):return (json.dumps(d,sort_keys=True,indent=2)+'\n').encode()
def seal(work,revision,bank_sha,stage):
 work=Path(work).resolve();stage=Path(stage)
 assert os.geteuid()==0 and __debug__ and not KIT.exists() and not PREP.exists() and not stage.exists()
 git=['git','-c','safe.directory='+str(work),'-C',str(work)]
 subprocess.run([*git,'merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
 raws={name:subprocess.check_output([*git,'show',revision+':'+rel]) for name,rel in FILES.items()}
 for name,rel in FILES.items():
  assert raws[name]==(work/rel).read_bytes()==subprocess.check_output([*git,'show','origin/account-updates:'+rel]),name
 assert raws['seal_namespace.py']==Path(__file__).read_bytes()
 helper=runpy.run_path(str(work/FILES['prepare_inputs.py']))
 plan,ranges=helper['finalize'](bank_sha)
 b=helper['load'](plan['bootstrap_bank_witness']);bank_scope=helper['load'](b['scope'])
 release=bank_scope['native_release'];helper['load'](release)
 assert not plan['production_admitted'] and plan['bootstrap_bank_witness']['sha256']==bank_sha
 assert ref(SEALER)['sha256']==SEALER_SHA
 stage.mkdir(mode=0o700)
 def put(name,data):
  p=stage/name
  with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
  fd=os.open(stage,os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
  return ref(p)
 def deploy(name,destination,members):
  recipe=put(name+'-deployment-plan.json',encoded(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(destination),members=[dict(name=n,source=r['path'],sha256=r['sha256'],mode=0o444) for n,r in members.items()])))
  subprocess.run([str(SEALER),recipe['path'],'--plan-sha256',recipe['sha256'],'--self-sha256',SEALER_SHA],check=True)
  return ref(destination/'deployment-seal-receipt.json')
 prospective=put('prospective-inputs.json',encoded(plan));ranges_ref=put('slot-ranges-override.json',encoded(ranges))
 assert ranges_ref['sha256']==plan['slot_ranges']['sha256']
 input_seal=deploy('inputs',PREP,{'prospective-inputs.json':prospective,'slot-ranges-override.json':ranges_ref})
 prospective=ref(PREP/'prospective-inputs.json')
 production=str(helper['ROOT']);fixture=production+'-fixture-v1'
 fixture_ranges=put('fixture-slot-ranges.json',encoded(dict(ranges,entries=[dict(row,path=row['path'].replace(production,fixture)) for row in ranges['entries']])))
 files={n:put(n,data) for n,data in raws.items()}
 operator=put('source.json',encoded(dict(source_revision=revision,remote_account_updates=subprocess.check_output([*git,'rev-parse','origin/account-updates'],text=True).strip(),runner=dict(path=str(KIT/'fixture.py'),sha256=files['fixture.py']['sha256']),prospective_inputs=prospective,native_release=dict(path=str(KIT/'native-roster-release.json'),sha256=release['sha256']),bank_drain=plan['bootstrap_bank_witness'],publication_authorized=False)))
 namespace_seal=deploy('namespace',KIT,{'fixture.py':files['fixture.py'],'seal_profile.py':files['seal_profile.py'],'source.json':operator,'slot-ranges-override.json':fixture_ranges,'native-roster-release.json':release})
 validated=runpy.run_path(str(KIT/'fixture.py'))['scope']()
 assert validated['inputs']==prospective
 return put('prepared-handoff.json',encoded(dict(prospective_inputs=prospective,inputs_deployment=input_seal,namespace_deployment=namespace_seal,source=ref(KIT/'source.json'),scope_metadata_validated=True,command=['sudo','-n','/usr/bin/python3','-IB',str(KIT/'fixture.py'),'qualify'],root_admission_required=True,no_census_or_execution=True,publication_authorized=False)))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('worktree');p.add_argument('revision');p.add_argument('bank_drain_sha256');p.add_argument('stage')
 a=p.parse_args();print(json.dumps(seal(a.worktree,a.revision,a.bank_drain_sha256,a.stage)))
