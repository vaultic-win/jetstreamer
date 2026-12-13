"""Pure acceptance gate for the exact future V7 triple; never creates qualification."""
from pathlib import Path
import hashlib,json,re,runpy
HERE=Path(__file__).resolve().parent
if 'D' not in globals():D=runpy.run_path(str(HERE.with_name('epoch227_98265248_joint_compilers_v7')/'prior_gate.py'))
if 'E' not in globals():E=runpy.run_path(str(HERE.with_name('epoch256_delivery_recovery_v1')/'source_gate.py'))
V=Path('/var/lib/jetstreamer');BASE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-98265248-joint-controls-after256-dec13-v1')
PREFIX='horizon227-98265248-joint-controls-after256-dec13-v1-';ROLES=D['ROLES'];KEYS=D['KEYS']|{'delivery256_controls'};LIB=D['LIB'];DEPFILES=D['DEPFILES']
DONOR=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-115174703-joint-controls-dec13-v2/qualified-controls.json',sha256='6036d43ed74675502f1399205855e5a37b81cff37fb19e128ff54bc00c31f76a')
COUNTS={'native':(380,319),'collector':(174,414),'fleet':(749,85)}
ENV={'JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256','JETSTREAMER_EPOCH227_98265248_V7_GUARD_SHA256','JETSTREAMER_EPOCH227_98265248_V7_GUARD_ACCEPTANCE_SHA256'}
SCHEMA='foundation-227-98265248-after256-joint-controls-contract-v1'
sha=lambda data:hashlib.sha256(data).hexdigest()
encode=lambda value:(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
pin=D['pin'];exact=D['exact'];merge=D['merge']

def kit(role):
 assert role in ROLES;return V/(PREFIX+role)

def policy_sources(policy,builds,git,tip):
 assert policy['schema']=='foundation-227-98265248-after256-joint-source-policy-v1'
 base,private,restored=(D['hex_id'](policy[k],40) for k in ('base','private','restored'))
 D['hex_id'](tip,40)
 assert len({base,private,restored})==3
 for before,after in ((base,private),(private,restored)):assert git('show','-s','--format=%P',after).decode().strip()==before
 git('merge-base','--is-ancestor',restored,tip)
 compiled=merge({role:b['source_hashes'] for role,b in builds.items()})
 assert len(compiled)==policy['compiled_unique']==936 and len(policy['published'])==1043
 assert policy['aliases'].keys()<=compiled.keys() and len(set(policy['aliases'].values()))==len(policy['aliases'])
 for path,h in compiled.items():
  assert h==policy['published'][policy['aliases'].get(path,path)]==sha(git('show',private+':'+path))
 for path,h in policy['published'].items():assert h==sha(git('show',restored+':'+path))==sha(git('show',tip+':'+path))
 return dict(base=base,private=private,restored=restored,checked_tip=tip,compiled_unique=936,published_paths=1043,publication_authorized=False)

def sealed_members(role,row,sealed,read):
 directory=kit(role);sealref=exact(sealed['seal'],directory/'deployment-seal-receipt.json');seal=read(sealref)
 assert sealed==dict(row,seal=sealref,sealed=True)
 plan=read(exact(row['plan'],BASE/role/'deployment-plan.json'))
 assert plan['schema']=='jetstreamer-sealed-deployment-plan-v1' and plan['destination']==str(directory)
 assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(directory) and seal['plan_sha256']==row['plan']['sha256'] and seal['sealer_sha256']==D['SEALER']
 assert all(seal[k] is False for k in ('remote_mutations','r2_mutations','publication_authorized','replay_launch_authorized'))
 assert sha(encode(plan))==row['plan']['sha256']
 members={m['name']:m for m in seal['members']};assert len(members)==len(seal['members'])==len(plan['members'])==len(row['member_hashes'])
 assert set(members)==set(row['member_hashes']) and {'build.py','admit.py','sources.json'}<=set(members)
 for item in plan['members']:
  name=item['name'];assert name==Path(name).name and item['source']==str(BASE/role/name) and item['mode']==0o444
  assert members[name]==dict(item,mode='0444',bytes=members[name]['bytes']) and type(members[name]['bytes']) is int and members[name]['bytes']>0
  assert item['sha256']==row['member_hashes'][name]
 return {name:pin(directory/name,h) for name,h in row['member_hashes'].items()}

def expected_environment(contract):
 env=contract['new_compiler_environment'];assert set(env)==ENV
 assert all(re.fullmatch('[0-9a-f]{64}',v) and int(v,16) for v in env.values())
 inputs=contract['qualification_inputs'];assert set(inputs)=={'eof','prerequisites','inert','profile'}
 assert env['JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256']==inputs['profile']['sha256']
 return env

def role_fields(role,row,body,donor,admitted,proof,spec,contract):
 assert row==contract['roles'][role]
 assert body[DEPFILES[role]]==row['compiled_depfiles'] and body['source_hashes']==merge(row['compiled_depfiles'])
 assert (len(body['source_hashes']),len(body['additional_exact_tests']))==COUNTS[role]
 assert body['invocation_id']!=donor['invocation_id'] and body['artifact']['sha256']!=donor['artifact']['sha256']
 assert admitted['actor']==pin(kit(role)/'build.py',row['member_hashes']['build.py'])
 assert admitted['source']==pin(kit(role)/'sources.json',row['member_hashes']['sources.json'])
 assert sha(encode(spec))==admitted['source']['sha256'] and spec==row['source_manifest']
 required=dict(row['required_tests']);assert len(required)==len(row['required_tests']) and all(type(v) is bool for v in required.values())
 assert required.keys().isdisjoint(donor['additional_exact_tests'])
 assert body['additional_exact_tests'].keys()==donor['additional_exact_tests'].keys()|required.keys()
 for name,text in body['additional_exact_tests'].items():D['passed'](text,name)
 env=expected_environment(contract);assert env.items()<=spec['additional_env'].items()
 assert env.items()<=proof['additional_env'].items()
 assert admitted['roster_release']==contract['admission_release']
 assert admitted['controls']==contract['compiler_controls'] and admitted['deployment_plan']==row['plan']
 assert admitted['private_tmpfs_included_in_memory_max'] is True
 pair=admitted['control_pair'];prior=contract['compiler_controls']
 controller=contract.get('controller_module','current256.py')
 assert controller in ('current256.py','lifecycle256.py')
 assert row['member_hashes']['current256.py']==contract['controller_sha256']
 if controller=='lifecycle256.py':
  assert row['member_hashes']['lifecycle256.py']==contract['lifecycle_sha256']
  assert pair['peer_states'].keys()=={'212','266'}
  for epoch,state in pair['peer_states'].items():
   assert state['phase'] in ('replay','verifier','verified')
   assert state['registration']==contract['peer_baselines'][epoch]['registration']
 else:assert contract.get('lifecycle_sha256') is None

 assert pair['report']==admitted['completed_report'] and pair['activation']==prior and pair['publication_authorized'] is False
 assert pair['scope_bindings']['roster_release']==contract['admission_release']
 assert pair['active266']['registration']==contract['peer_baselines']['266']['registration']
 assert pair['active212']['registration']==contract['peer_baselines']['212']['registration']
 assert prior['schema']=='foundation-current256-after266-controls-binding-v1'
 assert pair['switches'].keys()==prior['switches'].keys()=={'212','266'}
 for epoch in ('212','266'):
  assert pair['switches'][epoch]['additive_references']['verified_installation']==prior['switches'][epoch]
  assert pair['switches'][epoch]['additive_references']['qualified_controls']==prior['qualified']
 assert prior['qualified']==contract['delivery256_controls']
 assert admitted['fit']['activation']==dict(staged253=prior['prior']['activation']['staged'],recovery256=prior['qualified'],shipment256=prior['claim'])
 if prior['claim'] is not None:
  assert pair['delivery256']['claim']==prior['claim'] and pair['completion253']==prior['prior']['activation']['staged']['completion']
  assert pair['delivery256']['owner']['Id'] in admitted['fit']['owners']
 else:assert pair['delivery256'] is None
 for path,h in donor['source_hashes'].items():
  if path not in contract['overlay']['changed']:assert body['source_hashes'][path]==h
 return body

def validate_controls(bindings,read,git,tip,expected_contract):
 exact(expected_contract,BASE/'contract.json');assert bindings['contract']==expected_contract
 contract=read(expected_contract);assert contract['schema']==SCHEMA and contract['donor_controls']==DONOR
 assert set(bindings)==KEYS and set(bindings['drains'])==set(ROLES)
 assert bindings['source_policy']==contract['source_policy'] and bindings['prepared']==contract['prepared']
 assert bindings['donor_controls']==DONOR and set(contract['roles'])==set(ROLES)
 prior=read(DONOR);donor=D['validate_controls'](prior['scope_bindings'],read,git,tip)
 assert prior['schema']==D['SCHEMA']
 delivery_ref=E['exact'](bindings['delivery256_controls'],E['BASE_DIR']/'qualified-controls.json')
 assert delivery_ref==contract['delivery256_controls']==contract['compiler_controls']['qualified']
 delivery=read(delivery_ref)
 assert delivery==dict(schema=E['SCHEMA'],private=E['PRIVATE'],restored=E['RESTORED'],scope_bindings=delivery['scope_bindings'],admission_issued=False,publication_authorized=False)
 delivery_review=E['validate_controls'](delivery['scope_bindings'],read,git,tip)
 assert contract['admission_release']==delivery['scope_bindings']['roster_release']
 policy=read(exact(bindings['source_policy'],BASE/'source-policy.json'))
 assert read(delivery['scope_bindings']['source_policy'])['published'].items()<=policy['published'].items()
 assert contract['delivery256_policy']==delivery['scope_bindings']['source_policy']
 rows=read(exact(bindings['prepared'],BASE/'prepared-kits.json'));sealed=read(exact(bindings['sealed'],BASE/'sealed-kits.json'))
 assert rows==contract['roles'] and set(sealed)==set(ROLES)
 builds={}
 for role in ROLES:
  row=rows[role];members=sealed_members(role,row,sealed[role],read)
  body=read(exact(bindings[role],kit(role)/'accepted-build.json'))
  admitted,proof=D['receipt'](role,bindings[role],body,bindings['drains'][role],read,kit(role),policy['private'])
  assert admitted['actor']==members['build.py'] and admitted['source']==members['sources.json']
  D['source_manifest'](role,body,admitted,proof,read)
  builds[role]=role_fields(role,row,body,donor['builds'][role],admitted,proof,read(admitted['source']),contract)
 assert len({b['invocation_id'] for b in builds.values()})==3
 assert builds['native'][DEPFILES['native']][LIB]==builds['fleet'][DEPFILES['fleet']][LIB]
 release=read(exact(bindings['roster_release'],kit('native')/'native-roster-release.json'))
 assert release==dict(schema='foundation-private-verification-roster-release-v1',build=bindings['native'],roster=builds['native']['artifact'],source_revision=policy['private'],producer_admitted=False,publication_authorized=False)
 registry=read(exact(bindings['registry'],kit('fleet')/'native-registry-tests.json'))
 old_registry=read(prior['scope_bindings']['registry'])
 extra=[r['name'] for r in contract['overlay']['selectors']['native']]
 assert len(extra)==37 and len(set(extra))==37 and set(extra).isdisjoint(old_registry['selectors'])
 assert registry==dict(old_registry,source_revision=policy['private'],native_source_revision=policy['private'],native_acceptance=bindings['native'],native_launch=builds['native']['launch'],native_release=bindings['roster_release'],selectors=old_registry['selectors']+extra,compiled_input_count=380)
 assert builds['fleet']['native_registry_test_prerequisite']==bindings['registry']
 for name in registry['selectors']:D['passed'](builds['native']['additional_exact_tests'][name],name)
 return dict(builds=builds,release=release,proof=policy_sources(policy,builds,git,tip),contract=contract,delivery256=delivery_review)
