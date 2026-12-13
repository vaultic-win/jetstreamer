"""Prepare source and exact commands in memory. Parent owns staging and admission."""
from pathlib import Path
import hashlib,json,re,runpy
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
G=runpy.run_path(str(HERE/'guard_binding.py'))
KIT,UNIT=R['KIT'],R['UNIT']
sha=lambda raw:hashlib.sha256(raw).hexdigest()
encode=lambda value:(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

def prepare(root,revision,read):
 assert re.fullmatch('[0-9a-f]{40}',revision)
 old=read(G['OLD']);failed=read(G['FAILED'])
 assert old['tests_passed'] is old['cgroup_drained'] is True and old['source_revision']=='7c92bf747c48e8a3e418eebdd4f3204810a049c8'
 assert failed['physically_drained'] is failed['guard_timer_drained'] is True and failed['guard_released'] is failed['worker_started'] is False
 blobs={name:(root/name).read_bytes() for name in R['OLD']['METHOD']['source_hashes']}
 files=R['render'](blobs)
 assert {k:sha(v) for k,v in files.items()}==G['SOURCES']
 commands={k:[a.replace('guard-build-dec13-v4','guard-build-dec13-v7') for a in argv] for k,argv in old['commands'].items()}
 assert len(commands)==2 and commands['production'][0]==commands['test'][0]==old['compiler']['path']
 for k,argv in commands.items():
  assert argv.count(str(KIT/R['ENTRY']))==1 and argv[-2]=='-o'
  assert ('--test' in argv)==(k=='test')
  assert [a for a in argv if a.startswith('feature=')]==['feature="epoch227-split-layout-check"','feature="epoch227-split-periodic-guard"']
 publication={str((HERE/name).relative_to(root)):sha((HERE/name).read_bytes()) for name in ('render.py','actual_case.rs','v6-guard-plan.json','v6-mount-observation.json','guard_binding.py','recipe.py','build.py')}
 recipe=dict(schema='foundation-227-98265248-guard-compiler-recipe-v7',source_revision=revision,checkout=str(root),
   kit=str(KIT),unit=UNIT,sources={n:dict(path=str(KIT/n),sha256=h) for n,h in G['SOURCES'].items()},
   donor_acceptance=G['OLD'],failed_fixture=G['FAILED'],commands=commands,compiler=old['compiler'],dependency_identities=old['dependencies'],
   input_hashes=R['OLD']['METHOD']['source_hashes'],source_operator=publication,prerequisites=old['prerequisites'],
   selected_test_commands=[['/tmp/guard-tests',n,'--exact','--test-threads=1'] for n in G['TESTS']],full_test_command=['/tmp/guard-tests','--test-threads=1'],
   cpus=[38,39],siblings=[102,103],ram=4<<30,disk=128<<20,private_tmpfs_within_memory=512<<20,maximum_seconds=180,report_headroom_seconds=90,
   compiler_started=False,current_resource_fit_performed=False,production_admitted=False,publication_authorized=False)
 files.update({n:(HERE/n).read_bytes() for n in ('guard_binding.py','build.py')})
 files['compiler-recipe.json']=encode(recipe)
 return files,recipe

def accepted(build,recipe_ref,launch_ref,drain_ref,read):
 recipe=read(recipe_ref);drain=read(drain_ref);launch=read(launch_ref)
 assert build['schema']=='foundation-227-98265248-guard-compiler-result-v7'
 assert build['recipe']==recipe_ref and build['admission']==launch['admission']
 assert build['invocation_id']==drain['invocation_id']==launch['owner']['InvocationID']
 return dict(build,schema='foundation-227-98265248-guard-build-accepted-v7',prior_guard=G['OLD'],failed_fixture=G['FAILED'],
  build=dict(path=str(KIT/'output/build.json'),sha256=sha(encode(build))),launch=launch_ref,verified_drain=drain_ref,
  inv=build['invocation_id'],pid1_success_cursor=drain['pid1_success'],cgroup_drained=drain['cgroup_gone'])
