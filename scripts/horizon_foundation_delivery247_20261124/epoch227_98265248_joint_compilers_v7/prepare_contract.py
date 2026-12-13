"""Prepare exact future triple files in memory from genuine V7 inputs; no writes."""
from pathlib import Path
import ast,json,runpy
HERE=Path(__file__).resolve().parent
K=runpy.run_path(str(HERE/'compiler_plan.py'))
G=runpy.run_path(str(HERE/'qualification.py'))
C=runpy.run_path(str(HERE.with_name('epoch227_98265248_guard_operator_v7_after266')/'common.py'))
ROOT=HERE.parents[2]

def helpers():
 out={name:(K['STARTUP']/name).read_bytes() for name in C['BRIDGE']}
 old=out['pricing.py'];assert old.count(b'CPUS={38,44}')==1;out['pricing.py']=old.replace(b'CPUS={38,44}',b'CPUS={8,9,10,11}')
 assert K['sha'](out['current266.py'])=='9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b'
 out['metadata.py']=(HERE/'metadata.py').read_bytes()
 return out

def actor(role,private,restored,members):
 text=(HERE/'admit.py.in').read_text()
 for name,value in dict(KIT=str(K['kit'](role)),UNIT=K['unit'](role),ROLE=role,TREE=str(K['TREE']),PRIVATE=private,RESTORED=restored,
  MEMBERS=repr(sorted(members)),DURATION=str(240 if role=='fleet' else 180)).items():text=text.replace('@'+name+'@',value)
 assert '@' not in text;ast.parse(text)
 return text.encode()

def peers(current,read):
 installed=read(current['PEERS']['212']);scope212=read(installed['scope']);worker212=read(scope212['worker_scope'])
 hand266=read(current['HAND']);scope266=read(hand266['scope'])
 out={}
 for epoch,scope,worker,worker_scope,registration,watcher,unit,counts in [
  ('212',scope212,worker212,scope212['worker_scope'],scope212['registration'],scope212['watcher'],scope212['verifier_unit'],(56625,49400,7225,49616)),
  ('266',scope266,scope266,hand266['scope'],current['REG'],current['WATCH'],'qa-foundation-266-115174703-retained-private-verification-v1.service',(40970,34000,6970,33847))]:
  reg=read(registration);watch=read(watcher)
  assert worker['guarded_replay_profile']==reg['profile'] and watch['registration']==registration
  assert worker['producer']==reg['unit'] and worker['publication_authorized'] is False
  out[epoch]=dict(registration=registration,watcher=watcher,worker_scope=worker_scope,actor=worker['actor'],actor_source=worker['actor_source'],
   producer=reg['unit'],producer_invocation=reg['invocation_id'],worker=unit,dispatcher=worker['handback_unit'],collection=worker['collection_unit'],
   verifier_cpus=worker['verifier_cpus'],reader=worker['reader'],terminal_path=str(Path(registration['path']).with_name('terminal.json')),
   counts=list(counts),first=reg['first_replay_slot'],last=reg['terminal_slot'],bootstrap=reg['bootstrap_slot'],
   dispatch_scope=installed['scope'] if epoch=='212' else hand266['scope'],dispatch_actor=scope['actor'],
   watcher_unit=watch['unit'],watcher_invocation=watch['watcher']['InvocationID'],
   guard=('horizon-212-91692166-retained-disk-protective-v2' if epoch=='212' else 'horizon-266-115174703-retained-disk-protective-v1'))
 return out

def prepare(donor,mapping,inputs,read,base,private,restored,current_controls):
 env=K['environment'](inputs,read)
 for rev in (base,private,restored):K['D']['hex_id'](rev,40)
 assert len({base,private,restored})==3
 current=runpy.run_path(str(K['STARTUP']/'current266.py'));current['checked'](current_controls)
 assert current_controls['release']==donor['scope']['roster_release']
 maps,overlay=K['source_model'](donor,mapping);public=K['public_inputs'](donor,maps,overlay)
 policy=dict(schema='foundation-227-98265248-v7-joint-source-policy-v1',base=base,private=private,restored=restored,
  compiled_unique=len(public['compiled']),published=public['published'],aliases=public['aliases'],donor=donor['controls']['scope_bindings']['source_policy'])
 policyref=G['pin'](K['BASE']/'source-policy.json',K['sha'](K['encode'](policy)))
 roles={};files={}
 for role in K['ROLES']:
  rows=K['selectors'](role,overlay,donor['builds'][role])
  built=K['compiler'](role,donor['files'][role],private,mapping,rows,maps[role],env)
  members=dict(helpers(),**{'build.py':built['build'],'sources.json':built['manifest'],'controls-binding.json':K['encode'](current_controls)})
  members['admit.py']=actor(role,private,restored,set(members)|{'admit.py'})
  assert len(members)==27
  for name,raw in members.items():
   if name.endswith('.py'):ast.parse(raw,name)
  plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(K['kit'](role)),members=[dict(name=name,source=str(K['BASE']/role/name),sha256=K['sha'](raw),mode=0o444) for name,raw in sorted(members.items())])
  planref=G['pin'](K['BASE']/role/'deployment-plan.json',K['sha'](K['encode'](plan)))
  row=dict(source_revision=private,kit=str(K['kit'](role)),unit=K['unit'](role),plan=planref,member_hashes={name:K['sha'](raw) for name,raw in members.items()},
   compiled_depfiles=maps[role],required_tests=[[r['name'],r['ignored']] for r in rows],source_manifest=json.loads(built['manifest']),donor_acceptance=donor['scope'][role],admission_release=donor['scope']['roster_release'])
  roles[role]=row;files[role]=dict(members,**{'deployment-plan.json':K['encode'](plan)})
 prepared=K['encode'](roles);preparedref=G['pin'](K['BASE']/'prepared-kits.json',K['sha'](prepared))
 peer_baselines=peers(current,read)
 contract=dict(schema=G['SCHEMA'],donor_controls=G['DONOR'],roles=roles,source_policy=policyref,prepared=preparedref,admission_release=donor['scope']['roster_release'],
  compiler_controls=current_controls,peer_baselines=peer_baselines,closed264=current_controls['closed264'],overlay=overlay,qualification_inputs=inputs,new_compiler_environment=env,production_admitted=False,publication_authorized=False)
 out={'contract.json':K['encode'](contract),'source-policy.json':K['encode'](policy),'prepared-kits.json':prepared}
 return dict(metadata=out,roles=files,contract=G['pin'](K['BASE']/'contract.json',K['sha'](out['contract.json'])),native_compiled=False,production_admitted=False,publication_authorized=False)
