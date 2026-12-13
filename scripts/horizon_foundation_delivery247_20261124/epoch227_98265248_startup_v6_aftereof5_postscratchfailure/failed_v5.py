"""Authenticate the retained pre-guard V5 scratch refusal; no qualification credit."""
from pathlib import Path
import hashlib,os,stat
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v5-inert-startup-alias-failure-dec13-v1')
FAILURE=dict(path=str(A/'failure.json'),sha256='16aacafcde3501d6b81f1b42bff91fa54bd65982a46b63a253835b96fd3ee957')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v5')
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v5.service'
GUARD='qa-227-checkpoint-98265248-retained-fixture-guard-v5'
IID='d349f30d3d8b41a7bd090b62ad585620'
PINS=dict(admission='09d0d8e6b7ba002650502a2c42ff084df9f75a729ffed4e405d4fdf42d62fe4a',
 layout='f4c4b2bc670a8fde9913eb9670c43e6ea1f007738d953144ef619d868143c2d1',
 plan='0923ffcd43a464ff33c87d42a3ea0dfe57c8c1be52b764e57ec0ac3ac0b5fe4f',
 ready='3990d0d065a4df5745aca741388b9618fdceee392f00fbe9cf0744b72523c176')

def ready_evidence(records,copies,read):
 """Use the root-sealed copy, checking the original UID 1000 receipt byte for byte."""
 seal={'path':str(A/'ready.json'),'sha256':PINS['ready']}
 original={'path':str(ROOT/'receipts/startup-ready.json'),'sha256':PINS['ready']}
 assert copies['ready']==seal and records['ready']==original
 ready=read(seal)
 def content(r,identity):
  p=Path(r['path'])
  def fields(m):return (m.st_dev,m.st_ino,m.st_uid,m.st_gid,m.st_size,m.st_nlink,m.st_mode,m.st_ctime_ns,m.st_mtime_ns)
  assert p.resolve(strict=True)==p and fields(p.lstat())==identity
  with os.fdopen(os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW),'rb') as stream:
   assert fields(os.fstat(stream.fileno()))==identity
   b=stream.read(identity[4]+1)
   assert fields(os.fstat(stream.fileno()))==fields(p.lstat())==identity
  assert len(b)==identity[4] and hashlib.sha256(b).hexdigest()==PINS['ready']
  return b
 assert content(original,(66305,110641089,1000,1000,685,1,0o100400,1797165723434643808,1797165723434643808))==content(
  seal,(66305,11112130,0,0,685,1,0o100400,1797165872170154723,1797165872170154723))
 return ready

