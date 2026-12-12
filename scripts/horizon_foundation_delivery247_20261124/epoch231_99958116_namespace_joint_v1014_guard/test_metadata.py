"""Offline actual-parent and synthetic namespace contracts; no host actions."""
import ast,copy,json,os,runpy,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));M=P['M'];W=runpy.run_path(str(HERE/'worker_exec_probe.py'));H=runpy.run_path(str(HERE/'mount_namespace.py'));Q=runpy.run_path(str(HERE/'qualify.py'));R=runpy.run_path(str(HERE/'receipts.py'))
# Explicit synthetic later control receipts exercise source-only preparation.
KEYS=('native','collector','fleet','release','native_drain','collector_drain','fleet_drain')
REFS={}
for i,key in enumerate(KEYS):
 kind=key.removesuffix('_drain') if key.endswith('_drain') else key
 if key=='release':kind='native';name='native-roster-release.json'
 elif key.endswith('_drain'):name='verified-drain.json'
 else:name='accepted-build.json'
 REFS[key]=dict(path='/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-'+kind+'/'+name,sha256=str(i+1)*64)
REPORT=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1014/completion.json',sha256='8'*64)
CACHE={}
def read(r):
 if r==REFS['release']:return dict(source_revision='af822499d0b938a3631be6de889aa9202b0f2d95',build=REFS['native'])
 if r==REPORT:return dict(controls={k:REFS[k] for k in ('native','collector','fleet')})
 if r['path'] not in CACHE:CACHE[r['path']]=M['bound'](r)
 return copy.deepcopy(CACHE[r['path']])
def request(phase='worker-eof'):
 return P['render'](REFS,REPORT,'a'*40,HERE.parents[2],read)[phase][1]
def profile(phase='worker-eof'):
 d=request(phase)['layout'];rows=[]
 for r in d['indices']:rows.append(dict(kind='index',path=r['source'],destination=r['target']))
 rows.append(dict(kind='snapshot',path=d['snapshot']['target'],destination=d['snapshot']['target']))
 rows.extend(dict(kind='metadata',path=r['copy']['path'],destination=r['original']['path']) for r in d['metadata_aliases'])
 rows.extend(dict(kind=k,path=d[k]['path'],destination=d[k]['path'],sha256=d[k]['sha256']) for k in ('node','worker'))
 for i,r in enumerate(rows):r.update(device=66305,inode=i+100,size=8972784 if r['kind']=='worker' else 123,mtime_ns=1,ctime_ns=2,uid=0,gid=1000 if r['kind'] in ('worker','node') else 0,mode=0o555 if r['kind'] in ('worker','node') else 0o444)
 d['file_bindings']=rows;d['worker_binding']=rows[-1];return d

def scratch_mount():return dict(target=str(M['ROOT']/'scratch'),mount_id=51,parent_id=50,filesystem='tmpfs',root='/',source='tmpfs',device='0:99',flags=['rw','nosuid','nodev','relatime'],super_flags=['rw','noswap','size=100663296k'],optional=[])
def worker_model(d):
 source,route=W['policy'](d);pid=100;identity=dict(device=99,inode=200,size=8972784,uid=1000,gid=1000,mode=0o555,mtime_ns=3,ctime_ns=4);mount=scratch_mount()
 return dict(schema='foundation-231-99958116-guarded-worker-copy-exec-v1',unit=d['unit'],producer_invocation='b'*32,producer_pid=pid,runner_plan_sha256='c'*64,worker_execution_route=route,source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],copy=dict(path=str(Path(route['probe_directory'])/'bound-worker/historical-worker'),sha256=W['WORKER_SHA'],identity=identity),child_executable_identity=identity,child_pid=101,child_start_ticks=1,child_parent_pid=pid,child_cgroup='0::/system.slice/'+d['unit'],child_mount_namespace=dict(device=4,inode=2),producer_mount_namespace=dict(device=4,inode=2),child_capabilities={k:0 for k in H['CAP_FIELDS']},child_uids=[1000]*4,child_gids=[1000]*4,child_groups=[],child_no_new_privileges=1,copy_mount=mount,copy_mount_flags=mount['flags'],stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,returncode=0,stdout_bytes=0,stderr_bytes=0,child_reaped=True,elapsed_seconds=.02,guard_release=dict(path='/test-only/guard.json',sha256='d'*64),publication_authorized=False,parent_confirmation=d['parent']['confirmation'],source_candidate=d['parent']['source'])

