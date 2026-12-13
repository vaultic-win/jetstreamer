import ast,copy,hashlib,json,re,runpy,unittest
from unittest.mock import patch
from pathlib import Path
HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/'build.py'));P=runpy.run_path(str(HERE/'prepare.py'))
A=runpy.run_path(str(HERE/'admit.py'))
J=runpy.run_path(str(HERE/'joint.py'))
PIN=J['pin']
REFS=J['arguments']('1'*64,'2'*64,'3'*64,'4'*64)
BAD=(AssertionError,ValueError,KeyError)
RECIPE=json.loads((HERE/'recipe.json').read_bytes())
def transcript(names,ignored):
 count=len(names)+ignored
 return '\n'.join(['running '+str(count)+(' test' if count==1 else ' tests'),*(['test tests::actual_source_metadata ... ignored, root-admitted exact metadata qualification only'] if ignored else []),*['test '+x+' ... ok' for x in names],f'test result: ok. {len(names)} passed; 0 failed; {ignored} ignored; 0 measured; 0 filtered out; finished in 0.00s'])
class Qualification(unittest.TestCase):
 def test_exact_five_phase_recipe(self):
  self.assertEqual(B['validate_recipe'](RECIPE),RECIPE['commands'])
  self.assertEqual([r['phase'] for r in RECIPE['commands']],['test-compile','tests','actual-metadata-test','source-compile','actual-source-validation'])
 def test_phase_drop_reorder_and_argv_rejected(self):
  for index in range(5):
   for operation in ('drop','swap','argv'):
    r=copy.deepcopy(RECIPE)
    if operation=='drop':r['commands'].pop(index)
    elif operation=='swap':r['commands'][index],r['commands'][(index+1)%5]=r['commands'][(index+1)%5],r['commands'][index]
    else:r['commands'][index]['argv'].append('--foreign')
    with self.assertRaises(AssertionError):B['validate_recipe'](r)
 def test_frozen_source_recipe_bindings(self):
  for key,value in [('revision','0'*40),('worktree','/tmp/other'),('output_directory','/tmp/output')]:
   r=copy.deepcopy(RECIPE);r[key]=value
   with self.assertRaises(AssertionError):B['validate_recipe'](r)
  r=copy.deepcopy(RECIPE);r['source']['sha256']='0'*64
  with self.assertRaises(AssertionError):B['validate_recipe'](r)
 def test_normal_tests_require_thirteen_and_one_ignored(self):
  text=transcript(B['SELECTORS'],1);B['validate_tests'](text)
  for bad in [text.replace('13 passed','12 passed'),text.replace('1 ignored','0 ignored'),text.replace('test '+B['SELECTORS'][0]+' ... ok',''),text+'\ntest '+B['SELECTORS'][0]+' ... ok']:
   with self.assertRaises(AssertionError):B['validate_tests'](bad)
 def test_metadata_test_is_mandatory(self):
  text=transcript(['tests::actual_source_metadata'],0);B['validate_metadata_test'](text)
  for bad in [text.replace('1 passed','0 passed'),text.replace('0 ignored','1 ignored'),text.replace(' ... ok',' ... ignored')]:
   with self.assertRaises(AssertionError):B['validate_metadata_test'](bad)
 def test_render_preserves_original_metadata_paths(self):
  members,m=P['render']('1'*40,'2'*40)
  self.assertEqual(len(members),19)
  self.assertEqual(m['input_packet'],RECIPE['prospect']);self.assertEqual(m['closure_binding'],RECIPE['closure_binding'])
  self.assertEqual(m['worktree'],RECIPE['worktree']);self.assertNotEqual(m['operator_worktree'],m['worktree'])
  self.assertEqual(m['normal_test_count'],13);self.assertEqual(m['metadata_test_count'],1)
  self.assertFalse(m['compiler_started'] or m['publication_authorized'])
 def test_all_python_sources_parse(self):
  for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
 def test_actual_metadata_receipt_checked_on_build_and_finish(self):
  build=(HERE/'build.py').read_text();finish=(HERE/'finish.py').read_text()
  self.assertIn("validate_metadata_test(output);metadata_output=output",build)
  self.assertIn("actor['validate_metadata_test'](b['actual_metadata_test_output'])",finish)
  self.assertIn("b['command_results'][2]['stdout']==b['actual_metadata_test_output']",finish)
 def test_selectors_come_from_actual_rust(self):
  rust=(B['TREE']/B['SOURCE']).read_text()
  self.assertEqual(B['SELECTORS'],['tests::'+name for name in re.findall(r'#\[test\]\s+fn (\w+)\(',rust)])
  self.assertEqual(rust.count('#[test]'),14)
  self.assertEqual(rust.count('#[ignore = "root-admitted exact metadata qualification only"]'),1)
  for name in B['SELECTORS']:
   with self.assertRaises(AssertionError):B['validate_tests'](transcript(B['SELECTORS'],1).replace(name,'tests::foreign'))
 def test_budget_and_drain_contract(self):
  self.assertEqual((A['CPUS'],A['RAM'],A['DISK'],A['DURATION']),({56,57},1<<30,128<<20,120))
  self.assertEqual(A['UNIT'],B['UNIT'])
  self.assertEqual(A['KIT'],B['KIT'])
  a=(HERE/'admit.py').read_text();f=(HERE/'finish.py').read_text()
  for key in ('AllowedCPUs=56-57','MemoryMax=1G','MemorySwapMax=0','TemporaryFileSystem=/tmp:size=128M,noswap,mode=1777','controls.check_fit(basis,fit,report,bound,CPUS,RAM,DISK,pair,props)','flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)','PrivateNetwork=yes'):
   self.assertIn(key,a)
  self.assertIn("ops['success'](unit,iid,success[0]['__CURSOR'])",f)
  deadline={'deadline':'2026-12-13T09:37:05Z'};stamp=J['Q']['timestamp'](deadline['deadline'])
  with patch('time.time',return_value=stamp-211):self.assertEqual(A['deadline'](deadline),stamp)
  with patch('time.time',return_value=stamp-210):
   with self.assertRaises(AssertionError):A['deadline'](deadline)
  for stamp in (-1,90,91):
   with self.assertRaises(AssertionError):J['fresh'](dict(recorded_unix_seconds=1),stamp+1)
  J['fresh'](dict(recorded_unix_seconds=1),90)
 def test_frozen_staged_and_future_joint_paths(self):
  self.assertEqual(tuple(REFS[k]['path'] for k in J['KEYS']),tuple(map(str,J['PATHS'])))
  pair=REFS['staged']
  self.assertEqual(pair['claim']['sha256'],J['CLAIM'])
  self.assertEqual(J['TR']['REGISTRATION'],J['OLD']['registration'])
  self.assertNotEqual(J['TR']['OLD'],J['TR']['NEW'])
  self.assertEqual(J['B']['checked'](dict(J['OLD'],staged=pair))['staged'],pair)
  for arg in (None,'','1'*64,'0'*64,'F'*64):
   with self.assertRaises(BAD):J['arguments']('1'*64,arg,'3'*64,'4'*64)
  with self.assertRaises(BAD):J['report_lineage'](J['ANCHOR'],lambda r:1/0)
 def test_pinned_recipe_and_unchanged_support(self):
  self.assertEqual(len(RECIPE['control_sources']),11)
  self.assertEqual(hashlib.sha256((HERE/'recipe.json').read_bytes()).hexdigest(),P['RECIPE_SHA'])
  members,m=P['render']('a'*40,'b'*40)
  for name,pin in RECIPE['control_sources'].items():
   self.assertEqual(members[name],Path(pin['path']).read_bytes())
   self.assertEqual(m['members'][name],pin['sha256'])
  self.assertEqual(len(m['source_metadata']),6)
  self.assertEqual(J['P']['CPUS'],{56,57})
  self.assertEqual(A['FIT']['PROJECT_SHA'],RECIPE['control_sources']['account_controller.py']['sha256'])
 def test_batch_git_exact_and_corrupt(self):
  tip='d'*40
  expected={str(i)+'.rs':hashlib.sha256(str(i).encode()).hexdigest() for i in range(70)}
  def git(*args,raw=None):
   if not raw:return args
   self.assertEqual(args,('cat-file','--batch'));self.assertLessEqual(len(raw.splitlines()),32)
   out=b''
   for name in raw.splitlines():
    n=name.split(b':')[1][:-3];header=b'blob '+str(len(n)).encode()
    oid=hashlib.sha1(header+b'\0'+n,usedforsecurity=False).hexdigest().encode()
    out+=oid+b' '+header+b'\n'+n+b'\n'
   return out
  lookup=J['batch_git'](expected,expected,tip,git)
  for rev in (tip,J['S']['PRIVATE']):
   for name,d in expected.items():self.assertEqual(hashlib.sha256(lookup('show',rev+':'+name)).hexdigest(),d)
  self.assertEqual(lookup('diff','--name-only'),('diff','--name-only'))
  for bad in [dict(expected,**{'1.rs':'a'*64}),{'../1.rs':'a'*64},{'1\n.rs':'a'*64}]:
   with self.assertRaises(BAD):J['batch_git'](bad,expected,tip,git)
  for mutate in [lambda b:b+b'X',lambda b:b[:-1],lambda b:b.replace(b'blob',b'tree')]:
   with self.assertRaises(BAD):J['batch_git'](expected,expected,tip,lambda *a,**k:mutate(git(*a,**k)))
 def test_candidate_denies_false_publication_and_bad_extent(self):
  packet=RECIPE['prospect'];closure=RECIPE['closure_binding']
  prior=dict(first=115133734,last=115167580,positions=33847,blocks=27600,skips=6247,indexed_bytes=26363918191,
    strict_comparison_required=True,all_ten_checkpoint_fields_required=True,checkpoint='seam')
  ext=dict(first=115167581,last=115174703,positions=7123,blocks=6400,skips=723,indexed_bytes=23)
  forbidden=['archive_payload_read','snapshot_payload_read','current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized']
  data=dict(schema='foundation-266-115174703-retained-source-candidate-v1',epoch=266,bootstrap_slot=115133733,
   first_slot=115133734,last_slot=115174703,source_inputs=packet,closure_binding=closure,
   positions=40970,blocks=34000,skips=6970,overlap=prior,new_segment=ext,indexed_bytes=26363918191+23,
   checkpoint_chain=['before']*6+['seam'],cursor_policy=dict(seam='seam',normalize=False,historical_delta_may_be_applied=False),
   held_identities=[0]*6,finalized_new_slots=[0]*6400,new_snapshot_payload_bytes=0,
   metadata_refs={v['path']:v['sha256'] for v in (packet,closure)},**dict.fromkeys(forbidden,False))
  check=lambda x:B['candidate_fields'](x,packet,closure)
  check(data)
  for key in forbidden:
   with self.assertRaises(BAD):check(dict(data,**{key:True}))
  for key in ['blocks','first','last','indexed_bytes','positions','skips']:
   with self.assertRaises(BAD):check(dict(data,new_segment=dict(ext,**{key:ext[key]+1})))
  with self.assertRaises(BAD):check(dict(data,cursor_policy=dict(data['cursor_policy'],normalize=True)))
 def test_reconcile_smt_and_held_owner_charges(self):
  reg=J['UNIT'];units=[reg,J['Q']['UNIT'],J['B']['UNIT']]
  owners={u:dict(systemd=dict(Id=u,MemoryMax='100',MemorySwapMax='0',AllowedCPUs=cpu),memory_current_bytes=10)
          for u,cpu in zip(units,['20-23','28-31','48-51'],strict=True)}
  c=dict(observer=1,fleet=2)
  cap=dict(fits=True,candidate_total_memory_bytes=0,candidate_disk_bytes=0,protected_226_suffix_state='verified-closed',
           combined_host_and_periodic_memory_reserve_bytes=10,checkpoint_227_controller_memory_bytes=0,
           required_hard_memory_bytes=310,required_remaining_memory_bytes=280,host_total_memory_bytes=800,
           available_memory_bytes=600,available_disk_bytes=500,required_disk_bytes=300)
  basis=dict(c,schema='foundation-active-capacity-census-v1',completion=1,owners=owners,verification_handoffs={},
   periodic_guards={'212':dict(unit='guard212'),'264':dict(unit='guard264')},capacity=cap,
   publication_authorized=False,admission_issued=False,remote_mutations=False,r2_mutations=False,candidate_held=False,
   checkpoint_227_controllers=[])
  fit=dict(owners=sorted(units),guards=['guard212','guard264'],held_mounts={'held':dict(active=False,application_ram_bytes=30)},
   cpus=[56,57],siblings=[120,121],auxiliary={},held_and_auxiliary_ram_bytes=30,registered_controller_227=None,
   ram_bytes=50,persistent_bytes=40,extra_266_disk=10,margins=dict(hard_ram=410,available_ram=240,disk=150))
  def check(b,f):J['P']['reconcile'](b,f,1,lambda _:c,{56,57},50,40)
  check(basis,fit)
  for key,value in [('owners',sorted(units[:2])),('guards',['guard264']),('held_and_auxiliary_ram_bytes',0),
                    ('siblings',[120]),('margins',dict(fit['margins'],hard_ram=440))]:
   with self.assertRaises(BAD):check(basis,dict(fit,**{key:value}))
  for cpu in ['56','57','120','121','118-121']:
   bad=copy.deepcopy(basis);bad['owners'][reg]['systemd']['AllowedCPUs']=cpu
   with self.assertRaises(BAD):check(bad,fit)

 def test_new_212_report_and_current_owner(self):
  iid='a'*32
  reg=dict(schema='jetstreamer-historical-performance-launch-receipt-v1',kind='epoch212-private-91692166-retained-disk-window',
      unit=J['UNIT'],epoch=212,profile=J['PROFILE'],run_root='/home/ubuntu/.jetstreamer-private/qualification-212-91692166-retained-v1',
      bootstrap_slot=91635541,first_replay_slot=91635542,target_slot=91692166,terminal_slot=91692166,launched=True,
      entry_replay_requested=True,canonical_epoch_publication_authorized=False,remote_mutations=False,r2_mutations=False,
      invocation_id=iid,main_pid=388,process_start_ticks=939,
      evidence=dict(units=[dict(unit=J['UNIT'],invocation_id=iid,main_pid=388,load_state='loaded',
                               active_state='active',sub_state='running',restarts=0,result='success')]))
  owner=dict(Id=J['UNIT'],InvocationID=iid,MainPID='388',ActiveState='active',SubState='running',NRestarts='0',
             ControlGroup='/system.slice/'+J['UNIT'])
  rr=REFS['registration']
  fields=dict(launch_receipt=rr['path'],launch_receipt_sha256=rr['sha256'],epoch=212)
  row=dict(fields,phase='diagnostic-qualification',ordinary_replay_claim=False,scope_first_epoch=212,
           scope_last_epoch=212,scratch_path=reg['run_root'],producer=owner)
  fleet=dict(active=[row],unit_census={J['UNIT']:owner},diagnostics=[dict(fields,live=True,launch_invocation_id=iid)])
  obs=dict(diagnostic_replays=[dict(range='212-212',producer_unit=J['UNIT'],expected_producer_invocation_id=iid,
                                    status='observed',observation=dict(invocation_binding_stable=True))])
  def check():return J['active212'](rr,reg,obs,fleet)
  self.assertEqual(check(),row)
  watcher=dict(InvocationID='b'*32,MainPID='399',AllowedCPUs='25')
  actual=dict(watcher,Id=J['TERMINAL'],ControlGroup='/system.slice/'+J['TERMINAL'],ActiveState='active')
  pair=dict(producer_invocation=iid,watcher_invocation=watcher['InvocationID'],watcher='sample')
  basis=dict(active_hourly_212_registration=rr,owners={J['UNIT']:dict(systemd=owner,process_start_ticks=939),
                    J['TERMINAL']:dict(systemd=actual,process_start_ticks=1042)})
  def live():J['current212'](basis,REFS,pair,lambda r:reg if r==rr else dict(registration=rr,watcher=watcher))
  live()
  for obj,key,val,fn in (
    (row,'launch_receipt_sha256','b'*64,check),(row,'ordinary_replay_claim',True,check),
    (owner,'MainPID','0',check),(owner,'InvocationID','c'*32,check),(reg,'target_slot',91685157,check),
    (reg,'canonical_epoch_publication_authorized',True,check),
    (fleet,'active',[],check),(fleet,'active',[row,row],check),(obs,'diagnostic_replays',[],check),
    (obs['diagnostic_replays'][0]['observation'],'invocation_binding_stable',False,check),
    (basis,'active_hourly_212_registration',J['OLD']['registration'],live),
    (basis['owners'][J['UNIT']],'process_start_ticks',938,live),(actual,'AllowedCPUs','26',live),
    (actual,'InvocationID',iid,live),(owner,'ControlGroup','',live)):
   with patch.dict(obj,{key:val}),self.assertRaises(BAD):fn()

 def test_report_lineage_must_be_contiguous(self):
  anchor=J['ANCHOR'];diag=J['DIAG'];root=diag/'horizon-foundation-seven-lane-v1040'
  new=PIN(root/'completion.json','9'*64)
  builds=J['B']['expected'](REFS['staged'])
  accepts={k+'_acceptance':v for k,v in builds.items()}
  def report(idx):
   where=diag/f'horizon-foundation-seven-lane-v{idx}'
   return dict(configuration=PIN(where/'reporting-config.json','2'*64),controls=builds,
      observer=PIN(diag/f'horizon-resume-observer-20261120-v{idx}.json','3'*64),
      fleet=PIN(where/'fleet.json','aab79effe934ac45df63affe1b6afa95fb73244147ff10ddea49201e1e8af356'))
  a,b=report(1039),report(1040)
  conf=dict(accepts,previous_completion=anchor,previous_fleet=a['fleet'])
  at='2026-12-13T09:07:05Z'
  times=dict(previous_sample=a['observer']['path'],previous_sample_sha256=a['observer']['sha256'],
     previous_sample_recorded_at_utc=at,minimum_interval_seconds=1800,routine_minimum_interval_enforced=True)
  docs={anchor['path']:a,new['path']:b,a['configuration']['path']:dict(accepts,previous_completion=J['EARLIER'],
       staged_delivery253=dict(claim=REFS['staged']['claim'])),b['configuration']['path']:conf,
       a['observer']['path']:dict(recorded_at_utc=at,cadence=dict(next_routine_observation_not_before_utc='2026-12-13T09:37:05Z')),
       b['observer']['path']:dict(recorded_at_utc='2026-12-13T09:37:05Z',cadence=times)}
  def check():return J['report_lineage'](new,lambda r:docs[r['path']])
  self.assertEqual(check(),1040)
  for obj,key,value in [(times,'previous_sample_sha256','8'*64),(times,'minimum_interval_seconds',600),
    (times,'routine_minimum_interval_enforced',False),(times,'previous_sample_recorded_at_utc','2000-01-01T00:00:00Z'),
    (conf,'previous_completion',dict(anchor,sha256='2'*64)),(conf,'previous_fleet',{}),
    (conf,'collector_acceptance','foreign'),(docs[b['observer']['path']],'recorded_at_utc','2026-12-13T09:37:04Z')]:
   with patch.dict(obj,{key:value}),self.assertRaises(BAD):check()

if __name__=='__main__':unittest.main()
