"""Offline source and immutable-metadata models; never service or qualification evidence."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
C=runpy.run_path(str(HERE/'common.py'));Q=runpy.run_path(str(HERE/'qualify.py'));P=runpy.run_path(str(HERE/'prepare.py'));M=Q['M'];J=M['J']
S=ROOT/C['STARTUP_PACKAGE'];G=runpy.run_path(str(ROOT/C['GUARD_PACKAGE']/'guard_binding.py'))
T=runpy.run_path(str(S/'test_current266.py'))
REPORT=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1047/completion.json',sha256='e6c04b37cc6ec84d4e94e8b6944790d98ab7a471bdb948df5e0d90f11e5f6ae3')

def report_model():
 read,seen=T['reader']();old,_=T['originals'](read);b=J['binding'](old)
 doc=read(REPORT);cfg=read(doc['configuration']);obs=read(doc['observer'])
 live212=J['A']['launch'](old['activation'],read,cfg['joint_91692166']['review']['212']['watcher'])
 args=[REPORT,b,read(J['QUAL'])['scope_bindings'],dict(proof=cfg['joint_115174703']['review']['proof']),live212,J['launch266'](read),J['peers'](read),read,J['Q']['timestamp'](obs['recorded_at_utc'])]
 rv=J['report_fields'](*args)
 pair=dict(rv,report=REPORT,activation=b,scope_bindings=args[2],proof=args[3]['proof'],roster=read(J['RELEASE'])['roster'],active212=args[4],active266=args[5],peer264=args[6],publication_authorized=False)
 controls=dict(controls=b,proof=pair,report=REPORT,report_deadline_unix=M['deadline'](pair['deadline'],args[-1],180))
 return read,seen,args,controls

def admission():
 _,_,_,controls=report_model()
 ref=lambda name:dict(path=str(C['KIT']/name),sha256='1'*64)
 body=dict(schema='foundation-227-98265248-guard-build-admission-v7',unit=C['UNIT'],actor=ref('build.py'),recipe=ref('compiler-recipe.json'),controls=controls,control_pair=controls['proof'],
  roster_release=controls['controls']['release'],report=REPORT,source_publication=ref('source-publication.json'),duration_seconds=180,private_tmpfs_bytes=512<<20,tmpfs_included_in_ram=True,
  publication_authorized=False,production_admitted=False,argv=Q['command'](),fit=dict(cpus=[38,39],siblings=[102,103],ram_bytes=4<<30,persistent_bytes=128<<20,registered_controller_227=None,report_deadline_unix=controls['report_deadline_unix']))
 return body,ref

class Tests(unittest.TestCase):
 def test_exact_closed264_helpers_and_single_cpu_change(self):
  self.assertEqual(len(C['BRIDGE']),22)
  for name in C['BRIDGE']:
   old=(S/name).read_bytes();new=(HERE/name).read_bytes()
   if name=='pricing.py':self.assertEqual(new,old.replace(b'CPUS={38,44}',b'CPUS={38,39}'))
   else:self.assertEqual(new,old,name)
  self.assertEqual(hashlib.sha256((HERE/'current266.py').read_bytes()).hexdigest(),'9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b')
  for file in HERE.glob('*.py'):ast.parse(file.read_text(),str(file))
 def test_actual_v1047_report_and_archive_preserve_all_three_owners(self):
  read,seen,args,controls=report_model()
  self.assertEqual(controls['proof']['version'],1047);self.assertEqual(controls['proof']['sampled_at_utc'],'2026-12-13T13:20:32Z')
  self.assertEqual(controls['proof']['deadline'],'2026-12-13T13:50:32Z')
  self.assertEqual(J['archived'](controls['proof'],REPORT,controls['controls'],read),controls['controls'])
  self.assertEqual(set(controls['controls']['closed264']),{'reconciliation','drain','completion','full','strict'})
  self.assertGreater(len(seen),104)
  for seconds in (180,):
   self.assertEqual(M['deadline']('2026-12-13T13:50:32Z',args[-1],seconds),controls['report_deadline_unix'])
   with self.assertRaises(AssertionError):M['deadline']('2026-12-13T13:50:32Z',controls['report_deadline_unix']-270,seconds)
 def test_successor_observation_keeps_consecutive_lineage_and_actual_owners(self):
  read,_,args,_=report_model();prior=read(REPORT);oldobs=read(prior['observer'])
  newref=dict(path=REPORT['path'].replace('v1047','v1048'),sha256='a'*64)
  doc=copy.deepcopy(prior);cfg=copy.deepcopy(read(prior['configuration']));obs=copy.deepcopy(oldobs);fleet=copy.deepcopy(read(prior['fleet']))
  for name,letter in [('configuration','b'),('observer','c'),('fleet','d')]:doc[name]=dict(path=prior[name]['path'].replace('v1047','v1048'),sha256=letter*64)
  cfg['previous_completion']=REPORT;cfg['previous_fleet']=prior['fleet']
  obs['recorded_at_utc']='2026-12-13T13:50:32Z'
  obs['cadence'].update(previous_sample=prior['observer']['path'],previous_sample_sha256=prior['observer']['sha256'],previous_sample_recorded_at_utc=oldobs['recorded_at_utc'],next_routine_observation_not_before_utc='2026-12-13T14:20:32Z')
  fleet.update(observer_receipt=doc['observer']['path'],observer_sha256=doc['observer']['sha256'],sampled_at_utc=obs['recorded_at_utc'])
  values={newref['path']:doc,doc['configuration']['path']:cfg,doc['observer']['path']:obs,doc['fleet']['path']:fleet}
  successor=lambda r:values[r['path']] if r['path'] in values else read(r)
  changed=list(args);changed[0]=newref;changed[7]=successor;changed[8]=J['Q']['timestamp'](obs['recorded_at_utc'])
  result=J['report_fields'](*changed)
  self.assertEqual(result['version'],1048);self.assertEqual(result['deadline'],'2026-12-13T14:20:32Z')
  cfg['previous_completion']=J['V1046']
  with self.assertRaises((AssertionError,KeyError)):J['report_fields'](*changed)
 def test_unknown_report_owner_and_reopened264_are_rejected(self):
  read,_,args,_=report_model();doc=read(REPORT)
  fleet=read(doc['fleet']);active=copy.deepcopy(fleet);active['active'].append(dict(epoch=231))
  changed=list(args);changed[7]=lambda r:active if r==doc['fleet'] else read(r)
  with self.assertRaises((AssertionError,KeyError)):J['report_fields'](*changed)
  active=copy.deepcopy(fleet);active['unit_census'][J['H']['VERIFIER']]['ActiveState']='active'
  with self.assertRaises((AssertionError,KeyError)):J['report_fields'](*changed)
 def test_admission_exact_scope_deadline_and_owner_pair(self):
  body,ref=admission();controls=copy.deepcopy(body['controls'])
  check=lambda a:Q['admission_fields'](a,ref('compiler-recipe.json'),ref('build.py'),controls,ref('source-publication.json'))
  self.assertEqual(check(body),body)
  for key,value in [('unit','foreign.service'),('roster_release',{}),('control_pair',{}),('duration_seconds',181),('production_admitted',True),('argv',[]),('tmpfs_included_in_ram',False)]:
   bad=copy.deepcopy(body);bad[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):check(bad)
  for key,value in [('cpus',[16,17]),('siblings',[80,81]),('ram_bytes',1),('persistent_bytes',0),('report_deadline_unix',0),('registered_controller_227',{})]:
   bad=copy.deepcopy(body);bad['fit'][key]=value
   with self.subTest(fit=key),self.assertRaises(AssertionError):check(bad)
 def test_command_retains_bounded_no_swap_private_compiler(self):
  command=Q['command']()
  for option in ('AllowedCPUs=38-39','CPUAffinity=38-39','MemoryMax=4G','MemorySwapMax=0','TemporaryFileSystem=/tmp:size=512M,noswap,mode=1777','PrivateNetwork=yes','RuntimeMaxSec=180','KillMode=control-group','Restart=no'):
   self.assertEqual(command.count('--property='+option),1)
  self.assertEqual(command[-4:],['--','/usr/bin/python3','-IB',str(C['KIT']/'build.py')])
 def test_closure_requires_exact_pid1_success_and_physical_drain(self):
  ref=dict(path='/test-only/launch',sha256='1'*64);launch=dict(owner=dict(InvocationID='2'*32),boot_id='3'*32)
  event=dict(MESSAGE_ID=Q['SUCCESS'],_BOOT_ID='3'*32,_PID='1',_UID='0',UNIT=C['UNIT'],INVOCATION_ID='2'*32,MESSAGE=C['UNIT']+': Deactivated successfully.',__CURSOR='s=test-only')
  self.assertTrue(Q['drain_fields'](ref,launch,Q['EMPTY'],True,[event])['cgroup_gone'])
  for key,value in [('_PID','2'),('_UID','1000'),('UNIT','foreign.service'),('INVOCATION_ID','4'*32),('_BOOT_ID','4'*32),('MESSAGE_ID','other'),('MESSAGE','Failed'),('__CURSOR','')]:
   bad=dict(event);bad[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):Q['drain_fields'](ref,launch,Q['EMPTY'],True,[bad])
  for state,physical,events in [(dict(Q['EMPTY'],MainPID='1'),True,[event]),(Q['EMPTY'],False,[event]),(Q['EMPTY'],True,[]),(Q['EMPTY'],True,[event,event])]:
   with self.assertRaises(AssertionError):Q['drain_fields'](ref,launch,state,physical,events)
 def test_rendered_kit_aggregate_covers_every_actual_source_member(self):
  prepare=P['render'];globals_=prepare.__globals__;oldc=globals_['C'];oldbound=globals_['bound']
  read,_=T['reader']();recipe=runpy.run_path(str(ROOT/C['GUARD_PACKAGE']/'recipe.py'))
  _,r=recipe['prepare'](ROOT,'f'*40,read)
  # Source/publication is deliberately an in-memory test double; no receipt is written.
  publication=dict(previous_controls=C['ref'](C['PREVIOUS']))
  try:
   globals_['C']=dict(C,source_confirmation=lambda root,revision,body:publication)
   globals_['bound']=read
   files=prepare(ROOT,'f'*40)
  finally:globals_['C']=oldc;globals_['bound']=oldbound
  self.assertEqual(set(files),C['expected_members'](G));self.assertEqual(len(files),38)
  self.assertEqual(json.loads(files['compiler-recipe.json'])['selected_test_commands'],r['selected_test_commands'])
  summary=P['summary'](files);self.assertEqual(summary['sha256'],C['sha'](C['encode']({n:C['sha'](raw) for n,raw in files.items()})))
  changed=dict(files);changed['qualify.py']+=b'\n'
  self.assertNotEqual(P['summary'](changed)['sha256'],summary['sha256'])
  for n,rel in C['source_paths']().items():self.assertEqual(files[n],(ROOT/rel).read_bytes())
 def test_guard_child_binds_published_operator_and_archived_controls(self):
  source=(ROOT/C['GUARD_PACKAGE']/'build.py').read_text()
  self.assertIn("C['verify_source'](r,",source);self.assertIn("Q['admission_fields'](a,",source);self.assertIn("Q['M']['archived'](a['controls'],bound)",source)
  self.assertLess(source.index("C['verify_source'](r,"),source.index("subprocess.run(r['commands'][name]"))
  self.assertIn("a['control_pair']['activation']['closed264']",source)
if __name__=='__main__':unittest.main()
