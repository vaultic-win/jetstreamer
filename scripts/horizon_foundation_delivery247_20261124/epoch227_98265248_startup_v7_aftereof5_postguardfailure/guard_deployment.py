"""Bind the actual V7 guard's complete immutable deployment to its accepted build."""
from pathlib import Path
import hashlib,json,re
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v7')
STAGE=Path('/home/ubuntu/.jetstreamer-private/227-98265248-guard-stage-dec13-v7')
SEALER='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
OPERATORS={'common.py','prepare.py','qualify.py','capacity.py','build.py','guard_binding.py',
 'joint.py','source_gate.py','transition.py','transition_runner.py','dispatch.py','pricing.py','fit.py','account_controller.py',
 'incident.py','source_proof.py','epoch227.py','qualified_release.py','staged253.py','active212.py','retry_transition.py','retry_source_gate.py','retry_dispatch.py','retry_account_controller.py','retry_account_controller_v1.py','post264.py','current266.py','current266_gate.py'}

def pin(ref,path):
 assert ref==dict(path=str(path),sha256=ref['sha256']) and re.fullmatch('[0-9a-f]{64}',ref['sha256']) and int(ref['sha256'],16)
 return ref

def validate(reference,acceptance,read):
 seal=read(pin(reference,KIT/'deployment-seal-receipt.json'));accepted=read(pin(acceptance,KIT/'accepted-build.json'))
 assert accepted['schema']=='foundation-227-98265248-guard-build-accepted-v7' and accepted['tests_passed'] is accepted['cgroup_drained'] is True
 recipe_ref=pin(accepted['recipe'],KIT/'compiler-recipe.json');recipe=read(recipe_ref)
 publication=pin(recipe['publication'],KIT/'source-publication.json');pub=read(publication)
 assert recipe['schema']=='foundation-227-98265248-guard-compiler-recipe-v7' and recipe['source_revision']==accepted['source_revision']
 assert pub['schema']=='foundation-227-98265248-guard-operator-publication-v7' and pub['revision']==recipe['source_revision']
 assert pub['remote_contained'] is True and pub['publication_authorized'] is False
 assert set(pub['operator_hashes'])==set(pub['operator_sources'])==OPERATORS
 assert pub['operator_hashes']['current266.py']=='9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b'
 assert all(pub['source_hashes'][path]==pub['operator_hashes'][name] for name,path in pub['operator_sources'].items())
 for name,ref in recipe['sources'].items():pin(ref,KIT/name)
 hashes={name:ref['sha256'] for name,ref in recipe['sources'].items()}|pub['operator_hashes']
 assert not set(recipe['sources'])&set(pub['operator_hashes']) and len(hashes)==35
 hashes.update({'compiler-recipe.json':recipe_ref['sha256'],'source-publication.json':publication['sha256']})
 assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(KIT) and seal['sealer_sha256']==SEALER
 assert all(seal[k] is False for k in ('remote_mutations','r2_mutations','publication_authorized','replay_launch_authorized'))
 rows={m['name']:m for m in seal['members']};assert len(rows)==len(seal['members'])==38 and set(rows)==set(hashes)|{'controls-binding.json'}
 controls=pin(dict(path=str(KIT/'controls-binding.json'),sha256=rows['controls-binding.json']['sha256']),KIT/'controls-binding.json')
 binding=read(controls);hashes['controls-binding.json']=controls['sha256']
 assert binding['schema']=='foundation-227-v5-current266-controls-binding-v1'
 assert binding['release']['sha256']=='151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30'
 plan=[]
 for name,row in rows.items():
  assert row['source']==str(STAGE/name) and row['mode']=='0444' and type(row['bytes']) is int and row['bytes']>0 and row['sha256']==hashes[name]
  assert set(row)=={'name','source','mode','bytes','sha256'}
  plan.append({k:int(v,8) if k=='mode' else v for k,v in row.items() if k!='bytes'})
 assert [r['name'] for r in plan]==sorted(rows)
 raw=(json.dumps(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=plan),sort_keys=True,indent=2)+'\n').encode()
 assert hashlib.sha256(raw).hexdigest()==seal['plan_sha256']
 launch=read(pin(accepted['launch'],KIT/'launch.json'));admission=pin(launch['admission'],KIT/'admission.json');a=read(admission)
 assert a['schema']=='foundation-227-98265248-guard-build-admission-v7'
 assert a['recipe']==recipe_ref and a['source_publication']==publication and a['controls']['controls']==binding
 assert a['control_pair']==a['controls']['proof'] and a['control_pair']['activation']==binding
 assert a['actor']==dict(path=str(KIT/'build.py'),sha256=rows['build.py']['sha256'])
 assert launch['owner']['InvocationID']==accepted['invocation_id']
 return dict(seal=reference,acceptance=acceptance,recipe=recipe_ref,publication=publication,admission=admission,controls=controls)

def qualified(acceptance,read,ref):return validate(ref(KIT/'deployment-seal-receipt.json'),acceptance,read)
