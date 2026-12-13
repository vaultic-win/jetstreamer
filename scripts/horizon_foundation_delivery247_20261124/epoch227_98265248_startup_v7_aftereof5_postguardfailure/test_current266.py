"""Offline approved receipts and synthetic current-census negatives; no host operations."""
from pathlib import Path
import ast,copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'current266.py'))

def reader():
 seen={}
 def read(r):
  path=Path(r['path']);assert path.is_absolute() and path.suffix=='.json' and '..' not in path.parts
  assert path.stat().st_size<16<<20
  raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
  seen[str(path)]=r['sha256'];return json.loads(raw)
 return read,seen

def originals(read):
 cfg=read(read(M['HISTORY'])['configuration']);a=cfg['joint_91692166']['activation']
 refs=M['A']['arguments'](*[a[k]['sha256'] for k in M['A']['KEYS']])
 old=dict(schema='foundation-227-eof5-joint-controls-binding-v2',activation=refs,release=M['G']['PRIOR_RELEASE'])
 return old,cfg

def census(read):
 previous,cfg=originals(read);refs=previous['activation']
 live212=M['A']['launch'](refs,read,cfg['joint_91692166']['review']['212']['watcher'])
 live266=M['launch266'](read)
 c=dict(owners={},periodic_guards={},verification_handoffs={},
        active_hourly_266_registration=M['REG'],active_hourly_212_registration=live212['registration'],active_hourly_264_registration=None)
 def add(name,iid,pid,ticks,cpus,ram):
  c['owners'][name]=dict(process_start_ticks=ticks,memory_current_bytes=0,
   systemd=dict(Id=name,InvocationID=iid,MainPID=str(pid),ActiveState='active',ControlGroup='/system.slice/'+name,
                AllowedCPUs=cpus,MemoryMax=str(ram),MemorySwapMax='0'))
 for e,live,unit,watcher,guard,cpus,ram in [
  ('212',live212,M['A']['UNIT'],M['A']['TERMINAL'],M['A']['GUARD'],'20-23',144<<30),
  ('266',live266,M['UNIT'],M['WATCHER'],M['GUARD'],'56-61',224<<30)]:
  add(unit,live['invocation'],live['pid'],live['ticks'],cpus,ram)
  w=live['watcher_manager'];add(watcher,w['InvocationID'],w['MainPID'],1,w['AllowedCPUs'],2<<30)
  c['periodic_guards'][e]=dict(unit=guard+'.service',timer=guard+'.timer',timer_invocation_id=live['timer'],
   plan=live['guard'],retained_guard_sample=live['first_guard'],latest_guard_sample=live['first_guard'],
   producer=c['owners'][unit]['systemd'])
 return c,live212,live266

REPORT1046=M['V1046']
def report_arguments(read):
 doc=read(REPORT1046);cfg=read(doc['configuration']);obs=read(doc['observer']);old,_=originals(read);b=M['binding'](old)
 live212=M['A']['launch'](old['activation'],read,cfg['joint_91692166']['review']['212']['watcher'])
 args=[REPORT1046,b,read(M['QUAL'])['scope_bindings'],dict(proof=cfg['joint_115174703']['review']['proof']),
       live212,M['launch266'](read),M['peers'](read),read,M['Q']['timestamp'](obs['recorded_at_utc'])]
 return args,doc,cfg,obs