def receipt_models():
 data={};refs={}
 for phase in ('workerless','worker-eof'):
  p=profile(phase);kit=M['KITS'][phase];scope_ref=dict(path=str(kit/'scope.json'),sha256='c'*64)
  request_ref=dict(path=str(kit/'request.json'),sha256='f'*64);mount_ref=dict(path=str(kit/'bootstrap-proof/remount.json'),sha256='1'*64);stdout_ref=dict(path=str(kit/'stdout'),sha256='e'*64)
  ready=dict(invocation='b'*32,pid=100,scope_sha256='c'*64,remount_proof=mount_ref)
  plan=dict(path=str(kit/'guard-plan.json'),sha256='4'*64)
  sample_ref=dict(path=str(kit/('guard/sample-'+'a'*32+'.json')),sha256='d'*64);readable=dict(path=str(kit/'guard-proof-readable/sample.json'),sha256='d'*64)
  before=dict(device=66305,inode=400,size=200,mtime_ns=1,ctime_ns=2,uid=0,gid=0,mode=0o600)
  after=dict(before,mode=0o400,ctime_ns=3);copy_meta=dict(before,inode=401,gid=1000,mode=0o440)
  transport=dict(schema='foundation-231-99958116-readable-guard-proof-v1',scope_sha256='c'*64,producer_invocation='b'*32,producer_pid=100,original=sample_ref,readable=readable,original_before_freeze=before,original_identity=after,readable_identity=copy_meta,original_directory_unchanged=True,publication_authorized=False)
  sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',producer_invocation_id='b'*32,producer=dict(invocation_id='b'*32,pid=100,cgroup='/system.slice/'+p['unit']),plan=plan['path'],plan_sha256=plan['sha256'],guard_sha256=p['guard']['sha256'],producer_stop_enabled=True,trip_reason=None,workers=[],root_physical_observation=dict(exceeds_budget=False),root_physical_observation_error=None,worker_observation_error=None,r2_mutations=False,remote_mutations=False,scratch_deleted=False,guard_invocation_id='a'*32)
  scope=dict(profile=p,request=request_ref,host_mount_namespace=dict(device=4,inode=1),boot_id='12345678-1234-1234-1234-123456789abc')
  mounts=[dict(mount_id=i+1,parent_id=50,device='259:1',root=r['path'],target=r['destination'],flags=['ro','nosuid','nodev','noexec'],super_flags=['rw'],optional=[],filesystem='ext4',source='/test-only') for i,r in enumerate(p['file_bindings'])]
  remount=dict(schema='foundation-231-99958116-private-bind-remount-v1',scope_sha256='c'*64,invocation='b'*32,pid=100,host_mount_namespace=scope['host_mount_namespace'],private_mount_namespace=dict(device=4,inode=2),boot_id=scope['boot_id'],remount_flags=H['REMOUNT_FLAGS'],root_propagation_private=True,identities=[{k:r[k] for k in H['FIELD_NAMES']} for r in p['file_bindings']],before=mounts,after=mounts,exec_child=None)
  output=dict(scope=scope_ref,phase=phase,unit=p['unit'],parent=p['parent'],invocation='b'*32,pid=100,privileges_dropped=True,parent_started=False,replay_started=False,publication_authorized=False,scratch_no_swap_bytes=M['SCRATCH'],remount_proof=mount_ref,scratch_mount=scratch_mount(),worker_started=phase=='worker-eof')
  if phase=='workerless':output['kernel_exec_denials']=dict(node=13,worker=13)
  else:
   output.update(protocol_frames_sent=0,worker_exec_proof=worker_model(p));output['worker_exec_proof']['guard_release']=sample_ref
  drain=dict(schema='foundation-231-99958116-namespace-drain-v1',phase=phase,unit=p['unit'],parent_confirmation=p['parent']['confirmation'],scope=scope_ref,request=request_ref,producer=dict(InvocationID='b'*32,MainPID='100'),ready=ready,negative=refs.get('workerless'),producer_drained=True,guard_drained=True,scratch_drained=True,replay_admitted=False,publication_authorized=False,pid1_success_cursor='s=offline-only',guard_pid1_success_cursor='s=offline-guard-only',remount_proof=mount_ref,stdout=stdout_ref,guard_copy=transport,guard_plan=plan,runner=dict(path=str(kit/'fixture.py'),sha256=M['sha']((HERE/'fixture.py').read_bytes())),mount_helper=dict(path=str(kit/'mount_namespace.py'),sha256=M['sha']((HERE/'mount_namespace.py').read_bytes())))
  refs[phase]=dict(path=str(kit/'verified-drain.json'),sha256=('2' if phase=='workerless' else '3')*64)
  for ref,obj in [(refs[phase],drain),(scope_ref,scope),(request_ref,request(phase)),(stdout_ref,output),(mount_ref,remount),(sample_ref,sample),(readable,sample)]:data[ref['path']]=obj
 def reader(ref):return copy.deepcopy(data[ref['path']]) if ref['path'] in data else read(ref)
 return refs,data,reader

