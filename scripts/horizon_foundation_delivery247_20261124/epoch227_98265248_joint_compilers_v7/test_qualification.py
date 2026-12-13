"""Offline control-recipe and receipt rejection models; no native or live operations."""
from pathlib import Path
import ast,copy,json,runpy,unittest
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'test_compiler_plan.py'));K=T['K'];G=runpy.run_path(str(HERE/'qualification.py'));P=runpy.run_path(str(HERE/'prepare_contract.py'))
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  T['Tests'].setUpClass();cls.donor=T['Tests'].donor;cls.mapping=T['Tests'].mapping
  model=runpy.run_path(str(K['PRODUCTION']/'test_overlay.py'));cls.inputs,docs=model['sample']()
  cls.read=lambda self,r:docs[next(k for k,v in self.inputs.items() if r==v)] if r in self.inputs.values() else docs['_nested'][r['path']] if r['path'] in docs['_nested'] else T['read'](r)
  old=runpy.run_path(str(K['STARTUP']/'test_current266.py'));read,_=old['reader']();prior,_=old['originals'](read)
  cls.controls=old['M']['binding'](prior)
 def prepared(self):return P['prepare'](self.donor,self.mapping,self.inputs,lambda r:self.read(r),'a'*40,'b'*40,'c'*40,self.controls)
 def test_complete_three_compiler_recipes_preserve_exact_sources_and_profiles(self):
  value=self.prepared();contract=json.loads(value['metadata']['contract.json'])
  self.assertEqual(contract['schema'],G['SCHEMA']);self.assertFalse(value['native_compiled'])
  for role,files in value['roles'].items():
   self.assertEqual(len(files),28);row=contract['roles'][role]
   self.assertEqual(len(row['member_hashes']),27)
   self.assertEqual(row['source_manifest']['additional_env']['JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256'],self.inputs['profile']['sha256'])
   self.assertEqual(row['donor_acceptance'],self.donor['scope'][role])
   self.assertEqual(row['admission_release'],self.donor['scope']['roster_release'])
   for name,raw in files.items():
    if name.endswith('.py'):ast.parse(raw,name)
   self.assertIn(b"with_name('current266.py')",files['admit.py'])
   self.assertIn(b"refs['activation']['staged']",files['admit.py'])
   self.assertIn(b'CPUS={8,9,10,11}',files['pricing.py'])
   self.assertNotIn(b'os.sched_setaffinity',files['admit.py'])
   self.assertEqual(K['sha'](files['current266.py']),'9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b')
 def test_no_genuine_profile_or_foreign_controls_cannot_prepare(self):
  for inputs in ({},dict(self.inputs,profile=dict(path='/fake',sha256='d'*64))):
   with self.assertRaises((AssertionError,KeyError)):P['prepare'](self.donor,self.mapping,inputs,lambda r:self.read(r),'a'*40,'b'*40,'c'*40,self.controls)
  bad=copy.deepcopy(self.controls);bad['release']={}
  with self.assertRaises((AssertionError,KeyError)):P['prepare'](self.donor,self.mapping,self.inputs,lambda r:self.read(r),'a'*40,'b'*40,'c'*40,bad)
 def test_sealed_members_bind_the_actual_plan_and_all27helpers(self):
  v=self.prepared();contract=json.loads(v['metadata']['contract.json'])
  for role,files in v['roles'].items():
   row=contract['roles'][role];plan=json.loads(files['deployment-plan.json'])
   sealref=G['pin'](K['kit'](role)/'deployment-seal-receipt.json','d'*64)
   receipt=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=row['kit'],plan_sha256=row['plan']['sha256'],sealer_sha256=G['D']['SEALER'],members=[dict(r,mode='0444',bytes=len(files[r['name']])) for r in plan['members']],remote_mutations=False,r2_mutations=False,publication_authorized=False,replay_launch_authorized=False)
   sealed=dict(row,seal=sealref,sealed=True);read=lambda r:receipt if r==sealref else plan
   self.assertEqual(len(G['sealed_members'](role,row,sealed,read)),27)
   for key,value in [('plan_sha256','0'*64),('members',[]),('remote_mutations',True),('destination','/foreign')]:
    wrong=dict(receipt,**{key:value})
    with self.subTest(role=role,key=key),self.assertRaises((AssertionError,KeyError)):G['sealed_members'](role,row,sealed,lambda r:wrong if r==sealref else plan)
 def test_exact_test_union_and_profile_environment_are_not_self_relaxed(self):
  v=self.prepared();contract=json.loads(v['metadata']['contract.json'])
  role='native';row=contract['roles'][role];donor=self.donor['builds'][role]
  actual=dict(donor,source_revision='b'*40,invocation_id='e'*32,artifact=G['pin'](K['kit'](role)/'output'/G['D']['NAMES'][role],'f'*64),source_hashes=K['merge'](row['compiled_depfiles']))
  actual[K['DEPFILES'][role]]=row['compiled_depfiles']
  actual['additional_exact_tests']=dict(donor['additional_exact_tests'])
  for name,ignored in row['required_tests']:actual['additional_exact_tests'][name]='running 1 test\ntest '+name+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; test model\n'
  admitted=dict(actor=G['pin'](K['kit'](role)/'build.py',row['member_hashes']['build.py']),source=G['pin'](K['kit'](role)/'sources.json',row['member_hashes']['sources.json']),roster_release=contract['admission_release'])
  admitted.update(controls=contract['compiler_controls'],deployment_plan=row['plan'],private_tmpfs_included_in_memory_max=True,completed_report={'path':'/model/report','sha256':'a'*64})
  admitted['control_pair']=dict(report=admitted['completed_report'],activation=contract['compiler_controls'],publication_authorized=False,scope_bindings=dict(roster_release=contract['admission_release']),active266=dict(registration=contract['peer_baselines']['266']['registration']),active212=dict(registration=contract['peer_baselines']['212']['registration']))
  admitted['fit']=dict(activation=dict(staged253=contract['compiler_controls']['activation']['staged']))
  proof=dict(additional_env=row['source_manifest']['additional_env'])
  check=lambda b:G['role_fields'](role,row,b,donor,admitted,proof,row['source_manifest'],contract)
  self.assertEqual(check(actual),actual)
  for mutate in [lambda b:b['additional_exact_tests'].pop(next(iter(donor['additional_exact_tests']))),lambda b:b.update(invocation_id=donor['invocation_id']),lambda b:b.update(artifact=donor['artifact']),lambda b:b['source_hashes'].update({next(p for p in donor['source_hashes'] if p not in contract['overlay']['changed']):'0'*64})]:
   bad=copy.deepcopy(actual);mutate(bad)
   with self.assertRaises((AssertionError,KeyError)):check(bad)
  proof['additional_env']={}
  with self.assertRaises(AssertionError):check(actual)
 def test_contract_pin_required_before_any_control_read(self):
  expected=G['pin'](K['BASE']/'contract.json','1'*64)
  with self.assertRaises((AssertionError,KeyError)):G['validate_controls'](dict(contract={}),lambda r:(_ for _ in ()).throw(RuntimeError('no read')),None,'a'*40,expected)
 def test_actual_closed_v7_inputs_bind_the_new_compile_environment(self):
  profile=G['pin'](K['I']['PATHS']['profile'],'a6e31b610e52e62f6f8f3ab30060898de7ce57063a37d907fbabe600b8c98d88')
  p=T['read'](profile);refs=dict(profile=profile,eof=p['copied_worker_eof_drain'],prerequisites=p['prerequisites'],inert=p['startup_fixture'])
  env=K['environment'](refs,T['read'])
  self.assertEqual(env['JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256'],profile['sha256'])
  self.assertEqual(env['JETSTREAMER_EPOCH227_98265248_V7_GUARD_SHA256'],'2f0ce6c75b99750c852daca7f45df8f51290b32c2f6e8619d29bd82c4895893b')
  self.assertEqual(env['JETSTREAMER_EPOCH227_98265248_V7_GUARD_ACCEPTANCE_SHA256'],'8550d667e8abb1098bfdf2d4123b3496c30acb9741f6ba24e2278c2ffc7619e7')
 def test_generated_gate_contract_and_companions_are_complete(self):
  module=runpy.run_path(str(HERE/'materialize_gate.py'));expected=G['pin'](K['BASE']/'contract.json','1'*64)
  files=module['render'](expected);self.assertEqual(set(files),{'source_gate.py','qualification.py','prior_gate.py','peers.py'})
  parsed=ast.parse(files['source_gate.py']);row=next(n for n in parsed.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EXPECTED_CONTRACT' for t in n.targets))
  self.assertEqual(ast.literal_eval(row.value),expected)
  for n in module['DEPENDENCIES']:self.assertEqual(files[n],(HERE/n).read_bytes())
  with self.assertRaises(AssertionError):module['render'](dict(expected,path='/foreign'))
 def test_prior_control_gate_is_byte_identical(self):
  self.assertEqual((HERE/'prior_gate.py').read_bytes(),(K['STARTUP']/'current266_gate.py').read_bytes())
if __name__=='__main__':unittest.main()
