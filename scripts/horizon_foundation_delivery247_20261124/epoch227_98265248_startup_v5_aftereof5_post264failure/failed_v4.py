"""Authenticate the retained pre-guard V4 refusal; no qualification credit."""
from pathlib import Path
import hashlib,os,stat
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v4-inert-startup-alias-failure-dec13-v1')
FAILURE=dict(path=str(A/'failure.json'),sha256='d102503f63aa7fcd9751d91c34373df80f53f5872979c08cc1da023c716369d7')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v4')
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v4.service'
GUARD='qa-227-checkpoint-98265248-retained-fixture-guard-v4'
IID='2b92ee82137d4d9ba4501acabdcf7e7d'
PINS=dict(admission='94b5f6bbb799b9ef1902488794c9e120b7eb5719418e30b90926e30c78267d0f',
 layout='0c65e76233efe73c69f8a3189f8606e4add31d6eec79a12ae7884e3c97389d96',
 plan='11c86427e310b305369b4ba31bdf2516119a57302182cd10e506f1c8f006dae7',
 ready='3c74479d53cd0dba720cb46d787fb8430612b48584b0627762c7f60a48069f33')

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
 assert content(original,(66305,100376865,1000,1000,685,1,0o100400,1797162978843132931,1797162978843132931))==content(
  seal,(66305,105642456,0,0,685,1,0o100400,1797163129194382433,1797163129194382433))
 return ready

def evidence(read):
 f=read(FAILURE)
 assert f['schema']=='foundation-227-98265248-v4-inert-startup-alias-failure-v1'
 assert f['boot']=='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
 assert (f['unit'],f['invocation_id'],f['pid'],f['start_ticks'])==(UNIT,IID,2381673,29359291)
 assert f['failed_at']=='alias.py:173' and f['caller']=='startup-controller.py:239'
 assert f['controller_exit_status']==1 and f['physically_drained'] is True and f['ready_observed'] is True
 assert all(f[k] is False for k in ('worker_started','guard_released','guard_sample_observed','production_admitted','profile_accepted','publication_authorized'))
 assert f['guard_unit']==GUARD+'.service' and f['producer_stopped_by_controller'] is True
 records=f['evidence'];assert all(records[k]['sha256']==sha for k,sha in PINS.items())
 admission,layout,plan=(read(records[k]) for k in ('admission','layout','plan'))
 ready=ready_evidence(records,f['copies'],read)
 assert records['ready']['path']==str(ROOT/'receipts/startup-ready.json')
 assert read(f['copies']['ready'])==ready and f['copies']['ready']['sha256']==records['ready']['sha256']
 assert ready['unit']==plan['unit']==UNIT and ready['producer_invocation_id']==IID
 assert ready['main_pid']==2381673 and ready['main_pid_start_ticks']==29359291
 assert ready['runner_plan_sha256']==records['plan']['sha256'] and ready['worker_started'] is False
 assert layout['root']==str(ROOT) and layout['alias_anchor']['backing']==str(ROOT)
 assert layout['visible_root']==plan['run_root']==str(ROOT.with_name('qualification-227-v1625-retained-98265248-v1'))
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
 assert event['_BOOT_ID']==f['boot'].replace('-','') and event['__REALTIME_TIMESTAMP']=='1797162978896862'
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
