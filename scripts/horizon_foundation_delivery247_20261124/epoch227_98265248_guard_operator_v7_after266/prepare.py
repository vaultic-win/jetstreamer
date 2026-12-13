"""Prepare and separately seal exact V7 guard controls. Import is inert."""
from pathlib import Path
import argparse,ast,json,os,runpy,subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
C=runpy.run_path(str(HERE/'common.py'))
KIT=C['KIT'];ref=C['ref'];bound=C['bound'];encode=C['encode'];sha=C['sha'];save=C['save']

def render(root,revision):
 assert HERE==root/C['PACKAGE']
 recipe=runpy.run_path(str(root/C['GUARD_PACKAGE']/'recipe.py'))
 files,body=recipe['prepare'](root,revision,bound)
 pub=C['source_confirmation'](root,revision,body)
 for name,rel in C['source_paths']().items():
  raw=(root/rel).read_bytes()
  if name in files:assert files[name]==raw
  files[name]=raw
 m=runpy.run_path(str(HERE/'current266.py'))
 files['controls-binding.json']=encode(m['binding'](bound(pub['previous_controls'])))
 files['source-publication.json']=encode(pub)
 body=dict(body,publication=C['pin'](KIT/'source-publication.json',sha(files['source-publication.json'])))
 files['compiler-recipe.json']=encode(body)
 g=runpy.run_path(str(root/C['GUARD_PACKAGE']/'guard_binding.py'))
 assert set(files)==C['expected_members'](g)
 for name,raw in files.items():
  if name.endswith('.py'):ast.parse(raw,name)
 return files

def summary(files):
 hashes={name:sha(raw) for name,raw in files.items()}
 return dict(schema='foundation-227-98265248-guard-preparation-v7',sha256=sha(encode(hashes)),files=hashes,destination=str(KIT),
  compiler_started=False,current_resource_fit_performed=False,production_admitted=False,publication_authorized=False)

def seal(stage,files):
 assert stage==Path('/home/ubuntu/.jetstreamer-private/227-98265248-guard-stage-dec13-v7') and stage.resolve()==stage
 assert not os.path.lexists(stage) and not os.path.lexists(KIT)
 assert ref(C['SEALER'])==C['pin'](C['SEALER'],C['SEALER_SHA'])
 stage.mkdir(mode=0o700);members=[]
 for name,raw in sorted(files.items()):
  assert Path(name).name==name
  item=save(stage/name,raw);assert item['sha256']==sha(raw)
  members.append(dict(name=name,source=item['path'],sha256=item['sha256'],mode=0o444))
 plan=save(stage/'deployment-plan.json',encode(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members)))
 subprocess.run([str(C['SEALER']),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['SEALER_SHA']],check=True,timeout=120)
 receipt=ref(KIT/'deployment-seal-receipt.json');sealed=bound(receipt)
 assert sealed['destination']==str(KIT) and sealed['plan_sha256']==plan['sha256'] and sealed['sealer_sha256']==C['SEALER_SHA']
 assert sealed['publication_authorized'] is sealed['replay_launch_authorized'] is False
 assert {m['name']:m['sha256'] for m in sealed['members']}==summary(files)['files']
 (KIT/'output').mkdir(mode=0o700)
 actor=runpy.run_path(str(KIT/'qualify.py'));body,_,_=actor['setup']()
 assert body==json.loads(files['compiler-recipe.json'])
 result=dict(summary(files),plan=plan,seal=receipt,unit=C['UNIT'],recipe=ref(KIT/'compiler-recipe.json'),control=ref(KIT/'qualify.py'),
  current_report_required=True,root_admission_required=True,selected_tests=body['selected_test_commands'])
 return save(stage/'prepared.json',encode(result))

def main():
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('action',choices=('review','seal'))
 cli.add_argument('--revision',required=True);cli.add_argument('--aggregate');cli.add_argument('--stage',type=Path)
 args=cli.parse_args();assert __debug__ and os.geteuid()==0 and (args.action=='seal')==bool(args.aggregate)==bool(args.stage)
 files=render(ROOT,args.revision);result=summary(files)
 if args.action=='seal':
  assert result['sha256']==args.aggregate;result['prepared']=seal(args.stage,files)
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
