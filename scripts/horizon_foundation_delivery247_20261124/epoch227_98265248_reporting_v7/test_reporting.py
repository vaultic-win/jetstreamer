"""Source-only transformation and in-memory future receipts. No report is run."""
from pathlib import Path
from types import SimpleNamespace
import ast,copy,hashlib,json,runpy,stat,unittest
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'report.py'));A=runpy.run_path(str(HERE/'adapt.py'));F=runpy.run_path(str(HERE/'phase_sources.py'))
DONOR=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/reporting-v1050-joint256a.py')

def model():
 docs={};refs={}
 def add(path,value):
  r=M['pin'](path,hashlib.sha256((json.dumps(value,sort_keys=True)+'\n').encode()).hexdigest());docs[r['path']]=copy.deepcopy(value);refs[r['path']]=r;return r
 def read(r):return docs[r['path']]
 def ref(path):return refs[str(path)]
 builds={k:add('/model/'+k,dict(artifact=M['pin']('/model/'+k+'.exe','a'*64),source_revision='b'*40)) for k in M['ROLES']}
 release=add('/model/release',dict(roster=read(builds['native'])['artifact']))
 binding=dict(builds,roster_release=release)
 q=add(M['QUALIFIED'],dict(schema='foundation-227-98265248-after256-qualified-controls-v1',scope_bindings=binding,publication_authorized=False,admission_issued=False))
 peers={e:add('/model/peer-'+e,dict(epoch=int(e))) for e in ('212','266')};peers['264']={}
 plan=dict(scope_bindings=binding,peer_bindings=peers,accepted_controls=builds,native_release=release,roster=read(release)['roster'],profile=M['PROFILE'],startup_fixture=M['STARTUP'],guard_acceptance=M['GUARD'])
 pr=add(M['PLAN'],plan)
 p=M['activation'](q,pr,peers)
 for r in (M['PROFILE'],M['STARTUP'],M['GUARD']):refs[r['path']]=r;docs[r['path']]={}
 accepted=dict(release=read(release),proof=dict(checked_tip='c'*40,private='b'*40),builds={k:read(r) for k,r in builds.items()})
 proof=dict(scope_bindings=binding,source_tip='c'*40,publication_authorized=False,admission_issued=False,peers={e:dict(evidence=[]) for e in ('212','264','266')})
 authenticate=lambda *args:(docs[str(M['PLAN'])],accepted,proof)
 checked=lambda:M['review'](p,read,ref,lambda *a:None,'c'*40,authenticate=authenticate)
 return p,checked,docs,refs,read,ref,plan,proof,accepted

def peer_model(epoch):
 p,check,docs,refs,read,ref,plan,proof,accepted=model();e=str(epoch);root=M['PEER_DIR'][e];iid='d'*32
 def add(path,value):
  r=M['pin'](path,hashlib.sha256((json.dumps(value,sort_keys=True)+'\n').encode()).hexdigest());docs[r['path']]=copy.deepcopy(value);refs[r['path']]=r;return r
 actor=add('/model/worker-actor',{});reader=add('/model/reader',{});collector=add('/model/worker-collector',{})
 worker=add('/model/worker-scope',dict(actor=actor,reader=reader));reg=add('/model/registration',{});watch=add('/model/watcher',{})
 previous_scope=add('/model/old-dispatch-scope',{})
 previous=add('/model/old-installation',dict(scope=previous_scope))
 scope=dict(schema=f'foundation-epoch{e}-{91692166 if e=="212" else 115174703}-after227v7-dispatch-v1',
  control_bindings=plan['scope_bindings'],qualified=p['qualified'],worker_scope=worker,worker_actor=actor,
  actor=add('/model/new-actor',{}),registration=reg,watcher=watch,native=plan['accepted_controls']['native'],
  fleet=plan['accepted_controls']['fleet'],roster_release=plan['native_release'],worker_collector=collector,previous_dispatch=previous)
 sr=add(root/'dispatch-scope.json',scope)
 ir=add(root/'installation.json',{})
 installed=add(root/'verified-installation.json',dict(scope=sr,installation=ir,switched=True,
  original_link_retained=True,original_files_unchanged=True,publication_authorized=False,unit_started_by_operator=False))
 plan['peer_bindings'][e]=installed;docs[str(M['PLAN'])]=copy.deepcopy(plan)
 closure=dict(registration=reg,watcher=watch,terminal=add('/model/terminal',{}))
 d=dict(scope=sr,owner=dict(InvocationID=iid),actor=scope['actor'],publication_authorized=False,closure=closure)
 dr=add(root/f'dispatch-{iid}.json',d);cpus=[20,21] if e=='212' else [56,57]
 a=dict(joint_scope=sr,scope=worker,actor=actor,verifier=reader,dispatch=dr,publication_authorized=False,closure=closure,
  terminal=closure['terminal'],fit=dict(verification_roster=scope['native'],fleet=scope['fleet'],roster_release=scope['roster_release'],
  worker_collector=collector,memory_bytes=5<<30,evidence_bytes=64<<20,cpus=cpus,siblings=[n+64 for n in cpus]))
 return locals()

