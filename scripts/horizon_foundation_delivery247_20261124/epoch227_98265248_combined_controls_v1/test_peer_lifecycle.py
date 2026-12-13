"""Only in-memory future lifecycle models; actual approved baseline metadata is read."""
from pathlib import Path
from types import SimpleNamespace
import copy,json,runpy,unittest
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE.with_name('epoch227_98265248_joint_compilers_v7')/'test_peers.py'))
P=runpy.run_path(str(HERE/'peers.py'))
L=runpy.run_path(str(HERE.with_name('epoch227_98265248_production_v7_after266')/'launch.py'))
PRE=json.loads((HERE.with_name('epoch227_98265248_after256_peers_v1')/'predecessors.json').read_bytes())

def model(epoch,mode='verification-started'):
 base,record,read,ref,docs,refs=T['sample'](epoch);prior=PRE[epoch]
 preceding=read(prior['controls'])['scope_bindings'];scope=read(prior['scope'])
 base=dict(base,dispatch_scope=prior['scope'],dispatch_actor=scope['actor'])
 docs[refs['dispatch']['path']].update(scope=prior['scope'],actor=scope['actor'])
 docs[refs['admission']['path']]['joint_scope']=prior['scope']
 docs[refs['admission']['path']]['fit'].update(roster_release=preceding['roster_release'],verification_roster=preceding['native'],fleet=preceding['fleet'],worker_collector=scope['worker_collector'],memory_bytes=5<<30,evidence_bytes=64<<20,cpus=base['verifier_cpus'],siblings=[x+64 for x in base['verifier_cpus']])
 docs[refs['launch']['path']]['owner'].update(Id=base['worker'],ActiveState='active')
 bindings={r:dict(path='/model/new/'+r,sha256='a'*64) for r in ('native','collector','fleet','roster_release')}
 bindings['delivery256_controls']=prior['controls']
 record.update(schema='foundation-227-v7-after256-peer-disposition-v1',mode=mode,previous_installation=prior['receipt'],joint_scope=prior['scope'],qualified_controls=prior['controls'],accepted_controls={r:bindings[r] for r in ('native','collector','fleet')},native_release=bindings['roster_release'])
 rr=dict(path=str(P['disposition_path'](epoch,mode)),sha256='b'*64);docs[rr['path']]=record
 install=dict(path=str(Path(prior['root'])/'installation.json'),sha256=prior['members']['installation.json'])
 ir=read(install);links={str(Path('/run/systemd/system')/base['dispatcher']):ir['replacement_link'],str(Path('/run/systemd/system')/base['collection']):ir['collection_link']}
 proof=dict(controls=preceding,additive_references=dict(verified_installation=prior['receipt'],scope=prior['scope'],qualified_controls=prior['controls'],worker_scope=prior['worker_scope'],installation=install,**{r:preceding[r] for r in ('native','collector','fleet')}))
 calls=[]
 def evidence(h,digest):
  assert digest==prior['receipt']['sha256'];calls.append('historical');return proof
 old=dict(evidence=evidence,preceding=lambda h,links:calls.append('retained-links'),link_id=lambda p,target:links[str(p)],LINK=Path('/run/systemd/system')/base['dispatcher'],SYSTEM=Path('/run/systemd/system'),NEW=Path(prior['root']),OLD=Path(prior['worker_scope']['path']).parent,A=SimpleNamespace(DISPATCH=base['dispatcher'],COLLECTION=base['collection']))
 contract=dict(peer_baselines={epoch:base},overlay=dict(peer_predecessors={epoch:prior}))
 check=lambda:P['preceding_worker'](epoch,bindings,rr,contract,dict(OLD_GATE=old),read,ref)
 check.context=(contract,dict(OLD_GATE=old),read,ref)
 return check,base,record,docs,refs,bindings,links,rr,calls

