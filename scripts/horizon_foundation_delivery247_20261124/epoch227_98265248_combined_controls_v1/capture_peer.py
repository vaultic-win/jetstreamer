"""Parent-only read capture. Importing this source neither samples nor writes state.

The caller owns the campaign lock, qualified gate, actual persistence and fresh
native admission. This module does not replace or start any dispatcher.
"""
from pathlib import Path
import hashlib,json,os,re,subprocess
if 'P' not in globals():
 import runpy
 P=runpy.run_path(str(Path(__file__).with_name('peers.py')))
FIELDS=('Id','InvocationID','ActiveState','MainPID','ControlPID','ControlGroup','Job','Result','ExecMainStatus')

def encode(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def reference(path,value):return dict(path=str(path),sha256=hashlib.sha256(encode(value)).hexdigest())
def props(unit,fields):
 raw=subprocess.check_output(['/usr/bin/systemctl','show',unit,'--no-pager','--property='+','.join(fields)],timeout=20,text=True)
 values=dict(line.split('=',1) for line in raw.splitlines() if '=' in line)
 assert set(values)==set(fields)
 return values

def physical(unit,iid):
 assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
 cgroup=Path('/sys/fs/cgroup/system.slice')/unit
 assert not cgroup.exists()
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit():continue
  try:
   env=(proc/'environ').read_bytes().split(b'\0')
   group=(proc/'cgroup').read_text()
  except (FileNotFoundError,ProcessLookupError):continue
  # Permission denial or an unreadable process fails closed. No environment
  # values are retained in receipts or error messages.
  assert ('INVOCATION_ID='+iid).encode() not in env
  assert not any(line.split(':',2)[-1]=='/system.slice/'+unit or line.split(':',2)[-1].startswith('/system.slice/'+unit+'/') for line in group.splitlines())
 assert not cgroup.exists()
 return dict(cgroup=True,invocation_processes=True)

def journal_for_boot(unit,boot):
 # Filter only this unit and boot, never the expected invocation. Any successor refuses.
 argv=['/usr/bin/journalctl','--no-pager','--output=json','--lines=64','_PID=1','_UID=0','_BOOT_ID='+boot,'UNIT='+unit]
 rows=[json.loads(line) for line in subprocess.check_output(argv,timeout=20).splitlines() if line]
 assert 2<=len(rows)<=4
 return rows

def success(unit,iid,boot):
 rows=[json.loads(line) for line in subprocess.check_output(['/usr/bin/journalctl','--no-pager','--output=json','--lines=64','_PID=1','_UID=0','_BOOT_ID='+boot,'UNIT='+unit,'INVOCATION_ID='+iid],timeout=20).splitlines() if line]
 assert 0<len(rows)<64
 assert all(r['_PID']=='1' and r['_UID']=='0' and r['_BOOT_ID']==boot and r['UNIT']==unit and r.get('INVOCATION_ID',iid)==iid for r in rows)
 assert all(r.get('EXIT_STATUS') in (None,'0') and 'Failed with result' not in r.get('MESSAGE','') for r in rows)
 event,=[r for r in rows if r.get('MESSAGE')==unit+': Deactivated successfully.']
 assert event['INVOCATION_ID']==iid and event['__CURSOR'].startswith('s=')
 return event

def prepare(epoch,mode,bindings,contract,op,read,ref,*,manager=props,absent=physical,pid1=success,boot=None):
 """Return two metadata records after observing real closure; caller persists once."""
 assert epoch in ('212','266') and mode in ('verification-started','verified-closed')
 prior=contract['overlay']['peer_predecessors'][epoch];base=contract['peer_baselines'][epoch]
 state=Path(prior['worker_scope']['path']).parent
 launch_ref=ref(state/'launch.json');launch=read(launch_ref)
 admitted=read(launch['admission']);dispatch_ref=admitted['dispatch'];dispatch=read(dispatch_ref)
 iid=dispatch['owner']['InvocationID'];unit=base['dispatcher']
 assert dispatch['scope']==prior['scope'] and admitted['joint_scope']==prior['scope']
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','') if boot is None else boot
 assert re.fullmatch('[0-9a-f]{32}',boot) and int(boot,16)
 assert read(launch['terminal'])['boot_id']==boot
 before=manager(unit,FIELDS);event=pid1(unit,iid,boot);gone=absent(unit,iid)
 assert manager(unit,FIELDS)==before
 drain=dict(schema='foundation-227-v7-peer-dispatch-closure-v1',unit=unit,invocation_id=iid,dispatch=dispatch_ref,
  manager=before,physically_drained=True,physical_absence=gone,publication_authorized=False,boot_id=boot,pid1_success=event)
 if before['InvocationID']=='':
  rows=journal_for_boot(unit,boot)
  assert P['OLD']['archived_manager'](before,unit,iid,boot,event,rows)
  drain['boot_journal']=rows
 target=P['disposition_path'](epoch,mode);drain_path=target.with_name(f'epoch-{epoch}-dispatcher-{iid}-drain.json')
 dr=reference(drain_path,drain)
 record=dict(schema='foundation-227-v7-after256-peer-disposition-v1',epoch=int(epoch),mode=mode,publication_authorized=False,
  previous_installation=prior['receipt'],joint_scope=prior['scope'],registration=prior['registration'],worker_scope=prior['worker_scope'],
  qualified_controls=bindings['delivery256_controls'],accepted_controls={r:bindings[r] for r in ('native','collector','fleet')},native_release=bindings['roster_release'],
  launch=launch_ref,dispatcher_drain=dr)
 if mode=='verified-closed':
  record['verified_drain']=ref(state/'verified-drain.json')
  worker=manager(base['worker'],FIELDS);P['OLD']['inactive'](worker)
  assert worker['Id']==base['worker'] and worker['InvocationID'] in ('',launch['owner']['InvocationID'])
  assert worker['Result']=='success' and worker['ExecMainStatus']=='0'
  worker_iid=launch['owner']['InvocationID']
  closed_event=pid1(base['worker'],worker_iid,boot)
  if worker['InvocationID']=='':
   record['worker_boot_journal']=journal_for_boot(base['worker'],boot)
   assert P['OLD']['archived_manager'](worker,base['worker'],worker_iid,boot,closed_event,record['worker_boot_journal'])
   record['worker_manager']=worker
   assert manager(base['worker'],FIELDS)==worker
  assert closed_event['__CURSOR']==read(record['verified_drain'])['pid1_success_cursor']
  assert absent(base['worker'],worker_iid)==dict(cgroup=True,invocation_processes=True)
 else:
  assert manager(base['worker'],tuple(launch['owner']))==launch['owner']
 rr=reference(target,record);extra={dr['path']:drain,rr['path']:record}
 def read_capture(r):
  if r['path'] in extra:
   value=extra[r['path']];assert reference(r['path'],value)==r;return value
  return read(r)
 validated=P['preceding_worker'](epoch,bindings,rr,contract,op,read_capture,ref)
 assert manager(unit,FIELDS)==before and absent(unit,iid)==gone
 if 'boot_journal' in drain:assert journal_for_boot(unit,boot)==drain['boot_journal']
 if 'worker_boot_journal' in record:assert journal_for_boot(base['worker'],boot)==record['worker_boot_journal']
 return dict(schema='foundation-227-v7-peer-capture-v1',epoch=int(epoch),mode=mode,disposition=rr,
  records=[dict(reference=dr,value=drain),dict(reference=rr,value=record)],validated=validated,
  written=False,admission_issued=False,publication_authorized=False)