class Tests(unittest.TestCase):
 def test_exact_accepted_reporter_yields_disjoint_11_roles(self):
  old=runpy.run_path('/home/ubuntu/.jetstreamer-private/foundation256-offline-report-v1048-dec13/adapt1050.py')['generate']()
  before=copy.deepcopy(old);out=A['adapt'](old,{n:A['sha'](t) for n,t in old.items()})
  self.assertEqual(old,before);self.assertEqual(len(out),11);self.assertFalse(set(old)&set(out))
  for name,text in out.items():ast.parse(text,name)
  joint=out['reporting-v1050-joint227v7a.py']
  self.assertIn("if e==227 and after227v7.registered(c):continue",joint)
  self.assertIn("if e in after227v7.PEER_DIR",joint)
  cfg=out['reporting-config-v1050-v3-joint227v7a.py']
  self.assertIn(A['sha'](joint),cfg);self.assertNotIn(A['sha'](old['reporting-v1050-joint256a.py']),cfg)
  publisher=out['publish-scheduled-v1050-root-v29-joint227v7a.py']
  self.assertIn("if _r266.after227v7.registered(c):",publisher)
  self.assertIn("recovery256.measurements(cut_controls,measurements,config_helper['bound'])",publisher)
 def test_phase_functions_preserve_counts_and_only_change_exact_generation_fields(self):
  source=DONOR.read_text();parts=F['render'](source)
  self.assertEqual(set(parts),set(F['NAMES']))
  self.assertIn("first-launch-plan-v7",parts['claim227'])
  self.assertIn("SCHEMA227+'-terminal-v1'",parts['terminal227'])
  self.assertIn("(47893,44900,2993)",parts['completion227'])
  self.assertIn("(40250,37800,2450)",parts['completion227'])
  self.assertIn("retained-overlap-plan-v7",parts['completion227'])
  self.assertIn("retained-overlap-v7",parts['completion227'])
  self.assertEqual(F['render'](source.replace('report256-v1050-v2.py','report256-v1051-v2.py')),parts)
  with self.assertRaises(AssertionError):F['render'](source.replace('(47893,44900,2993)','(47894,44900,2993)'))
 def test_v7_claim_uses_genuine_profile_and_new_controller_without_changing_old_namespace(self):
  profile_path=Path(M['PROFILE']['path']);raw=profile_path.read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),M['PROFILE']['sha256'])
  profile=json.loads(raw);old={'Path':Path,'stat':stat,'re':__import__('re'),'pin':M['pin'],'SCHEMA227':'foundation-epoch227-checkpoint-98265248','PRODUCER227':'historic-unit','ROLES':M['ROLES']}
  env=F['namespace'](old,M,F['render'](DONOR.read_text()));self.assertEqual(old['PRODUCER227'],'historic-unit')
  docs={str(profile_path):profile}
  def add(name,value):
   r=M['pin'](M['STATE']/name,'a'*64);docs[r['path']]=value;return r
  plan=M['pin'](M['PLAN'],'b'*64)
  docs[plan['path']]=dict(schema='foundation-epoch227-checkpoint-98265248-first-launch-plan-v7',profile=M['PROFILE'],startup_fixture=M['STARTUP'],guard_acceptance=M['GUARD'],same_worker_bootstrap_check_required=True,previous_strict_timeout_retained=True,raw_cursors_only=True,new_worker_bank_observed=False,replay_admitted=False,publication_authorized=False,accepted_controls={r:{} for r in M['ROLES']},control_drains={r:{} for r in M['ROLES']})
  fit=add('precontroller-fit.json',dict(plan=plan,publication_authorized=False))
  controller=add('controller-launch.json',dict(plan=plan,unit=M['CONTROLLER'],publication_authorized=False,process_start_ticks=22,fit=fit,owner=dict(ControlGroup='/system.slice/'+M['CONTROLLER'],ActiveState='active',AllowedCPUs='45',MemoryMax=str(512<<20),MemorySwapMax='0',InvocationID='c'*32,MainPID='456')))
  guard_plan=add('guard-plan.json',{})
  release=add('startup-release.json',dict(producer=dict(unit=M['PRODUCER'],producer_invocation_id='d'*32,main_pid=123,main_pid_start_ticks=11),guard_plan=guard_plan))
  guard=add('active-guard.json',dict(producer_invocation_id='d'*32,producer=dict(pid=123),trip_reason=None,plan=guard_plan['path'],plan_sha256=guard_plan['sha256']))
  claim=dict(schema='foundation-epoch227-checkpoint-98265248-launch-v7',epoch=227,unit=M['PRODUCER'],run_root=str(M['ROOT']),profile=M['PROFILE'],publication_authorized=False,executable=profile['node'],argv=profile['argv'],invocation_id='d'*32,main_pid=123,process_start_ticks=11,launch_plan=plan,controller_launch=controller,startup_release=release,active_guard=guard,guard_plan=guard_plan,append_log=dict(path=str(M['STATE']/'replay.log'),device=1,inode=2))
  meta=SimpleNamespace(st_mode=stat.S_IFREG|0o400,st_nlink=1,st_uid=0,st_dev=1,st_ino=2)
  checked=env['claim227'](claim,lambda r:docs[r['path']],lambda p:meta)
  self.assertTrue(checked['launched']);self.assertEqual(checked['terminal_slot'],98265248)
  for key,value in (('schema','foundation-epoch227-checkpoint-98265248-launch-v1'),('profile',{}),('invocation_id','c'*32),('main_pid',456)):
   bad=dict(claim,**{key:value})
   with self.subTest(key=key),self.assertRaises((AssertionError,KeyError)):env['claim227'](bad,lambda r:docs[r['path']],lambda p:meta)
 def test_review_binds_new_scope_and_exact_compiler_receipts(self):
  p,check,docs,refs,read,ref,plan,proof,accepted=model();r=check()
  self.assertEqual(r['builds'],plan['accepted_controls']);self.assertFalse(r['publication_authorized'])
  for change in ('controls','peers','release','tip','profile','qualified'):
   p,check,docs,refs,read,ref,plan,proof,accepted=model()
   if change=='controls':docs[str(M['PLAN'])]['accepted_controls']={}
   elif change=='peers':docs[str(M['PLAN'])]['peer_bindings']={}
   elif change=='release':docs[str(M['PLAN'])]['native_release']={}
   elif change=='tip':proof['source_tip']='f'*40
   elif change=='profile':docs[str(M['PLAN'])]['profile']={}
   else:docs[str(M['QUALIFIED'])]['publication_authorized']=True
   with self.subTest(change=change),self.assertRaises((AssertionError,KeyError)):check()
 def test_real_v1050_history_is_preserved_by_new_overlay(self):
  path=Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1050/reporting-config.json')
  raw=path.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'9e900906c9a5d87060987b3830b5842e108409d0a78d6db3c00fc211a25b1672')
  original=json.loads(raw);p,check,*_=model();checked=check();out=M['install'](original,p,checked)
  prior=M['prior'](out)
  for key in ('live_diagnostics','verification_states','phase_notes','waiting_notes','closed_progress','operator_work','native_acceptance','collector_acceptance','fleet_acceptance'):
   self.assertEqual(prior.get(key,{}),original.get(key,{}),key)
  self.assertNotIn(M['KEY'],original);self.assertFalse(M['registered'](out))
  bad=copy.deepcopy(out);bad['native_acceptance']={}
  with self.assertRaises(AssertionError):M['prior'](bad)
 def test_omitted_real_claim_or_verification_installation_is_refused(self):
  M['recorded']({},lambda p:False)
  with self.assertRaises(AssertionError):M['recorded']({},lambda p:p==M['REG'])
  c={M['KEY']:dict(activation=dict(registration=M['pin'](M['REG'],'b'*64),installation=None))}
  M['recorded'](c,lambda p:p==M['REG'])
  with self.assertRaises(AssertionError):M['recorded'](c,lambda p:True)
  c[M['KEY']]['activation']['installation']=M['pin'](M['VERIFY']/'installation.json','c'*64)
  M['recorded'](c,lambda p:True)
  with self.assertRaises(AssertionError):M['recorded'](c,lambda p:False)
 def test_old_claim_is_not_relabelled_as_new_registration(self):
  p,check,*_=model();checked=check();checked['claim']=dict(schema='old')
  with self.assertRaises(AssertionError):M['install']({},p,checked)
  with self.assertRaises(AssertionError):M['activation'](p['qualified'],p['plan'],p['peers'],M['pin']('/model/old.json','a'*64))
 def test_fleet_requires_exact_new_invocation_and_measured_owner(self):
  iid='a'*32;r=M['pin'](M['REG'],'b'*64)
  claim=dict(unit=M['PRODUCER'],invocation_id=iid,main_pid=123)
  c={M['KEY']:dict(activation=dict(registration=r),review=dict(claim=claim,shared=[]))}
  d=dict(epoch=227,launch_receipt=r,unit=M['PRODUCER'],invocation_id=iid)
  owner=dict(Id=M['PRODUCER'],InvocationID=iid,MainPID='123',ActiveState='active',SubState='running',NRestarts='0')
  row=dict(epoch=227,phase='diagnostic-qualification',ordinary_replay_claim=False,scope_first_epoch=227,scope_last_epoch=227,scratch_path=str(M['ROOT']),launch_receipt=r['path'],launch_receipt_sha256=r['sha256'],producer=owner)
  result=dict(diagnostics=[dict(epoch=227,launch_receipt=r['path'],launch_receipt_sha256=r['sha256'],launch_invocation_id=iid,live=True)],active=[row],unit_census={M['PRODUCER']:owner})
  obs=dict(diagnostic_replays=[dict(range='227-227',producer_unit=M['PRODUCER'],expected_producer_invocation_id=iid,status='observed',observation=dict(invocation_binding_stable=True))])
  plan=dict(diagnostics=[d],gates={'227':dict(evidence=[])})
  M['fleet'](c,plan,obs,result)
  for change in ('iid','pid','unmeasured'):
   bad=copy.deepcopy(result);bad_obs=copy.deepcopy(obs)
   if change=='iid':bad['diagnostics'][0]['launch_invocation_id']='f'*32
   elif change=='pid':bad['active'][0]['producer']['MainPID']='456'
   else:bad_obs['diagnostic_replays'][0]['observation']['invocation_binding_stable']=False
   with self.subTest(change=change),self.assertRaises(AssertionError):M['fleet'](c,plan,bad_obs,bad)
 def test_actual_route_uses_new_dispatcher_but_retains_original_worker(self):
  for epoch in (212,266):
   m=peer_model(epoch)
   def check():return M['peer_admission'](epoch,m['a'],m['d'],m['iid'],m['read'],m['ref'],m['plan'])
   self.assertEqual(check(),m['sr'])
   self.assertTrue(M['matches_peer'](epoch,m['sr'],m['previous_scope'],m['read'],m['plan']))
   for change in ('worker','control','dispatcher','cpu','memory','installation','previous'):
    m=peer_model(epoch)
    if change=='worker':m['a']['scope']=m['sr']
    elif change=='control':m['a']['fit']['verification_roster']=m['a']['fit']['worker_collector']
    elif change=='dispatcher':m['a']['dispatch']=m['previous']
    elif change=='cpu':m['a']['fit']['cpus']=[0,1]
    elif change=='memory':m['a']['fit']['memory_bytes']=1<<30
    elif change=='installation':m['plan']['peer_bindings'][str(epoch)]=m['previous']
    else:m['docs'][m['previous']['path']]['scope']={}
    with self.subTest(epoch=epoch,change=change),self.assertRaises((AssertionError,KeyError)):
     check();M['matches_peer'](epoch,m['sr'],m['previous_scope'],m['read'],m['plan'])
 def test_mixed_peer_report_does_not_relabel_used_dispatcher(self):
  m=peer_model(212);old_builds={k:M['pin']('/model/old-'+k,'e'*64) for k in M['ROLES']}
  old212=dict(registration=m['reg'],worker_scope=m['worker'],scope=m['previous_scope'],verified_installation=m['previous'])
  old266={k:M['pin']('/model/266-'+k,'f'*64) for k in old212}
  peers={'212':dict(mode='qualified-dispatch',dispatch_scope=m['sr'],installed_dispatch=m['installed']),
   '266':dict(mode='verification-started',original_dispatch_retained=True,preceding_scope=old266['scope'])}
  checked=dict(builds=m['plan']['accepted_controls'],release=m['plan']['native_release'],qualified=m['p']['qualified'],peers=dict(peers=peers))
  c={M['KEY']:dict(activation=dict(plan=m['p']['plan'],registration=None),review=checked),
   'recovery_delivery256':dict(review=dict(peers={e:dict(additive_references=v) for e,v in (('212',old212),('266',old266))}))}
  rows={}
  for e,v in (('212',old212),('266',old266)):
   rows[int(e)]=dict(registration=v['registration'],retained_worker_scope=v['worker_scope'],dispatcher_scope=v['scope'],
    verified_dispatcher_installation=v['verified_installation'],dispatcher_controls=old_builds,
    before_256_dispatch=dict(retained=True),verifier_dispatch=dict(dispatcher_scope=m['sr'] if e=='212' else v['scope']))
  original=copy.deepcopy(rows);M['measurements'](c,rows,m['read'])
  self.assertEqual(rows[212]['dispatcher_scope'],m['sr']);self.assertEqual(rows[212]['before_227_dispatch']['dispatcher_controls'],old_builds)
  self.assertEqual(rows[266]['dispatcher_controls'],old_builds);self.assertNotIn('before_227_dispatch',rows[266])
  self.assertEqual(rows[266]['verifier_dispatch'],original[266]['verifier_dispatch'])
  self.assertEqual(rows[212]['before_256_dispatch'],original[212]['before_256_dispatch'])
  self.assertEqual(rows[266]['qualified_cut_controls'],checked['builds'])
  # Old projection has just supplied V1 metadata, while live progress belongs
  # to the genuine V7 claim. Replace identities, retain history and counters.
  historical=M['pin']('/model/interrupted-227','a'*64);current=M['pin'](M['REG'],'b'*64)
  c[M['KEY']]['activation'].update(registration=current,installation=None)
  c[M['KEY']]['previous']=dict(registration=historical)
  checked.update(plan=m['p']['plan'],claim=dict(controller_launch=M['pin'](M['STATE']/'controller-launch.json','c'*64)))
  new_rows=copy.deepcopy(original)
  new_rows[227]=dict(registration=historical,profile={'old':True},verification_installation={'old':True},
   failed_peer_incident={'old':True},last_slot=98220000,invocation_id='d'*32)
  M['measurements'](c,new_rows,m['read'])
  self.assertEqual(new_rows[227]['registration'],current);self.assertEqual(new_rows[227]['profile'],M['PROFILE'])
  self.assertEqual(new_rows[227]['last_slot'],98220000);self.assertEqual(new_rows[227]['invocation_id'],'d'*32)
  self.assertEqual(new_rows[227]['interrupted_checkpoint']['profile'],{'old':True})
  self.assertNotIn('verification_installation',new_rows[227]);self.assertNotIn('failed_peer_incident',new_rows[227])
  c[M['KEY']]['activation'].update(registration=None)
  for change in ('old-scope','new-scope'):
   bad=copy.deepcopy(original);bad[212 if change=='new-scope' else 266]['verifier_dispatch']['dispatcher_scope']={}
   with self.subTest(change=change),self.assertRaises(AssertionError):M['measurements'](c,bad,m['read'])
 def test_extracted_wrapper_preserves_no_activation_and_selects_new_claim(self):
  # Execute only selected function definitions with test doubles, never imports
  # or top-level code from the actual operational reporter.
  transformed=A['joint'](DONOR.read_text());tree=ast.parse(transformed)
  names=('current227','registered227','active227','phase227','previous_joint266','selected_joint266','prior_joint266')
  selected={n.name:ast.get_source_segment(transformed,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names}
  old={'live_diagnostics':{'227':{'old':True}},'verification_states':{'227':'old'}}
  seen=[]
  env=dict(Path=Path,after227v7=SimpleNamespace(**M),after227_phase={'current227':lambda e,c:c.get('new',False),'phase227':lambda *a:'new-phase'},
   _original_current227=lambda e,c:c.get('old',False),_original_registered227=lambda c,e:False,
   _original_active227=lambda c:{'227':c['live_diagnostics']['227']},_original_phase227=lambda *a:'old-phase',
   _original_previous_joint266=lambda c:c,_original_selected_joint266=lambda c,o:o,
   _original_prior_joint266=lambda c,o,r:c)
  for name in names:exec(compile(selected[name],'<isolated-wrapper>','exec'),env)
  self.assertEqual(env['active227'](old),{'227':{'old':True}})
  self.assertIs(env['previous_joint266'](old),old);self.assertFalse(env['registered227'](old))
  self.assertTrue(env['current227'](227,{'old':True}));self.assertTrue(env['current227'](227,{'new':True}))
  self.assertEqual(env['phase227'](M['REG'],None,None,None,None,None,None,None),'new-phase')
  self.assertEqual(env['phase227']('/old',None,None,None,None,None,None,None),'old-phase')

if __name__=='__main__':unittest.main()