def evidence(read):
 f=read(FAILURE)
 assert f['schema']=='foundation-227-98265248-v5-inert-startup-alias-failure-v1'
 assert f['boot']=='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
 assert (f['unit'],f['invocation_id'],f['pid'],f['start_ticks'])==(UNIT,IID,2589354,29633750)
 assert f['failed_at']=='alias_v5.py:80' and f['caller']=='startup-controller.py:240'
 assert f['controller_exit_status']==1 and f['physically_drained'] is True and f['ready_observed'] is True
 assert all(f[k] is False for k in ('worker_started','guard_released','guard_sample_observed','production_admitted','profile_accepted','publication_authorized'))
 assert f['guard_unit']==GUARD+'.service' and f['producer_stopped_by_controller'] is True
 records=f['evidence'];assert all(records[k]['sha256']==sha for k,sha in PINS.items())
 admission,layout,plan=(read(records[k]) for k in ('admission','layout','plan'))
 ready=ready_evidence(records,f['copies'],read)
 assert records['ready']['path']==str(ROOT/'receipts/startup-ready.json')
 assert read(f['copies']['ready'])==ready and f['copies']['ready']['sha256']==records['ready']['sha256']
 assert ready['unit']==plan['unit']==UNIT and ready['producer_invocation_id']==IID
 assert ready['main_pid']==2589354 and ready['main_pid_start_ticks']==29633750
 assert ready['runner_plan_sha256']==records['plan']['sha256'] and ready['worker_started'] is False
 assert layout['root']==str(ROOT) and layout['alias_anchor']['backing']==str(ROOT)
 assert layout['visible_root']==plan['run_root']==str(ROOT.with_name('qualification-227-v1625-retained-98265248-v1'))
 observation=read(records['observation'])
 assert records['observation']==dict(path='/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v5/private-alias-observation.json',sha256='0d3eea3668f0df2b4d231785b15689b10e7e9b0fb2eb359fafc87c71aca09e27')
 assert observation['producer_pid']==f['pid']==ready['main_pid']
 assert observation['mount_namespace']['inode']==ready['mount_namespace_inode']==4026535171
 assert observation['anchor']==layout['alias_anchor'] and observation['declared_inputs']==layout['inputs']
 table=observation['mount_table'];visible=ROOT.with_name('qualification-227-v1625-retained-98265248-v1')
 scratch,=[row for row in table if row['target']==str(visible/'scratch')]
 indexes,=[row for row in table if row['target']==str(visible/'ledger/compact-indexes')]
 assert scratch==f['scratch'] and indexes==f['compact_indexes']
 assert scratch['mount_id']==542 and scratch['filesystem']=='ext4' and scratch['root']==str(ROOT/'scratch')
 assert scratch['flags']==['rw','nosuid','relatime']
 assert indexes['mount_id']==537 and indexes['flags']==['ro','nosuid','relatime']
 for row in layout['inputs']:
  mounted,=[r for r in table if r['target']==row['target']]
  assert {'ro','noexec'}<=set(mounted['flags']) and 'rw' not in mounted['flags']
 assert admission['admission_issued'] is True and admission['replay_admitted'] is admission['publication_authorized'] is False
 assert len(f['drain'])==2 and f['drain'][0]['observed_ns']<f['drain'][1]['observed_ns']
 for d in f['drain']:
  assert all(d[k] is True for k in ('all_cgroups_absent','main_process_absent','output_empty','release_absent','scratch_empty'))
  assert set(d['states'])=={UNIT,GUARD+'.service',GUARD+'.timer'}
  for unit,row in d['states'].items():
   assert row['ActiveState']=='inactive' and row['Job']=='' and row['InvocationID']==''
   if unit.endswith('.service'):
    assert row['MainPID']==row['ControlPID']=='0' and row['ControlGroup']==''
 event,=[e for e in f['pid1'][UNIT] if e['MESSAGE_ID']=='9d1aaa27d60140bd96365438aad20286']
 assert event['_PID']=='1' and event['_UID']=='0' and event['UNIT']==UNIT and event['INVOCATION_ID']==IID
 assert event['_BOOT_ID']==f['boot'].replace('-','') and event['__REALTIME_TIMESTAMP']=='1797165723482511'
 return dict(failure=FAILURE,ready=records['ready'],layout=records['layout'],pid1_stop=event['__CURSOR'],
             worker_started=False,qualification_accepted=False,publication_authorized=False)


def retained_root(read,reference):
 """Parent-only metadata/content check of the exact already drained failed root."""
 proof=evidence(read);f=read(FAILURE);layout=read(f['evidence']['layout'])
 def identity(path,stable=True):
  m=path.lstat();assert path.resolve()==path
  out=[m.st_dev,m.st_ino,m.st_mode,m.st_uid,m.st_gid]
  if stable:out.extend((m.st_size,m.st_mtime_ns,m.st_ctime_ns))
  return out
 assert identity(ROOT,False)==layout['root_identity']
 assert {p.name for p in ROOT.iterdir()}=={'state','ledger','scratch','output','receipts'}
 assert all((ROOT/p).is_dir() and not (ROOT/p).is_symlink() for p in ('state','ledger','scratch','output','receipts'))
 assert not list((ROOT/'output').iterdir()) and not list((ROOT/'scratch').iterdir())
 state=ROOT/'state'
 assert {str(p.relative_to(ROOT)):identity(p) for p in (state,*sorted(state.rglob('*')))}==layout['preserved_state']
 assert {p.name for p in (ROOT/'receipts').iterdir()}=={'startup-ready.json'}
 assert reference(ROOT/'receipts/startup-ready.json')==f['evidence']['ready']
 assert ready_evidence(f['evidence'],f['copies'],read)==read(f['copies']['ready'])
 expected={ROOT/'ledger/historical-worker'}
 for row in layout['inputs']:
  target=Path(row['target'])
  if row['source']!=row['target']:
   assert target.is_relative_to(layout['visible_root']+'/ledger')
   target=ROOT/target.relative_to(layout['visible_root']);expected.add(target)
   m=target.lstat();assert stat.S_ISREG(m.st_mode) and m.st_nlink==1 and m.st_uid==0 and m.st_size==0
 assert all(not p.is_symlink() for p in (ROOT/'ledger').rglob('*'))
 assert {p for p in (ROOT/'ledger').rglob('*') if not p.is_dir()}==expected
 worker=ROOT/'ledger/historical-worker'
 assert reference(worker)['sha256']=='f19e100f406dfa3a0b03bb0c0b8b01c46ba9a71fc94c552818e0fb8305b24df9'
 assert stat.S_ISREG(worker.lstat().st_mode) and worker.lstat().st_nlink==1
 assert all(not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/u) for u in (UNIT,GUARD+'.service'))
 return proof
