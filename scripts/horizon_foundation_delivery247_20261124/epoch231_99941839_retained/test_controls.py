"""Metadata-only contract tests; never start an owner or scan an archive."""
import copy,hashlib,json,runpy,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock
HERE=Path(__file__).resolve().parent
L=runpy.run_path(str(HERE/'launch.py'))
P=runpy.run_path(str(HERE/'prepare_deployment.py'))
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-runtime-profile-actual-dec11-v1')
NS=Path('/var/lib/jetstreamer/horizon231-99941839-retained-namespace-dec11-v1')
class Controls(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=json.loads((AUDIT/'profile-candidate.json').read_bytes());cls.c=json.loads((AUDIT/'candidate-ready.json').read_bytes());cls.l=json.loads((NS/'layout.json').read_bytes())
 def test_actual_candidate_preserves_genuine_namespace(self):
  P['validate_candidate'](self.p,self.c)
  self.assertEqual(self.p['namespace'],self.c['namespace'])
 def test_admin6_reassignment_preserves_all_namespace_contract_fields(self):
  repaired=P['runtime_cpu_profile'](self.p)
  self.assertEqual({k for k in self.p if self.p[k]!=repaired[k]},{'watcher_cpu','exclusive_cpus'})
  self.assertEqual((repaired['producer_cpus'],repaired['guard_cpu'],repaired['watcher_cpu']),('0-5',7,6))
  self.assertEqual(repaired['exclusive_cpus'],'0-7,64-71')
  P['validate_cpu_reassignment'](self.p,repaired)
  for key,value in [('watcher_cpu',9),('producer_cpus','0-6'),('guard_cpu',6),('exclusive_cpus','0-7'),('node',None),('worker',None),('namespace',None),('adjacent_layout',None),('metadata_aliases',[]),('readonly_bindings',[]),('node_plan_inputs',{}),('properties',{}),('scratch_tmpfs_bytes',0)]:
   changed=copy.deepcopy(repaired);changed[key]=value
   with self.assertRaises(AssertionError,msg=key):P['validate_cpu_reassignment'](self.p,changed)
  with self.assertRaises(AssertionError):P['validate_cpu_reassignment'](self.p,repaired|{'foreign':True})
  for key,value in [('producer_cpus','0-6'),('guard_cpu',6),('watcher_cpu',8),('exclusive_cpus','0-5,7,9')]:
   changed=copy.deepcopy(self.p);changed[key]=value
   with self.assertRaises(AssertionError,msg=key):P['runtime_cpu_profile'](changed)
 def test_verification_units_share_released_admin6(self):
  v=runpy.run_path(str(HERE/'prepare_verification.py'))
  for text in v['render']('a'*64).values():
   self.assertIn('AllowedCPUs=6\nCPUAffinity=6\n',text)
   self.assertNotIn('AllowedCPUs=9',text)
 def test_candidate_rejects_short_extent_or_authority(self):
  for key,value in [('positions',15114),('strict_overlap_required_positions',7363),('checkpoint_slots',[99919374,99934488,99941839]),('namespace_verified',False),('publication_authorized',True),('replay_admitted',True),('guard_qualified',True),('node',self.p['worker'])]:
   p=copy.deepcopy(self.p);p[key]=value
   with self.assertRaises(AssertionError,msg=key):P['validate_candidate'](p,self.c)
 def test_metadata_overlays_bind_each_exact_original_noexec(self):
  bindings,noexec,overlays=L['mount_scope'](self.l)
  for a in self.l['metadata_aliases']:
   self.assertIn(a['copy']['path']+':'+a['original']['path'],bindings)
   self.assertIn(a['original']['path'],noexec)
  self.assertEqual(len(self.l['metadata_aliases']),11)
  for root in self.l['metadata_overlay_roots']:self.assertIn(root+':ro,nosuid,nodev,noexec,noswap,size=1M,mode=0755',overlays)
 def test_payload_bind_is_readonly_without_copy_and_images_executable(self):
  bindings,noexec,_=L['mount_scope'](self.l)
  self.assertIn(self.l['snapshot']['target'],bindings);self.assertIn(self.l['snapshot']['target'],noexec)
  for image in self.l['images'].values():self.assertIn(image['path'],bindings);self.assertNotIn(image['path'],noexec)
  for row in self.l['indices']:self.assertIn(row['source']+':'+row['target'],bindings);self.assertIn(row['target'],noexec)
 def test_retained_inputs_use_predecessor_not_bootstrap(self):
  self.assertEqual(self.p['node_plan_inputs']['predecessor_terminal'],self.l['small_inputs']['predecessor_terminal'])
  self.assertNotEqual(self.p['node_plan_inputs']['predecessor_terminal'],self.l['small_inputs']['bootstrap_terminal'])
  self.assertEqual(self.p['node_plan_inputs']['snapshot']['path'],self.l['snapshot']['target'])
 def test_receiver_charge_keeps_inactive_mount_and_avoids_known_active_double_charge(self):
  rows={'a':dict(active=True,application_ram_bytes=10),'b':dict(active=False,application_ram_bytes=20),'c':dict(active=True,application_ram_bytes=30)}
  self.assertEqual(L['receiver_charge'](rows,{'a':{}}),50)
  self.assertEqual(L['receiver_charge'](rows,{}),60)
  self.assertEqual(L['receiver_charge'](rows,{'a':{},'b':{},'c':{}}),20)
 def test_live_input_identity_rejects_changed_inode_and_timestamp(self):
  row=self.l['indices'][0];path=Path(row['source']);L['identity'](path,row['identity'])
  for key in ['inode','device','bytes','ctime_ns','mtime_ns']:
   wrong=row['identity']|{key:row['identity'][key]+1}
   with self.assertRaises(AssertionError,msg=key):L['identity'](path,wrong)
 def test_actual_namespace_left_only_empty_mountpoints(self):
  self.assertEqual(L['project'](self.l),{'empty_namespace_root_verified':True,'index_mountpoints':3,'worker_started':False})
 def test_cleanup_requires_kernel_and_pid1_drain(self):
  row=dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
  absent=Mock();absent.exists.return_value=False
  L['require_physical_drain'](row,[absent])
  for key,value in [('ActiveState','active'),('MainPID','123'),('ControlPID','321'),('ControlGroup','/system.slice/producer'),('Job','99')]:
   with self.assertRaises(AssertionError,msg=key):L['require_physical_drain'](row|{key:value},[absent])
  remaining=Mock();remaining.exists.return_value=True
  with self.assertRaises(AssertionError):L['require_physical_drain'](row,[remaining])
 def test_cleanup_never_disarms_guard_if_producer_drain_fails(self):
  calls=[];sealed=[];iid='a'*32
  before=dict(ActiveState='active',InvocationID=iid,MainPID='123',ControlPID='0',ControlGroup='/system.slice/'+L['UNIT'],Job='',ExecStart='node')
  after=before|dict(ActiveState='inactive',MainPID='0',ControlGroup='')
  # A residual PID 1 job is enough to fail before any guard/timer action.
  after['Job']='99'
  sequence=iter([before,after])
  ops=dict(props=lambda *a:next(sequence),run=lambda *a,**k:calls.append(a),seal=lambda *a:sealed.append(a))
  with self.assertRaises(AssertionError):L['failed_startup'](ops,iid,{}, {},{},RuntimeError('startup failed'))
  self.assertEqual(calls,[('systemctl','stop',L['UNIT'])])
  self.assertEqual(len(sealed),1);self.assertIn('cleanup_error',sealed[0][1]['cleanup'])
 def test_cleanup_rejects_foreign_invocation_before_stop(self):
  calls=[];sealed=[]
  before=dict(ActiveState='active',InvocationID='b'*32,MainPID='123',ControlPID='0',ControlGroup='',Job='',ExecStart='node')
  ops=dict(props=lambda *a:before,run=lambda *a,**k:calls.append(a),seal=lambda *a:sealed.append(a))
  with self.assertRaises(AssertionError):L['failed_startup'](ops,'a'*32,{}, {},{},RuntimeError('startup failed'))
  self.assertFalse(calls);self.assertEqual(len(sealed),1)
 def test_cleanup_exact_drain_precedes_guard_disarm(self):
  with tempfile.TemporaryDirectory() as directory:
   code=runpy.run_path(str(HERE/'launch.py'));g=code['failed_startup'].__globals__;g['STATE']=Path(directory)
   (g['STATE']/'guard-plan.json').write_text('{}')
   calls=[];sealed=[];iid='a'*32;guard='exact-protective.service';timer='exact-protective.timer'
   plan_ref=dict(path=str(g['STATE']/'guard-plan.json'),sha256='c'*64)
   image=dict(path='/exact/guard',sha256='d'*64)
   before=dict(ActiveState='active',InvocationID=iid,MainPID='123',ControlPID='0',ControlGroup='',Job='',ExecStart='node')
   after=before|dict(ActiveState='inactive',MainPID='0')
   guard_row=dict(LoadState='loaded',ActiveState='active',InvocationID='e'*32,ExecStart=' '.join([*image.values(),*plan_ref.values()]))
   timer_row=dict(ActiveState='active',InvocationID='f'*32,Unit=guard)
   states={code['UNIT']:iter([before,after]),guard:iter([guard_row,guard_row]),timer:iter([timer_row,timer_row])}
   def props(unit,fields):calls.append(('show',unit));return next(states[unit])
   ops=dict(props=props,run=lambda *a,**k:calls.append(a),seal=lambda *a:sealed.append(a),ref=lambda p:plan_ref,bound=lambda r:dict(unit=code['UNIT'],invocation_id=iid))
   code['failed_startup'](ops,iid,dict(guard_unit=guard,guard=image),{},{},RuntimeError('startup failed'))
   stops=[x for x in calls if x[0]=='systemctl']
   self.assertEqual(stops,[('systemctl','stop',code['UNIT']),('systemctl','stop',timer),('systemctl','stop',guard)])
   self.assertEqual(calls[2],('show',code['UNIT']))
   self.assertTrue(sealed[0][1]['cleanup']['producer_physically_drained'])
 def test_compiled_required_selector_cannot_be_omitted(self):
  d=runpy.run_path(str(HERE/'seal_dispatch.py'))
  for kind,selectors in d['REQUIRED_TESTS'].items():
   positive={'tests':'\n'.join('test '+s+' ... ok' for s in selectors)};d['require_tests'](kind,positive)
   for missing in selectors:
    changed={'tests':positive['tests'].replace('test '+missing+' ... ok','test '+missing+' ... ignored')}
    with self.assertRaises(AssertionError,msg=missing):d['require_tests'](kind,changed)
if __name__=='__main__':unittest.main()
