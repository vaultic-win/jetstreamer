"""Offline source and future receipt models, using approved small predecessor metadata."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare_contract.py'));Q=P['Q'];K=P['K']
T=runpy.run_path(str(P['OLD']/'test_compiler_plan.py'))
A=runpy.run_path(str(P['PEERS']/'prepare.py'))
C256=Path('/home/ubuntu/.jetstreamer-private/foundation229-postincident-production-v1049-dec13/scripts/horizon_foundation_delivery247_20261124/epoch229_after256_v1049/current256.py')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  T['Tests'].setUpClass();cls.donor=T['Tests'].donor
  cls.predecessors=json.loads((P['PEERS']/'predecessors.json').read_bytes())
  cls.generated={int(e):A['render'](int(e),row) for e,row in cls.predecessors.items()}
  vals,cls.overlay=P['R']['with_peers'](cls.generated)
  cls.mapping=dict(T['Tests'].mapping,**{p:K['sha'](s.encode()) for p,s in vals.items()})
  old=runpy.run_path(str(K['STARTUP']/'test_current266.py'));read,_=old['reader']();previous,_=old['originals'](read)
  cls.controller=runpy.run_path(str(C256))
  cls.controls=cls.controller['binding'](previous,'3052c7210904fe97269ca3de6faaa3789ff2b23ffa7c0f46adf7316f51b3d66a',
   cls.predecessors['212']['receipt']['sha256'],cls.predecessors['266']['receipt']['sha256'])
  profile=Q['pin'](K['I']['PATHS']['profile'],'a6e31b610e52e62f6f8f3ab30060898de7ce57063a37d907fbabe600b8c98d88')
  value=T['read'](profile);cls.inputs=dict(profile=profile,eof=value['copied_worker_eof_drain'],prerequisites=value['prerequisites'],inert=value['startup_fixture'])
 def prepared(self):return P['prepare'](self.donor,self.mapping,self.inputs,T['read'],'a'*40,'b'*40,'c'*40,self.controls,self.controller,C256.read_bytes(),self.generated)
 def test_combined_recipe_preserves_exact_compiler_commands_and_all_tests(self):
  value=self.prepared();contract=json.loads(value['metadata']['contract.json'])
  self.assertEqual(contract['schema'],Q['SCHEMA']);self.assertFalse(value['native_compiled'])
  for role,files in value['roles'].items():
   row=contract['roles'][role];self.assertEqual(len(files),29);self.assertEqual(len(row['member_hashes']),28)
   self.assertEqual(len(K['merge'](row['compiled_depfiles'])),Q['COUNTS'][role][0])
   old=json.loads(self.donor['files'][role]['sources.json']);new=row['source_manifest']
   self.assertEqual(new['dependency_hashes'],old['dependency_hashes'])
   self.assertEqual([[x.replace(str(P['TREE']),str(K['OLD']['TREE'])) for x in cmd] for cmd in new['commands']],old['commands'])
   self.assertEqual(len(row['required_tests'])+len(self.donor['builds'][role]['additional_exact_tests']),Q['COUNTS'][role][1])
   for n,raw in files.items():
    if n.endswith('.py'):ast.parse(raw,n)
   self.assertIn(b"_controls['archived']",files['build.py'])
   self.assertIn(b"with_name('current256.py')",files['admit.py'])
   self.assertIn(b"staged253=refs['prior']['activation']['staged']",files['admit.py'])
   self.assertNotIn(b'os.sched_setaffinity',files['admit.py'])
   self.assertEqual(files['current256.py'],C256.read_bytes())
   self.assertEqual(K['sha'](files['current266.py']),'9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b')
 def test_additive_lifecycle_member_keeps_original_helper_and_child_recheck(self):
  lifecycle=Path('/home/ubuntu/.jetstreamer-private/foundation253-status-compiler-v1049-dec13/scripts/horizon_foundation_delivery247_20261124/epoch256_peer_lifecycle_v1/lifecycle256.py').read_bytes()
  value=P['prepare'](self.donor,self.mapping,self.inputs,T['read'],'a'*40,'b'*40,'c'*40,self.controls,self.controller,C256.read_bytes(),self.generated,lifecycle)
  contract=json.loads(value['metadata']['contract.json'])
  self.assertEqual(contract['controller_module'],'lifecycle256.py')
  self.assertEqual(contract['lifecycle_sha256'],K['sha'](lifecycle))
  for role,files in value['roles'].items():
   self.assertEqual(files['current256.py'],C256.read_bytes());self.assertEqual(files['lifecycle256.py'],lifecycle)
   self.assertEqual(len(contract['roles'][role]['member_hashes']),29)
   self.assertIn(b"with_name('lifecycle256.py')",files['admit.py'])
   self.assertIn(b"len(FILES)==29",files['admit.py'])
   self.assertIn(b"_kit/'lifecycle256.py'",files['build.py'])
   self.assertIn(b"_controls['archived']",files['build.py'])
 def test_all_sealed_members_and_old_collector_remain_exact(self):
  value=self.prepared();c=json.loads(value['metadata']['contract.json'])
  self.assertEqual(c['peer_collector'],self.donor['scope']['collector'])
  for role,files in value['roles'].items():
   row=c['roles'][role];plan=json.loads(files['deployment-plan.json']);sr=Q['pin'](Q['kit'](role)/'deployment-seal-receipt.json','d'*64)
   seal=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=row['kit'],plan_sha256=row['plan']['sha256'],sealer_sha256=Q['D']['SEALER'],members=[dict(r,mode='0444',bytes=len(files[r['name']])) for r in plan['members']],remote_mutations=False,r2_mutations=False,publication_authorized=False,replay_launch_authorized=False)
   reader=lambda r:seal if r==sr else plan
   self.assertEqual(len(Q['sealed_members'](role,row,dict(row,seal=sr,sealed=True),reader)),28)
   seal['members'].pop()
   with self.assertRaises(AssertionError):Q['sealed_members'](role,row,dict(row,seal=sr,sealed=True),reader)
 def test_gate_is_self_contained_and_pins_actual_contract(self):
  value=self.prepared();contract=json.loads(value['metadata']['contract.json']);module=runpy.run_path(str(HERE/'materialize_gate.py'))
  raw=module['render'](value['contract'],contract);env={'__file__':'/model/source_gate.py','__name__':'inert_model'}
  exec(compile(raw,env['__file__'],'exec'),env)
  self.assertEqual(env['EXPECTED_CONTRACT'],value['contract']);self.assertEqual(env['ROLES'],('native','collector','fleet'))
  self.assertEqual(env['KEYS'],Q['KEYS']);self.assertEqual(env['DELIVERY256_CONTROLS'],self.controls['qualified'])
  self.assertEqual(env['PEER_COLLECTOR'],self.donor['scope']['collector'])
  with self.assertRaises(AssertionError):module['render'](dict(value['contract'],sha256='0'*64),contract)
  wrong=dict(contract,private='0'*40)
  with self.assertRaises(AssertionError):module['render'](Q['pin'](Q['BASE']/'contract.json',K['sha'](K['encode'](wrong))),wrong)
 def test_earlier_control_cannot_replace_delivery_or_switch_receipt(self):
  for epoch in ('212','266'):
   g=copy.deepcopy(self.generated);g[int(epoch)]['predecessor']['receipt']['sha256']='f'*64
   with self.assertRaises(AssertionError):P['prepare'](self.donor,self.mapping,self.inputs,T['read'],'a'*40,'b'*40,'c'*40,self.controls,self.controller,C256.read_bytes(),g)
 def test_service_names_match_both_actors_and_build_reports_selected_environment(self):
  x=self.prepared()
  for role,files in x['roles'].items():
   unit=json.loads(x['metadata']['prepared-kits.json'])[role]['unit']
   self.assertEqual(unit,'qa-foundation-'+Q['kit'](role).name.removeprefix('horizon')+'.service')
   for actor in ('admit.py','build.py'):
    raw=files[actor].decode()
    self.assertEqual(raw.count(unit),1)
    self.assertNotIn(K['unit'](role),raw)
   body=files['build.py'].decode()
   names="inputs" if role=='collector' else "bound"
   self.assertIn("{name:env[name] for name in "+names+"['additional_env']}",body)
   self.assertEqual(body.count("{name:env[name] for name in "),1)
   self.assertTrue(set(Q['ENV'])<=set(json.loads(files['sources.json'])['additional_env']))
   with self.assertRaises(AssertionError):P['bind_build'](role,body)
 def test_existing_delivery_publication_and_all_aliases_retained(self):
  v=self.prepared();p=json.loads(v['metadata']['source-policy.json'])
  old=T['read'](T['read'](self.controls['qualified'])['scope_bindings']['source_policy'])
  self.assertEqual(p['compiled_unique'],936);self.assertEqual(len(p['published']),1043)
  self.assertTrue(old['published'].items()<=p['published'].items())
  self.assertEqual(p['published'][P['R']['R']['SOURCE']],old['published'][P['R']['R']['SOURCE']])
 def test_successor_history_is_not_mistaken_for_original_installation(self):
  for epoch,row in self.generated.items():
   text=row['actor'].decode();a=A['actor'](epoch)
   old=a['ref'](a['PREVIOUS']/a['PRIOR_RECEIPT'],a['PRIOR'][a['PRIOR_RECEIPT']])
   self.assertIn('assert previous["prior_installation"]=='+repr(old),text)
   self.assertNotIn('assert previous==initial',text)
   self.assertIn('previous["worker_scope"]==scope["worker_scope"]',text)
  code=(P['PEERS']/'transition.py').read_text()
  self.assertIn("OLD_GATE['evidence'](h,PREVIOUS_REF['sha256'])['protected']",code)
 def test_role_gate_preserves_test_union_switches_and_exact_admission(self):
  value=self.prepared();contract=json.loads(value['metadata']['contract.json'])
  for role in K['ROLES']:
   row=contract['roles'][role];donor=self.donor['builds'][role]
   body=dict(donor,source_revision='b'*40,invocation_id='e'*32,artifact=Q['pin'](Q['kit'](role)/'output'/Q['D']['NAMES'][role],'f'*64),source_hashes=K['merge'](row['compiled_depfiles']))
   body[K['DEPFILES'][role]]=row['compiled_depfiles'];body['additional_exact_tests']=dict(donor['additional_exact_tests'])
   for name,ignored in row['required_tests']:body['additional_exact_tests'][name]='running 1 test\ntest '+name+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; model\n'
   admitted=dict(actor=Q['pin'](Q['kit'](role)/'build.py',row['member_hashes']['build.py']),source=Q['pin'](Q['kit'](role)/'sources.json',row['member_hashes']['sources.json']),
    roster_release=contract['admission_release'],controls=contract['compiler_controls'],deployment_plan=row['plan'],private_tmpfs_included_in_memory_max=True,completed_report=dict(path='/model/report',sha256='a'*64))
   prior=contract['compiler_controls'];admitted['control_pair']=dict(report=admitted['completed_report'],activation=prior,publication_authorized=False,scope_bindings=dict(roster_release=contract['admission_release']),
    active266=dict(registration=contract['peer_baselines']['266']['registration']),active212=dict(registration=contract['peer_baselines']['212']['registration']),
    switches={e:dict(additive_references=dict(verified_installation=ref,qualified_controls=prior['qualified'])) for e,ref in prior['switches'].items()},delivery256=None)
   admitted['fit']=dict(activation=dict(staged253=prior['prior']['activation']['staged'],recovery256=prior['qualified'],shipment256=prior['claim']))
   proof=dict(additional_env=row['source_manifest']['additional_env'])
   check=lambda b:Q['role_fields'](role,row,b,donor,admitted,proof,row['source_manifest'],contract)
   self.assertEqual(check(body),body)
   for mutate in (lambda b:b['additional_exact_tests'].pop(next(iter(donor['additional_exact_tests']))),lambda b:b.update(invocation_id=donor['invocation_id']),lambda b:b.update(artifact=donor['artifact'])):
    bad=copy.deepcopy(body);mutate(bad)
    with self.assertRaises((AssertionError,KeyError)):check(bad)
   admitted['control_pair']['switches']['266']['additive_references']['qualified_controls']={}
   with self.assertRaises(AssertionError):check(body)
 def test_preceding_report_is_accepted_only_with_exact_active_delivery(self):
  launch=runpy.run_path(str(K['PRODUCTION']/'launch.py'))
  f=launch['report_fields'];old=f.__globals__['cadence'];f.__globals__['cadence']=lambda *args:1800
  try:
   ref={'path':'/model/launch.json','sha256':'a'*64};owner=dict(Id='horizon-upload-256-recovery-reader-dec13-v1.service',InvocationID='b'*32,MemoryMax=str(32<<30),AllowedCPUs='52-55')
   actual=dict(owner=owner,process_start_ticks=23)
   donor=dict(builds={'native':'new','collector':'new','fleet':'new'},preceding_report_controls={'native':'old','collector':'old','fleet':'old'},delivery256=(ref,actual))
   obs=dict(recorded_at_utc='model');or_=dict(path='/model/observer',sha256='c'*64);fr=dict(path='/model/fleet',sha256='d'*64)
   census=dict(schema='foundation-active-capacity-census-v1',observer=or_,fleet=fr,admission_issued=False,publication_authorized=False,r2_mutations=False,remote_mutations=False,
    capacity=dict(fits=True,protected_226_suffix_state='verified-closed',candidate_total_memory_bytes=0,candidate_disk_bytes=0,active_delivery_256_evidence_bytes=1<<30),
    owners={owner['Id']:dict(systemd=owner,process_start_ticks=23)},verification_handoffs={},active_delivery_256_launch=ref)
   fleet=dict(observer_receipt=or_['path'],observer_sha256=or_['sha256'],sampled_at_utc='model',first_epoch=201,last_epoch=300)
   report=dict(observer=or_,fleet=fr,controls=donor['preceding_report_controls']);cfg={k+'_acceptance':v for k,v in report['controls'].items()}
   check=lambda c:f(c,report,cfg,obs,fleet,donor,0,1)
   self.assertEqual(check(census),1800)
   for change in (lambda c:c.update(active_delivery_256_launch=None),lambda c:c['capacity'].update(active_delivery_256_evidence_bytes=0),lambda c:c['owners'][owner['Id']].update(process_start_ticks=24),lambda c:c['owners'].update({'horizon-upload-253-staged-reader-dec13-v2.service':{}})):
    bad=copy.deepcopy(census);change(bad)
    with self.assertRaises(AssertionError):check(bad)
   donor['preceding_report_controls']={}
   with self.assertRaises(AssertionError):check(census)
  finally:f.__globals__['cadence']=old
if __name__=='__main__':unittest.main()