class Metadata(unittest.TestCase):
 def test_actual_parent_and_confirmation(self):
  result=M['parent'](P['PARENT'],read)
  self.assertEqual(result['node']['sha256'],'fbb854ac96633712478a19bbfdecc9d7ed6a1d89ad906f4f8761c840cdd1c987')
  self.assertEqual(result['worker']['sha256'],W['WORKER_SHA'])
  self.assertEqual(result['parent_copy_source']['sha256'],'b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6')
  self.assertEqual(M['ref'](result['confirmation_source']['path']),result['confirmation_source'])
 def test_parent_evidence_mutations_fail(self):
  M['parent'](P['PARENT'],read);d=read(P['PARENT']);dr=d['verified_drain'];base=read(dr)
  for field,val in [('source_revision','f'*40),('worker',{}),('cgroup_drained',False),('unique_cargo_files_rehashed_from_unmounted_ext4',1980),('passed_native_tests',[]),('runtime_probes_run',True)]:
   def bad(ref):
    obj=read(ref)
    if ref==dr:obj[field]=val
    return obj
   with self.subTest(field=field),self.assertRaises((AssertionError,KeyError)):M['parent'](P['PARENT'],bad)
  wrong=dict(P['PARENT'],sha256='f'*64)
  with self.assertRaises(AssertionError):M['parent'](wrong,read)
 def test_actual_donor_proves_direct_denial_only(self):
  donor=P['donor'](read);self.assertEqual(donor['completion']['sha256'],'63a738e658894074a731b63cf69c780c410bd60179f4b1a084ace131bc5f9934')
  actual=Path('/var/lib/jetstreamer/horizon231-99950049-retained-namespace-dec12-v1/fixture.py').read_text()
  def function(s):return next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='deny')
  self.assertEqual(ast.dump(function(actual)),ast.dump(function((HERE/'fixture.py').read_text())))
 def test_inert_preparation_two_new_phases(self):
  with patch('subprocess.check_output',side_effect=AssertionError('no process')),patch('subprocess.run',side_effect=AssertionError('no process')):
   kits=P['render'](REFS,REPORT,'a'*40,HERE.parents[2],read)
  self.assertEqual(set(kits),{'workerless','worker-eof'})
  for phase,(kit,r) in kits.items():
   self.assertNotEqual(r['layout']['unit'],M['UNIT']);self.assertEqual(r['layout']['cpu'],16);self.assertEqual(r['layout']['guard_cpu'],17)
   self.assertEqual(len(r['layout']['metadata_aliases']),12);self.assertEqual(r['layout']['scratch_bytes'],96<<30)
   self.assertFalse(r['replay_admitted']);self.assertEqual(set(r['operator_hashes']),set(P['MEMBERS']))
 def test_each_phase_can_bind_its_own_fresh_report(self):
  for phase in M['KITS']:
   with patch('subprocess.check_output',side_effect=AssertionError('no process')),patch('subprocess.run',side_effect=AssertionError('no process')):
    kits=P['render'](REFS,REPORT,'a'*40,HERE.parents[2],read,phase=phase)
   self.assertEqual(set(kits),{phase})
   self.assertEqual(kits[phase][1]['report'],REPORT)
  with self.assertRaises(AssertionError):P['render'](REFS,REPORT,'a'*40,HERE.parents[2],read,phase='production')
 def test_exact_unit_namespace_source_layout(self):
  d=profile();settings=Q['settings'](d)
  self.assertIn('AllowedCPUs=16',settings);self.assertIn('MemorySwapMax=0',settings)
  self.assertTrue(any(x.startswith('TemporaryFileSystem='+str(M['ROOT']/'scratch')+':rw,size=96G,noswap,nosuid,nodev,') for x in settings))
  denied=next(x for x in settings if x.startswith('NoExecPaths=')).split('=',1)[1].split()
  self.assertEqual(set(denied),{r['destination'] for r in d['file_bindings']})
  self.assertNotIn(str(M['ROOT']/'scratch'),denied);self.assertFalse(any(x.startswith(('ExecPaths=','BindPaths=')) for x in settings))
  self.assertNotIn(M['UNIT'],str(settings))
 def test_layout_mutations_reject(self):
  for field,val in [('unit',M['UNIT']),('cpu',6),('guard_cpu',7),('scratch_bytes',44<<30),('parent',{}),('replay_admitted',True)]:
   d=profile();d[field]=val
   with self.subTest(field=field),self.assertRaises((AssertionError,KeyError)):M['layout_fields'](d)
 def test_worker_eof_and_mutations(self):
  d=profile();good=worker_model(d);W['validate_receipt'](good,d,'c'*64,'b'*32,100)
  for field in ('copy_mode','same_inode','frame','initialize','replay','unreaped','child_owner','noexec','swappable','wrong_mount','wrong_parent'):
   bad=copy.deepcopy(good)
   if field=='copy_mode':bad['copy']['identity']['mode']=0o750
   if field=='same_inode':bad['copy']['identity'].update(device=d['worker_binding']['device'],inode=d['worker_binding']['inode'])
   if field=='frame':bad['stdin_bytes_sent']=1
   if field=='initialize':bad['initialize_request_sent']=True
   if field=='replay':bad['replay_requested']=True
   if field=='unreaped':bad['child_reaped']=False
   if field=='child_owner':bad['child_uids']=[0]*4
   if field=='noexec':bad['copy_mount']['flags'].append('noexec')
   if field=='swappable':bad['copy_mount']['super_flags'].remove('noswap')
   if field=='wrong_mount':bad['copy_mount']['target']=str(M['ROOT'])
   if field=='wrong_parent':bad['parent_confirmation']={}
   with self.subTest(field=field),self.assertRaises(AssertionError):W['validate_receipt'](bad,d,'c'*64,'b'*32,100)
 def test_every_source_mount_stays_strict(self):
  d=profile();rows=d['file_bindings'];H['validate_bindings'](rows,d['root'])
  mounts=[dict(mount_id=i+1,parent_id=50,device='259:1',root=r['path'],target=r['destination'],flags=['ro','nosuid','nodev','noexec'],super_flags=['rw'],filesystem='ext4',source='/test-only',optional=[]) for i,r in enumerate(rows)]
  H['file_mounts'](rows,mounts,True)
  for flag in ('ro','nosuid','nodev','noexec'):
   changed=copy.deepcopy(mounts);changed[-1]['flags'].remove(flag)
   with self.subTest(flag=flag),self.assertRaises(AssertionError):H['file_mounts'](rows,changed,True)
 def test_prior_scope_semantics_and_no_parent_execution(self):
  source=(HERE/'qualify.py').read_text();self.assertIn("['ActiveState','ControlGroup','Job']",source)
  self.assertIn("p['readback_cursor']",source);self.assertNotIn('strace',source+(HERE/'fixture.py').read_text())
  body=ast.parse((HERE/'fixture.py').read_text());calls=[n for n in ast.walk(body) if isinstance(n,ast.Call)]
  executable=[n for n in calls if isinstance(n.func,ast.Attribute) and n.func.attr in ('execv','execve')]
  self.assertEqual(len(executable),2) # setpriv drop + known ST_NOEXEC denial
 def test_parent_route_is_six_checkpoint_source(self):
  src=HERE.parent/'epoch231_retained99958116_parent/compiled-inputs/jetstreamer-node/src/checkpoint_continuation231.rs'
  self.assertIn('const HOURLY_SCRATCH_BYTES: u64 = 96 << 30;',src.read_text())
  self.assertEqual(len((HERE/'epoch-hashes.txt').read_text().splitlines()),6)
  ref=M['metadata_refs']()['source'];self.assertEqual(ref,M['G']['SOURCE'])
 def test_complete_receipt_chain_and_mutations(self):
  refs,data,reader=receipt_models();R['validate'](refs['worker-eof'],reader)
  for field in ('denial','parent_started','mirror','mount','ready'):
   refs,data,reader=receipt_models();d=data[refs['worker-eof']['path']]
   if field=='denial':n=data[refs['workerless']['path']];data[n['stdout']['path']]['kernel_exec_denials']['node']=2
   if field=='parent_started':data[d['stdout']['path']]['parent_started']=True
   if field=='mirror':d['guard_copy']['readable_identity']['mode']=0o444
   if field=='mount':data[d['remount_proof']['path']]['after'][-1]['flags'].remove('noexec')
   if field=='ready':d['ready']['pid']=999
   with self.subTest(field=field),self.assertRaises(AssertionError):R['validate'](refs['worker-eof'],reader)
 def test_rebind_rejects_missing_foreign_or_old_controls(self):
  for key in KEYS:
   bad=copy.deepcopy(REFS);bad[key]['path']+='.foreign'
   with self.subTest(key=key),self.assertRaises(AssertionError):P['render'](bad,REPORT,'a'*40,HERE.parents[2],read)
  old=dict(REPORT,path=REPORT['path'].replace('v1014','v1013'))
  def oldread(r):return read(REPORT) if r==old else read(r)
  with self.assertRaises(AssertionError):P['render'](REFS,old,'a'*40,HERE.parents[2],oldread)
  def wrongrelease(r):
   d=read(r)
   if r==REFS['release']:d['source_revision']='89edde9223b8ed44ae03bbde8abeebc907d99fcf'
   return d
  with self.assertRaises(AssertionError):P['render'](REFS,REPORT,'a'*40,HERE.parents[2],wrongrelease)
 def test_fit_uses_unchanged_fitter_and_absence_safe_projector(self):
  fit=runpy.run_path(str(HERE/'fit.py'));calls=[];capacity={'marker':'all-live-reserves'}
  census=dict(capacity=capacity,verification_handoffs=['present'],frozen_bank_probes=['present'])
  env={};exec('def live(snapshot,kit,cpu,ram,disk):\n assert snapshot is EXPECTED\n return dict(owners=["e230","e266-verifier","e256-uploader"],cpus=sorted(cpu),ram_bytes=ram,persistent_bytes=disk)\n',env)
  env['EXPECTED']=census
  def project(c):calls.append(c);return c,None
  def verified(path,digest):
   if path==fit['FITTER']:
    self.assertEqual(digest,'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8');return dict(live=env['live'])
   self.assertEqual(Path(path).name,'account_controller.py');self.assertEqual(digest,'2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994');return dict(projected=project)
  fit['live'].__globals__['verified']=verified
  result=fit['live'](census,HERE,{16,17},(3<<30)+(512<<20),512<<20)
  self.assertEqual(env['KIT'],fit['SUPPORT']);self.assertEqual(len(calls),2)
  self.assertIsNone(result['registered_controller_227']);self.assertEqual(census['capacity'],capacity)
  self.assertEqual(result['owners'],['e230','e266-verifier','e256-uploader'])

 def test_matching_later_report_requires_actual_pair_and_cadence(self):
  q=runpy.run_path(str(HERE/'paired_joint.py'))
  comp=dict(controls={k:REFS[k] for k in ('native','fleet')},observer=dict(path='/home/ubuntu/.codex/diagnostics/horizon-resume-observer-20261120-v1014.json',sha256='9'*64),fleet=dict(path=REPORT['path'].replace('completion.json','fleet.json'),sha256='a'*64))
  obs=dict(recorded_at_utc='2026-12-12T19:35:00Z',cadence=dict(observation_reason='routine',routine_minimum_interval_enforced=True,minimum_interval_seconds=1800,next_routine_observation_not_before_utc='2026-12-12T20:05:00Z'))
  fleet=dict(observer_receipt=comp['observer']['path'],observer_sha256=comp['observer']['sha256'],first_epoch=201,last_epoch=300,sampled_at_utc=obs['recorded_at_utc'])
  now=q['timestamp']('2026-12-12T19:40:00Z')
  self.assertEqual(q['report_fields'](REPORT,REFS,comp,obs,fleet,now),'2026-12-12T20:05:00Z')
  for mutation in ('old_pair','cadence','scope','foreign_observer','expired'):
   c,o,f=copy.deepcopy((comp,obs,fleet));n=now
   if mutation=='old_pair':c['controls']['native']=dict(REFS['native'],sha256='f'*64)
   if mutation=='cadence':o['cadence']['minimum_interval_seconds']=900
   if mutation=='scope':f['first_epoch']=101
   if mutation=='foreign_observer':f['observer_sha256']='b'*64
   if mutation=='expired':n=q['timestamp']('2026-12-12T20:05:01Z')
   with self.subTest(mutation=mutation),self.assertRaises(AssertionError):q['report_fields'](REPORT,REFS,c,o,f,n)

 def test_namespace_parent_and_guard_sources_are_unchanged(self):
  old=HERE.with_name('epoch231_99958116_namespace')
  for name in ('fixture.py','mount_namespace.py','parent_gate.py','parent_contract.py','compiled-metadata.json','donor-layout.json','epoch-hashes.txt','receipts.py'):
   self.assertEqual((HERE/name).read_bytes(),(old/name).read_bytes(),name)
  for name in ('worker_exec_probe.py','guard_proof.py'):
   before=(old/name).read_text();after=(HERE/name).read_text()
   for prior,new in [('qa-foundation-231-99958116-worker-eof-dec12-v1.service','horizon-qualify-231-99958116-worker-eof-joint-dec12-v5.service'),('horizon231-99958116-workerless-dec12-v1','horizon231-99958116-workerless-joint-dec12-v5'),('horizon231-99958116-worker-eof-dec12-v1','horizon231-99958116-worker-eof-joint-dec12-v5')]:before=before.replace(prior,new)
   self.assertEqual(before,after,name)
  self.assertIn("epoch231_99958116_namespace_joint_v1014_guard'/n",(HERE/'qualify.py').read_text())
  self.assertNotIn("M['RELEASE']",(HERE/'qualify.py').read_text())
  self.assertIn("q['controls'](references,tip,bound,ref,success,boot)",(HERE/'qualified_release.py').read_text())
  self.assertIn("q['report'](report,references,bound)",(HERE/'qualified_release.py').read_text())
  self.assertIn("['check_fit'](basis,fit,r['report']",(HERE/'qualify.py').read_text())

 def test_exact_absent_delivery_helper_correction(self):
  import hashlib
  raw=(HERE/'paired_joint.py').read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'a186ff447aeeac9480afbc02b65efa934692a12dfd4af2566d8585f62798601f')
  donor=HERE.with_name('epoch231_99958116_namespace_joint_v1014')
  for n in ('fixture.py','mount_namespace.py','parent_gate.py','parent_contract.py','compiled-metadata.json','donor-layout.json','epoch-hashes.txt','receipts.py','qualified_release.py','fit.py','account_controller.py'):
   self.assertEqual((HERE/n).read_bytes(),(donor/n).read_bytes(),n)

 def test_no_existing_files_are_modified(self):
  for f in HERE.glob('*.py'):ast.parse(f.read_text())
  self.assertEqual(M['KITS']['workerless'].name,'horizon231-99958116-workerless-joint-dec12-v5')
  self.assertEqual(M['KITS']['worker-eof'].name,'horizon231-99958116-worker-eof-joint-dec12-v5')
 def test_guard_plan_requires_dedicated_exact_name_for_each_phase(self):
  for phase,kit in M['KITS'].items():
   unit='horizon-qualify-231-99958116-'+phase+'-joint-dec12-v5.service'
   self.assertEqual(unit,request(phase)['layout']['unit'])
   plan=M['guard_plan'](phase,unit,kit,'a'*32,123456)
   self.assertEqual(plan,dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=unit,invocation_id='a'*32,filesystem='/home/ubuntu',minimum_free_bytes=123456,worker_root=str(M['ROOT']),maximum_root_physical_bytes=64<<20,maximum_worker_vmas=3500000,receipt_directory=str(kit/'guard')))
   for candidate in (unit.replace('horizon-qualify-','qa-foundation-'),unit.replace('-v5.','-v4.'),unit.replace('.service','-guard.service'),M['UNIT'],next(u for u in M['UNITS'].values() if u!=unit),unit+'\n',unit+'.scope'):
    with self.subTest(unit=candidate),self.assertRaises(AssertionError):M['guard_plan'](phase,candidate,kit,'a'*32,123456)
   for directory,iid,minimum in ((kit.parent,'a'*32,1234),(kit,'0'*32,1234),(kit,'A'*32,1234),(kit,'a'*32,True),(kit,'a'*32,-1)):
    with self.subTest(directory=directory,iid=iid,minimum=minimum),self.assertRaises(AssertionError):M['guard_plan'](phase,unit,directory,iid,minimum)
 def test_rejected_v4_metadata_reproduces_only_identity_change(self):
  v=M['V']/'horizon231-99958116-workerless-joint-dec12-v4'
  def record(name,digest):return M['bound'](dict(path=str(v/name),sha256=digest))
  old=record('guard-plan.json','8931c78882fa614995adf0f2a4485f3c9a29ee783185caa1221f6c7cb3b037c9')
  req=record('request.json','c5c48acd5fba8d8cadbef987b7e33f9e7da89828502adfbfc642aba81093c5e3')
  fit=record('fit.json','66aaaea511a50fd9ab00ef4af921d7b5f5928124e87c39a95c699787971b8d28')
  scope=record('scope.json','df72622608fe5768c8647694d1f0ae3f5c5f36fa59d63ba174629dbbc5ad8d5f')
  self.assertEqual(old['unit'],req['layout']['unit']);self.assertEqual(scope['profile']['unit'],old['unit'])
  self.assertEqual(old['invocation_id'],'6870594716114618884799a42fc3c536')
  self.assertEqual(old['unit'],'qa-foundation-231-99958116-workerless-joint-dec12-v4.service')
  self.assertEqual(scope['profile']['guard'],M['GUARD']);self.assertEqual(req['parent_confirmation'],P['PARENT'])
  phase='workerless';unit=M['UNITS'][phase];kit=M['KITS'][phase]
  with self.assertRaises(AssertionError):M['guard_plan'](phase,old['unit'],kit,old['invocation_id'],fit['minimum_free_bytes'])
  new=M['guard_plan'](phase,unit,kit,old['invocation_id'],fit['minimum_free_bytes'])
  self.assertEqual(new,dict(old,unit=unit,receipt_directory=str(kit/'guard')))
  # Only for this metadata comparison. The actual invocation and floor are supplied by PID 1 and a new locked fit.
  self.assertEqual(M['GUARD']['sha256'],'12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9')
 def test_guard_validation_precedes_real_sample_and_release(self):
  src=(HERE/'qualify.py').read_text()
  order=["M['fixture_unit'](phase,unit,HERE)","systemd(unit,settings(d)","M['guard_plan'](phase,unit,HERE,ready['invocation'],pricing['minimum_free_bytes'])","M['run'](*argv,'--validate-plan-only')","systemd(guard,","T['create'](","guard_cursor=closure(guard,guard_iid)","M['save'](HERE/'release.json'"]
  positions=[src.index(s) for s in order]
  self.assertEqual(positions,sorted(positions));self.assertNotIn('--root-capability-only',src)
  code=(HERE.parents[2]/'jetstreamer-utils/src/horizon_standalone_guard_bin.rs').read_text()
  self.assertIn('if plan.unit.starts_with("horizon-qualify-") {',code)
  self.assertIn('&& supported_unit(plan)',code)
  v4=HERE.with_name('epoch231_99958116_namespace_joint_v1014_e256')
  for n in set(P['MEMBERS'])-{'common.py','qualify.py','worker_exec_probe.py','guard_proof.py'}:
   self.assertEqual((v4/n).read_bytes(),(HERE/n).read_bytes(),n)
  self.assertNotIn('qa-foundation-231-99958116-worker-eof', (HERE/'worker_exec_probe.py').read_text())
  self.assertIn("M['fixture_unit'](phase,layout['unit'],kit)",(HERE/'prepare.py').read_text())
if __name__=='__main__':unittest.main()