class Tests(unittest.TestCase):
 def test_active_and_closed_peers_preserve_used_dispatcher(self):
  for e in ('212','266'):
   for mode in ('verification-started','verified-closed'):
    check,base,record,docs,refs,b,links,rr,calls=model(e,mode);row=check()
    self.assertEqual(row['mode'],mode);self.assertTrue(row['original_dispatch_retained'])
    self.assertEqual(row['accepted_controls'],record['accepted_controls']);self.assertEqual(calls,['historical','retained-links'])
    self.assertEqual(row['verifier_admission'],docs[refs['launch']['path']]['admission'])
 def test_old_new_controls_scope_and_envelope_mutations_refuse(self):
  for e in ('212','266'):
   for name,key,value in [('record','accepted_controls',{}),('record','native_release',{}),('record','previous_installation',{}),('record','joint_scope',{}),('record','qualified_controls',{}),('admission','joint_scope',{}),('fit','roster_release',{}),('fit','verification_roster',{}),('fit','fleet',{}),('fit','worker_collector',{}),('fit','memory_bytes',1),('fit','evidence_bytes',0),('fit','cpus',[1,2])]:
    check,base,record,docs,refs,b,links,rr,calls=model(e)
    target=record if name=='record' else docs[refs['admission']['path']]['fit'] if name=='fit' else docs[refs[name]['path']]
    target[key]=value
    with self.subTest(e=e,name=name,key=key),self.assertRaises((AssertionError,KeyError)):check()
 def test_terminal_only_and_foreign_link_or_path_refuse(self):
  for e in ('212','266'):
   for change in ('terminal','link','path','drain','strict'):
    check,base,record,docs,refs,b,links,rr,calls=model(e,'verified-closed' if change=='strict' else 'verification-started')
    if change=='terminal':docs[refs['launch']['path']]={}
    elif change=='link':links[str(Path('/run/systemd/system')/base['dispatcher'])]={}
    elif change=='path':rr['path']='/model/foreign.json'
    elif change=='drain':docs[refs['dispatcher_drain']['path']]['physically_drained']=False
    elif change=='strict':docs[refs['strict']['path']]['strict_overlap_accepted']=False
    with self.subTest(e=e,change=change),self.assertRaises((AssertionError,KeyError,FileNotFoundError)):check()
 def test_fresh_census_requires_exact_active_verifier(self):
  for e in ('212','266'):
   check,base,record,docs,refs,b,links,rr,calls=model(e);row=check()
   census=dict(owners={base['worker']:dict(systemd=copy.deepcopy(row['verifier_owner']),process_start_ticks=123)},verification_handoffs={base['worker']:row['verifier_admission']})
   self.assertEqual(L['peer_census_fields']({e:row},census),{e:row})
   for change in ('missing','invocation','pid','admission','dispatcher'):
    bad=copy.deepcopy(census)
    if change=='missing':bad['owners'].clear()
    elif change=='admission':bad['verification_handoffs'][base['worker']]={}
    elif change=='dispatcher':bad['owners'][base['dispatcher']]={}
    else:bad['owners'][base['worker']]['systemd']['InvocationID' if change=='invocation' else 'MainPID']='999'
    with self.subTest(e=e,change=change),self.assertRaises((AssertionError,KeyError)):L['peer_census_fields']({e:row},bad)
 def test_verified_drain_still_charges_exact_active_collector(self):
  for e in ('212','266'):
   check,base,record,docs,refs,b,links,rr,calls=model(e,'verified-closed');row=check()
   empty=dict(owners={},verification_handoffs={});self.assertEqual(L['peer_census_fields']({e:row},empty),{e:row})
   active=dict(owners={base['collection']:dict(systemd=dict(ActiveState='active'))},verification_handoffs={base['collection']:row['completion']})
   self.assertEqual(L['peer_census_fields']({e:row},active),{e:row})
   active['verification_handoffs'][base['collection']]={}
   with self.assertRaises(AssertionError):L['peer_census_fields']({e:row},active)
 def test_parent_capture_requires_actual_pid1_drain_and_returns_unwritten_records(self):
  capture=runpy.run_path(str(HERE/'capture_peer.py'))
  for e in ('212','266'):
   for mode in ('verification-started','verified-closed'):
    check,base,record,docs,refs,b,links,rr,calls=model(e,mode)
    contract,op,read,original_ref=check.context
    records={v['path']:v for v in refs.values()}
    def ref(path):return records[str(path)] if str(path) in records else original_ref(path)
    dispatch=docs[refs['dispatcher_drain']['path']]
    def manager(unit,keys):
     if unit==base['dispatcher']:return dispatch['manager']
     if mode=='verification-started':return docs[refs['launch']['path']]['owner']
     return dict(dispatch['manager'],Id=base['worker'],InvocationID='e'*32)
    def event(unit,iid,boot):
     return dispatch['pid1_success'] if unit==base['dispatcher'] else dict(dispatch['pid1_success'],UNIT=unit,INVOCATION_ID=iid,__CURSOR='s=worker',MESSAGE=unit+': Deactivated successfully.')
    kwargs=dict(manager=manager,absent=lambda unit,iid:dict(cgroup=True,invocation_processes=True),pid1=event,boot='b'*32)
    result=capture['prepare'](e,mode,b,contract,op,read,ref,**kwargs)
    self.assertFalse(result['written']);self.assertFalse(result['admission_issued']);self.assertEqual(len(result['records']),2)
    self.assertEqual(result['validated']['mode'],mode)
    bad=dict(kwargs,pid1=lambda *args:dict(dispatch['pid1_success'],_PID='55'))
    with self.assertRaises(AssertionError):capture['prepare'](e,mode,b,contract,op,read,ref,**bad)
    bad=dict(kwargs,absent=lambda *args:dict(cgroup=False,invocation_processes=True))
    with self.assertRaises(AssertionError):capture['prepare'](e,mode,b,contract,op,read,ref,**bad)
if __name__=='__main__':unittest.main()
