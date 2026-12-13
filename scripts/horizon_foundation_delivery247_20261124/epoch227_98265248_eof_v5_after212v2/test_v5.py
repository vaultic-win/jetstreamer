"""Source-only tests: no services, payloads, census, locks or network."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'common.py'));S=runpy.run_path(str(HERE/'selection.py'));F=runpy.run_path(str(HERE/'fixture_eof.py'))
class Tests(unittest.TestCase):
 def test_all_actual_paths(self):
  for key in ('CODE','KIT','RUN','UNIT'):self.assertEqual(F[key],R[key])
  self.assertEqual(S['C']['KIT'],R['NEG']);self.assertEqual(S['C']['EOF'],R['KIT']);self.assertEqual(S['C']['RUN'],R['RUN']);self.assertEqual(S['C']['PROBE'],R['UNIT'])
  self.assertEqual((F['CPU'],F['GUARD_CPU']),(38,41));self.assertEqual(S['C']['PLACEMENT'],{38,39,40,41})
  self.assertNotEqual(R['CODE'],R['KIT']);self.assertNotEqual(R['KIT'],R['NEG'])
  for name in R['FILES']:
   self.assertTrue((HERE/name).is_file())
   if name.endswith('.py'):ast.parse((HERE/name).read_bytes(),filename=name)
  for name in ('fixture_eof.py','worker_exec_probe.py','guard_proof.py'):
   text=(HERE/name).read_text()
   self.assertNotIn('worker-eof-dec13-v1',text);self.assertNotIn('worker-eof-dec13-v4',text)
   self.assertNotIn('retained-98265248-v4-worker-eof',text)
 def test_real_failed_attempt(self):
  self.assertFalse(R['failed']()['checkpoint_credit'])
  check=runpy.run_path(str(HERE/'failure_v4.py'))['check'];base=R['read'](check.__globals__['REFERENCE'])
  for field in ('guard_released','worker_started','copied_worker_eof_qualified','publication_authorized'):
   bad=copy.deepcopy(base);bad[field]=True
   with self.subTest(field=field),self.assertRaises(AssertionError):check(lambda r:bad if r==check.__globals__['REFERENCE'] else R['read'](r))
 def transport(self):
  g=runpy.run_path(str(HERE/'guard_proof.py'));v=R['read'](runpy.run_path(str(HERE/'failure_v4.py'))['REFERENCE'])
  sample=copy.deepcopy(R['read'](v['copies']['guard_sample']));ready=copy.deepcopy(R['read'](v['copies']['ready']))
  sample['producer']['cgroup']='/system.slice/'+R['UNIT'];sample['plan']=str(R['KIT']/'guard-plan.json')
  plan=dict(path=sample['plan'],sha256=sample['plan_sha256']);guard=dict(path='/test/guard',sha256=sample['guard_sha256'])
  raw=json.dumps(sample).encode();h=hashlib.sha256(raw).hexdigest();original=R['KIT']/'guard'/('sample-'+sample['guard_invocation_id']+'.json');dest=R['KIT']/'guard-proof-readable/sample.json'
  meta=dict(device=1,inode=10,size=len(raw),mtime_ns=1,ctime_ns=1,uid=0,gid=0,mode=0o600)
  data=dict(original=dict(path=str(original),sha256=h),original_before_freeze=meta,original_identity=meta|dict(mode=0o400,ctime_ns=2),readable=dict(path=str(dest),sha256=h),readable_identity=meta|dict(inode=11,gid=1000,mode=0o440))
  calls=[]
  def copied(a,b):self.assertEqual((a,b),(original,dest));calls.append((a,b));return copy.deepcopy(data)
  gl=g['create'].__globals__;gl['stable_bytes']=lambda p:(raw,meta);gl['copy_bytes']=copied
  proof=g['create'](original,R['KIT'],ready,ready['scope_sha256'],R['UNIT'],plan,guard)
  self.assertEqual(len(calls),1)
  return g,proof,ready,plan,guard,raw,data
 def test_actual_create_readable_recheck_transport(self):
  g,p,ready,plan,guard,raw,data=self.transport()
  gl=g['readable'].__globals__;gl['directory']=lambda *args:None
  gl['stable_bytes']=lambda p:(raw,data['readable_identity'] if str(p)==data['readable']['path'] else data['original_identity'])
  self.assertTrue(g['recheck'](p,R['KIT'],ready,ready['scope_sha256'],R['UNIT'],plan,guard))
 def test_transport_rejects_each_foreign_attempt(self):
  g,p,ready,plan,guard,raw,data=self.transport()
  for version in (1,2,3,4,6):
   kit=Path(str(R['KIT']).replace('-v5','-v'+str(version)))
   with self.subTest(version=version),self.assertRaises(AssertionError):g['validate_transport'](p,kit,ready,ready['scope_sha256'])
  for key in ('scope_sha256','producer_invocation','producer_pid'):
   bad=copy.deepcopy(p);bad[key]=None
   with self.subTest(key=key),self.assertRaises(AssertionError):g['validate_transport'](bad,R['KIT'],ready,ready['scope_sha256'])
  with self.assertRaises(AssertionError):g['validate_sample'](json.loads(raw),ready,R['UNIT'].replace('-v5','-v4'),plan,guard)
 def test_exact_eof_profile_and_probe(self):
  scope=json.loads((HERE/'prospective-inputs.json').read_bytes());m=runpy.run_path(str(HERE/'mount_namespace.py'))
  failure=R['read'](runpy.run_path(str(HERE/'failure_v4.py'))['REFERENCE']);prior=R['read'](failure['evidence']['scope'])['profile']
  rows={r['path']:r for r in [*prior['readonly_bindings'],prior['worker_binding']]}
  def meta(p):return {k:rows[p][k] for k in m['FIELD_NAMES']}
  selected=dict(worker_acceptance=scope['source']['worker_acceptance'],parent_drain=scope['source']['parent_verified_drain'])
  helper=dict(path=str(R['CODE']/'worker_exec_probe.py'),sha256=R['sha']((HERE/'worker_exec_probe.py').read_bytes()))
  profile=S['eof_profile'](scope,selected,m,meta,helper)
  probe=runpy.run_path(str(HERE/'worker_exec_probe.py'));self.assertEqual(probe['WORKER_BYTES'],scope['resources']['worker_copy_bytes']);self.assertEqual(probe['WORKER_LEDGER'],scope['source']['worker_ledger'])
  probe['policy'](profile)
  for key in ('unit','run_root'):
   bad=copy.deepcopy(profile);bad[key]=bad[key].replace('-v5','-v4')
   with self.subTest(key=key),self.assertRaises(AssertionError):probe['policy'](bad)
 def test_new_retry_is_mandatory_before_old_fit(self):
  select=S['selection'];g=select.__globals__;saved=g['R'];calls=[]
  def reject(*a):calls.append('new-source');raise AssertionError('unsealed retry')
  g['R']=dict(saved,publication=reject)
  try:
   with self.assertRaises(AssertionError):select('a'*64,{},90)
   self.assertEqual(calls,['new-source'])
  finally:g['R']=saved
 def test_startup_preserves_v4_guard_roots(self):
  p=HERE.parent/'epoch227_98265248_startup_v4_aftereof5_v2';c=runpy.run_path(str(p/'contract.py'))
  self.assertEqual(str(c['TOOLS']),'/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v4-eof5-after212v2')
  self.assertEqual(c['UNIT'],'horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service')
  self.assertEqual(c['ROOT'],S['C']['HOST']);self.assertEqual(c['VISIBLE'],S['C']['ROOT'])
  self.assertEqual(c['FIXTURE'],Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v4'))
  self.assertEqual(c['C']['EOF'],R['KIT'])
  self.assertIn('retained_eof_failure',(p/'contract.py').read_text())
  self.assertEqual(runpy.run_path(str(p/'predecessor.py'))['pin']('/a','1'*64),dict(path='/a',sha256='1'*64))
if __name__=='__main__':unittest.main()
