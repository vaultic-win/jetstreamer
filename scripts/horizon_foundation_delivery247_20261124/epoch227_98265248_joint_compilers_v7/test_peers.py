"""Future evidence is synthesized in memory; no host state or receipt is created."""
from pathlib import Path
import copy,runpy,unittest
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'test_compiler_plan.py'));P=runpy.run_path(str(HERE/'prepare_contract.py'));M=runpy.run_path(str(HERE/'peers.py'))
def sample(epoch):
 base=P['peers'](T['K']['M'],T['read'])[epoch];docs={};count=0
 def add(path,value):
  nonlocal count
  count+=1;r=dict(path=str(path),sha256=format(count,'064x'));docs[r['path']]=value;return r
 def read(r):return docs[r['path']] if r['path'] in docs else T['read'](r)
 def ref(p):return base['actor'] if p==base['actor']['path'] else None
 state=Path(base['worker_scope']['path']).parent;reg=read(base['registration']);boot='b'*32;producer=base['producer'];iid='d'*32
 empty=dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='',Result='success',ExecMainStatus='0')
 manager=dict(empty,Id=producer,InvocationID=base['producer_invocation'])
 ex=add(state/'model-exit.json',dict(boot_id=boot,properties=manager))
 terminal=dict(schema=f"foundation-epoch{epoch}-{base['last']}-retained-disk-terminal-v1",epoch=int(epoch),unit=producer,
  profile=reg['profile'],state='checkpoint-verified',failure=None,producer_drained=True,guard_drained=True,publication_authorized=False,
  bootstrap_slot=base['bootstrap'],first_recorded_slot=base['first'],last_slot=base['last'],recorded_positions=base['counts'][0],
  invocation_id=base['producer_invocation'],launch=base['registration'],boot_id=boot,pid1_exit=ex,producer=manager,
  guard=dict(empty,Id=base['guard']+'.service'),timer=dict(Id=base['guard']+'.timer',ActiveState='inactive',Job='',InvocationID=''),
  private_output=dict(archive=dict(path='/model/archive',sha256='a'*64),manifest=dict(path='/model/manifest',sha256='c'*64)))
 tr=add(base['terminal_path'],terminal)
 closure=dict(terminal=tr,registration=base['registration'],watcher=base['watcher'],pid1_success={producer:'s=producer',base['watcher_unit']:'s=watcher'})
 dispatched=dict(owner=dict(InvocationID=iid),scope=base['dispatch_scope'],actor=base['dispatch_actor'],closure=closure,publication_authorized=False)
 dr=add(Path(base['dispatch_scope']['path']).with_name('dispatch-'+iid+'.json'),dispatched)
 admission=dict(terminal=tr,scope=base['worker_scope'],actor=base['actor'],verifier=base['reader'],closure=closure,dispatch=dr,fit=dict(margins=dict(disk=1,hard_ram=1,available_ram=1)),publication_authorized=False)
 if epoch=='212':admission['joint_scope']=base['dispatch_scope']
 ar=add(state/'admission.json',admission)
 launch=dict(admission=ar,terminal=tr,owner=dict(InvocationID='e'*32,MainPID='123',ControlGroup='/system.slice/'+base['worker'],MemorySwapMax='0',MemoryMax=str(5<<30),AllowedCPUs='-'.join(map(str,base['verifier_cpus']))))
 lr=add(state/'launch.json',launch)
 dd=add(state/'model-dispatch-drain.json',dict(schema='foundation-227-v7-peer-dispatch-closure-v1',unit=base['dispatcher'],invocation_id=iid,dispatch=dr,
  manager=dict(empty,Id=base['dispatcher'],InvocationID=iid),physically_drained=True,physical_absence=dict(cgroup=True,invocation_processes=True),publication_authorized=False,boot_id=boot,
  pid1_success=dict(_PID='1',_UID='0',UNIT=base['dispatcher'],INVOCATION_ID=iid,_BOOT_ID=boot,__CURSOR='s=dispatcher',MESSAGE=base['dispatcher']+': Deactivated successfully.')))
 record=dict(schema='foundation-227-v7-original-peer-disposition-v1',epoch=int(epoch),mode='verification-started',publication_authorized=False,registration=base['registration'],worker_scope=base['worker_scope'],launch=lr,dispatcher_drain=dd)
 full=dict(schema=f"foundation-epoch{epoch}-{base['last']}-independent-private-poh-v1",launch=lr,terminal=tr,reader=base['reader'],producer_invocation=base['producer_invocation'],verifier_invocation='e'*32,
  positions=base['counts'][0],blocks=base['counts'][1],skipped_slots=base['counts'][2],archive=terminal['private_output']['archive'],manifest=terminal['private_output']['manifest'],full_poh_verified=True,publication_authorized=False)
 fr=add(state/'poh-completion.json',full)
 strict=dict(schema=f"foundation-epoch{epoch}-{base['last']}-strict-retained-overlap-v1",epoch=int(epoch),successor=tr,successor_invocation=base['producer_invocation'],successor_archive=full['archive'],positions=base['counts'][3],strict_overlap_accepted=True,successor_full_poh=fr,publication_authorized=False)
 sr=add(state/'strict-overlap.json',strict)
 completion=dict(full,schema=f"foundation-epoch{epoch}-{base['last']}-independent-private-full-and-overlap-v1",full_poh=fr,strict_overlap=sr,strict_overlap_verified=True,overlap_positions=base['counts'][3])
 cr=add(state/'completion.json',completion)
 vr=add(state/'verified-drain.json',dict(completion=cr,launch=lr,verifier_invocation='e'*32,guarded_producer_closed=True,publication_authorized=False,pid1_success_cursor='s=worker'))
 record['verified_drain']=vr
 return base,record,read,ref,docs,dict(terminal=tr,admission=ar,launch=lr,dispatch=dr,dispatcher_drain=dd,full=fr,strict=sr,completion=cr,verified_drain=vr)