class Tests(unittest.TestCase):
 def setUp(self):self.read,self.seen=reader()
 def test_actual_new_receipts_and_history(self):
  peer=M['peers'](self.read);live=M['launch266'](self.read)
  self.assertEqual(peer['launch'],M['LAUNCH264']);self.assertFalse(peer['history']['verification_accepted'])
  self.assertEqual(live['registration'],M['REG']);self.assertGreaterEqual(len(self.seen),30)
 def test_binding_rejects_old_release_or_foreign_owner(self):
  old,_=originals(self.read);b=M['binding'](old);self.assertEqual(M['checked'](b),b)
  for key,value in [('release',M['G']['PRIOR_RELEASE']),('history',M['REG']),('watcher266',M['LAUNCH264']),('current',{})]:
   bad=copy.deepcopy(b);bad[key]=value
   with self.assertRaises((AssertionError,KeyError)):M['checked'](bad)
 def test_new_registration_mutations(self):
  base=self.read(M['REG'])
  for field,value in [('invocation_id','a'*32),('main_pid',1),('process_start_ticks',1),('terminal_slot',115167580),('profile',{}),('entry_replay_requested',False)]:
   bad=copy.deepcopy(base);bad[field]=value
   with self.subTest(field=field),self.assertRaises((AssertionError,KeyError)):
    M['launch266'](lambda r:bad if r==M['REG'] else self.read(r))
 def test_verifier_and_peer_mutations(self):
  base=self.read(M['LAUNCH264'])
  for field,value in [('InvocationID','a'*32),('MainPID','1'),('AllowedCPUs','38'),('MemoryMax','1'),('MemorySwapMax','1')]:
   bad=copy.deepcopy(base);bad['owner'][field]=value
   with self.subTest(field=field),self.assertRaises((AssertionError,KeyError)):
    M['peers'](lambda r:bad if r==M['LAUNCH264'] else self.read(r))
  for e in ('212','264'):
   ref=M['PEERS'][e];bad=self.read(ref);bad['switched']=False
   with self.assertRaises(AssertionError):M['peers'](lambda r:bad if r==ref else self.read(r))
 def test_genuine_verifier_handoff_is_admission_with_independent_launch(self):
  roster=self.read(dict(path='/var/lib/jetstreamer/horizon262-foundation-roster-227-98265248-retained-inert-1797165327762822932/roster.json',
    sha256='d9842132674dd2060600670f8e9e4b9b7cf431fcb63dace2c499fcd765cd226c'))
  _,a,b=census(self.read)
  with self.assertRaises(AssertionError):M['live_owners'](roster,a,b,self.read)
  self.assertEqual(roster['verification_handoffs'][M['H']['VERIFIER']],M['ADMISSION264'])
  self.assertEqual(self.read(M['LAUNCH264'])['admission'],M['ADMISSION264'])
  for bad in (M['LAUNCH264'], M['HISTORY'],dict(M['ADMISSION264'],sha256='0'*64)):
   other=copy.deepcopy(roster);other['verification_handoffs'][M['H']['VERIFIER']]=bad
   with self.assertRaises(AssertionError):M['live_owners'](other,a,b,self.read)
 def test_exact_full_owner_census_and_negatives(self):
  c,a,b=census(self.read);M['live_owners'](c,a,b,self.read)
  targets=[lambda x:x['owners'].update({M['H']['VERIFIER']:{}}),
   lambda x:x['owners'][M['UNIT']]['systemd'].update(MemoryMax='1'),
   lambda x:x['owners'][M['UNIT']]['systemd'].update(AllowedCPUs='38'),
   lambda x:x['owners'][M['UNIT']].update(process_start_ticks=1),
   lambda x:x['periodic_guards']['266'].update(timer_invocation_id='a'*32),
   lambda x:x['verification_handoffs'].update({M['H']['VERIFIER']:M['REG']}),
   lambda x:x.update(active_hourly_266_registration=M['HISTORY']),
   lambda x:x['owners'].update({M['H']['PRODUCER']:{}})]
  for mutate in targets:
   bad=copy.deepcopy(c);mutate(bad)
   with self.assertRaises((AssertionError,KeyError)):M['live_owners'](bad,a,b,self.read)
 def test_old_report_never_admits_current_generation(self):
  old,_=originals(self.read);b=M['binding'](old)
  with self.assertRaises(AssertionError):M['report_fields'](M['HISTORY'],b,{}, {},{},{},{},self.read,0)
 def test_actual_v1046_report_chain_and_archive(self):
  args,doc,cfg,obs=report_arguments(self.read);rv=M['report_fields'](*args)
  self.assertEqual(rv['version'],1046);self.assertEqual(rv['deadline'],'2026-12-13T13:19:34Z')
  self.assertEqual(rv['sampled_at_utc'],'2026-12-13T12:49:34Z');self.assertEqual(len(self.seen),104)
  b=args[1];pair=dict(rv,activation=b,report=REPORT1046,scope_bindings=args[2],proof=args[3]['proof'],
    roster=self.read(M['RELEASE'])['roster'],active212=args[4],active266=args[5],peer264=args[6],publication_authorized=False)
  self.assertEqual(M['archived'](pair,REPORT1046,b,self.read),b)
 def test_actual_v1048_delivery_child_transition_and_closed264(self):
  ref=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1048/completion.json',sha256='5203e88769cffecf9dbb94cb291181e9070bf5b66742d28978033c724a8947c0')
  doc=self.read(ref);cfg=self.read(doc['configuration']);obs=self.read(doc['observer']);old,_=originals(self.read);b=M['binding'](old)
  live=M['A']['launch'](old['activation'],self.read,cfg['joint_91692166']['review']['212']['watcher'])
  args=[ref,b,self.read(M['QUAL'])['scope_bindings'],dict(proof=cfg['joint_115174703']['review']['proof']),live,M['launch266'](self.read),M['peers'](self.read),self.read,M['Q']['timestamp'](obs['recorded_at_utc'])]
  result=M['report_fields'](*args)
  self.assertEqual((result['version'],result['sampled_at_utc'],result['deadline']),(1048,'2026-12-13T13:51:26Z','2026-12-13T14:21:26Z'))
  self.assertGreaterEqual(len(self.seen),110)
 def test_actual_report_foreign_controls_owner_and_deadline_rejected(self):
  args,doc,cfg,obs=report_arguments(self.read)
  for mutate in [lambda c:c['joint_115174703']['activation'].update(registration=M['HISTORY']),
                 lambda c:c.update(native_acceptance=M['G']['PRIOR_REF']),
                 lambda c:c['joint_115174703']['review']['264'].update(transition=M['PEERS']['212']),
                 lambda c:c['joint_115174703']['review']['266'].update(invocation='a'*32)]:
   bad=copy.deepcopy(cfg);mutate(bad);a=list(args);a[7]=lambda r:bad if r==doc['configuration'] else self.read(r)
   with self.assertRaises((AssertionError,KeyError)):M['report_fields'](*a)
  a=list(args);a[-1]=M['Q']['timestamp']('2026-12-13T13:19:34Z')
  with self.assertRaises(AssertionError):M['report_fields'](*a)
 def test_repaired_dispatch_drain_no_stale_invocation(self):
  def managers(unit,fields):
   if unit.endswith('.timer'):return dict(Id=unit,ActiveState='inactive',Job='')
   return dict(Id=unit,ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='',InvocationID='',Result='success',ExecMainStatus='0')
  M['drained264'](managers,lambda _:False)
  for key,value in [('InvocationID',M['H']['DISPATCH_IID']),('MainPID','3'),('ControlGroup','/system.slice/x'),('ActiveState','active')]:
   def bad(unit,fields):
    result=managers(unit,fields)
    if unit==M['H']['DISPATCH']:result[key]=value
    return result
   with self.assertRaises(AssertionError):M['drained264'](bad,lambda _:False)
  with self.assertRaises(AssertionError):M['drained264'](managers,lambda _:True)
 def test_full_and_strict_closure_cannot_be_erased_or_relabelled(self):
  self.assertEqual(M['verification264'](self.read),M['CLOSURE264'])
  for ref,key,value in [(M['VERIFY264'],'guarded_producer_closed',False),(M['COMPLETE264'],'strict_overlap_verified',False),(M['FULL264'],'positions',1),(M['STRICT264'],'raw_write_start',1),(M['RECONCILED264'],'collector_invocation','0'*32)]:
   original=self.read(ref);bad=copy.deepcopy(original);bad[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):M['verification264'](lambda r:bad if r==ref else self.read(r))
 def test_closed_helper_is_exact_shared_source(self):
  digest=hashlib.sha256((HERE/'current266.py').read_bytes()).hexdigest()
  self.assertEqual(digest,'9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b')
  self.assertEqual((HERE/'current266.py').read_bytes(),(HERE.with_name('epoch231_closed264_v1046')/'current266.py').read_bytes())
 def test_new_manifest_has_both_control_bindings(self):
  text=(HERE/'startup-controller.py').read_text()
  self.assertIn('"previous-controls-binding.json"',text)
  c=runpy.run_path(str(HERE/'contract.py'))
  self.assertIn('current266.py',c['ADMISSION_FILES']);self.assertIn('current266_gate.py',c['ADMISSION_FILES'])
 def test_pricing_and_fitter_bytes_unchanged(self):
  old=HERE.with_name('epoch227_98265248_startup_v4_aftereof5_v2')
  for name in ('pricing.py','fit.py'):
   self.assertEqual((HERE/name).read_bytes(),(old/name).read_bytes())
  gate=HERE.parents[0]/'epoch266_115174703_peer_dispatch_v1/source_gate.py'
  self.assertEqual(hashlib.sha256((HERE/'current266_gate.py').read_bytes()).hexdigest(),'8c951da7631e1a5cc3f5ee06af63ddf4c68df8eb62a6cffe5ca037d73a94ea35')
 def test_deadline_still_covers_full_fixture_and_headroom(self):
  cap=runpy.run_path(str(HERE/'capacity.py'));end=M['Q']['timestamp']('2026-12-13T13:00:00Z')
  self.assertEqual(cap['deadline']('2026-12-13T13:00:00Z',end-211,120),end)
  for now in (end-210,end-1,end,end-1801):
   with self.assertRaises(AssertionError):cap['deadline']('2026-12-13T13:00:00Z',now,120)
if __name__=='__main__':unittest.main()
