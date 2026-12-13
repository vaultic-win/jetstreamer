"""Offline source and exact saved-incident tests; never inspect a live service."""
import ast,copy,hashlib,json,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'policy.py'))
def saved(reference):
 raw=Path(reference['path']).read_bytes()
 assert len(raw)<1<<20 and hashlib.sha256(raw).hexdigest()==reference['sha256']
 return json.loads(raw)
class Review(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.event=saved(P['INCIDENT']);cls.guards=saved(P['GUARDS'])
 def test_exact_incident_and_guard_join(self):
  units,timers=P['facts'](self.event,self.guards)
  self.assertEqual(len(timers),3);self.assertGreaterEqual(len(units),14)
  self.assertEqual(set(self.event['epochs']),{'212','227','229','231','253'})
 def test_every_failed_owner_and_guard_must_be_drained(self):
  for epoch in self.event['epochs']:
   for key,bad in [('MainPID','999'),('ControlPID','123'),('ControlGroup','/system.slice/alive.service'),('Job','pending'),('ActiveState','active'),('ExecMainStatus','0'),('Result','success'),('InvocationID','0'*32)]:
    changed=copy.deepcopy(self.event);changed['epochs'][epoch]['exit_properties'][key]=bad
    with self.assertRaises(AssertionError,msg=f'{epoch}/{key}'):P['facts'](changed,self.guards)
   changed=copy.deepcopy(self.event);changed['epochs'][epoch]['replacement_iid']=changed['epochs'][epoch]['original_iid']
   with self.assertRaises(AssertionError):P['facts'](changed,self.guards)
  for epoch in ('227','229','231'):
   changed=copy.deepcopy(self.event);changed['epochs'][epoch]['guard_exit']['MainPID']='1'
   with self.assertRaises(AssertionError):P['facts'](changed,self.guards)
   changed=copy.deepcopy(self.event);changed['epochs'][epoch]['timer_exit']['ActiveState']='active'
   with self.assertRaises(AssertionError):P['facts'](changed,self.guards)
 def test_incident_gives_no_completion_or_reclamation_credit(self):
  for key,value in [('all_interrupted_drained',False),('verification_accepted',True),('publication_authorized',True),('reclaimed_bytes',1),('boot_id','another')]:
   changed=copy.deepcopy(self.event);changed[key]=value
   with self.assertRaises(AssertionError):P['facts'](changed,self.guards)
  g=copy.deepcopy(self.guards);g['guards']['229']['registration']['sha256']='0'*64
  with self.assertRaises(AssertionError):P['facts'](self.event,g)
 def test_original_replay_and_verification_lifecycle_remains_byte_identical(self):
  old=ast.parse((HERE.parent/'launch.py').read_text());new=ast.parse((HERE/'launch.py').read_text())
  funcs=lambda tree:{n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
  a,b=funcs(old),funcs(new);self.assertEqual(set(a),set(b))
  for name in a:
   if name not in ('standing','match_live'):self.assertEqual(a[name],b[name],name)
  text=(HERE/'launch.py').read_text();self.assertIn(hashlib.sha256((HERE/'policy.py').read_bytes()).hexdigest(),text)
  self.assertIn('incident_recovery/launch.py',text)
  self.assertIn('postcut_incident',text)
 def test_old_report_or_active_failed_epoch_is_rejected(self):
  q={'observer':{'sha256':'1'},'fleet':{'sha256':'2'},'recorded_unix_seconds':1797144000}
  c={'observer':q['observer'],'fleet':q['fleet']};o={'recorded_at_utc':'2026-12-13T06:36:00Z'};f={'active':[]}
  P['report_postcut'](self.event,c,o,f,q)
  with self.assertRaises(AssertionError):P['report_postcut'](self.event,c,{'recorded_at_utc':'2026-12-13T06:23:00Z'},f,q)
  for epoch in (227,229,231,253):
   with self.assertRaises(AssertionError):P['report_postcut'](self.event,c,o,{'active':[{'epoch':epoch}]},q)
  with self.assertRaises(AssertionError):P['report_postcut'](self.event,dict(c,fleet={}),o,f,q)
 def test_source_only_additions_parse_without_operational_imports(self):
  for p in HERE.glob('*.py'):ast.parse(p.read_text(),str(p))
  for n in ('policy.py','launch.py','finish.py','prepare.py'):
   self.assertNotIn('reset-failed',(HERE/n).read_text())
   self.assertNotIn('systemctl restart',(HERE/n).read_text())
if __name__=='__main__':unittest.main(verbosity=2)