class Tests(unittest.TestCase):
 def test_original_verification_and_full_closure_models(self):
  for epoch in ('212','266'):
   base,r,read,ref,docs,refs=sample(epoch)
   self.assertEqual(M['original_started'](epoch,base,r,read,ref)[0]['mode'],'verification-started')
   self.assertEqual(M['closed'](epoch,base,r,read,ref)['mode'],'verified-closed')
   self.assertEqual(base['counts'][3],49616 if epoch=='212' else 33847)
 def test_worker_terminal_scope_and_dispatcher_mutations_rejected(self):
  mutations=[('terminal','invocation_id','f'*32),('terminal','failure','bad'),('terminal','producer_drained',False),('terminal','recorded_positions',1),
   ('admission','scope',{}),('admission','actor',{}),('dispatch','scope',{}),('dispatcher_drain','physically_drained',False),('dispatcher_drain','physical_absence',dict(cgroup=True,invocation_processes=False))]
  for epoch in ('212','266'):
   for name,key,value in mutations:
    base,r,read,ref,docs,refs=sample(epoch);docs[refs[name]['path']][key]=value
    with self.subTest(epoch=epoch,name=name,key=key),self.assertRaises((AssertionError,KeyError)):M['original_started'](epoch,base,r,read,ref)
   for name,key,value in [('launch','MemoryMax','1'),('launch','MemorySwapMax','1'),('dispatcher_drain','ExecMainStatus','1')]:
    base,r,read,ref,docs,refs=sample(epoch);docs[refs[name]['path']]['owner' if name=='launch' else 'manager'][key]=value
    with self.subTest(epoch=epoch,key=key),self.assertRaises(AssertionError):M['original_started'](epoch,base,r,read,ref)
 def test_full_strict_and_drain_must_match_original_worker(self):
  for epoch in ('212','266'):
   for name,key,value in [('completion','positions',1),('completion','reader',{}),('full','archive',{}),('strict','strict_overlap_accepted',False),('strict','successor_full_poh',{}),('strict','positions',1),('verified_drain','verifier_invocation','f'*32),('verified_drain','pid1_success_cursor','')]:
    base,r,read,ref,docs,refs=sample(epoch);docs[refs[name]['path']][key]=value
    with self.subTest(epoch=epoch,name=name,key=key),self.assertRaises((AssertionError,KeyError)):M['closed'](epoch,base,r,read,ref)
if __name__=='__main__':unittest.main()
