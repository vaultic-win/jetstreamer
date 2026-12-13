"""Bind the stopped EOF V4 attempt without granting worker or checkpoint credit."""
REFERENCE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v4-eof-transport-failure-dec13-v1/failure.json',sha256='3283ea1c0fcd565f71bc9933d8b25e8be5a98d6d7445d5cb81bbd348fd777956')
UNIT='horizon-qualify-227-98265248-retained-worker-eof-dec13-v4.service'
GUARD=UNIT.replace('.service','-guard.service')
def check(read):
 d=read(REFERENCE)
 assert d['schema']=='foundation-227-98265248-v4-eof-transport-failure-v1'
 assert d['unit']==UNIT and d['guard_unit']==GUARD
 assert d['invocation_id']=='1ff955b46b7f48b9b0a133b6f11c8e82' and d['guard_invocation_id']=='1253461989ef4e42b01853fe04d34dc4'
 assert d['failed_at']=='guard_proof.py:76' and d['caller']=='fixture_eof.py:258' and d['controller_exit_status']==1
 for k in ('physically_drained','producer_stopped_by_controller','ready_observed','guard_sample_observed'):assert d[k] is True
 for k in ('guard_released','worker_started','copied_worker_eof_qualified','production_admitted','publication_authorized'):assert d[k] is False
 assert len(d['drain'])==2 and d['drain'][0]['observed_ns']<d['drain'][1]['observed_ns']
 for row in d['drain']:
  for k in ('both_cgroups_absent','main_process_absent','release_absent','copy_directory_empty'):assert row[k] is True
  assert set(row['states'])=={UNIT,GUARD}
  for state in row['states'].values():
   assert state==dict(ActiveState='inactive',ControlGroup='',ControlPID='0',InvocationID='',Job='',LoadState='not-found',MainPID='0',SubState='dead')
 for unit,iid in ((UNIT,d['invocation_id']),(GUARD,d['guard_invocation_id'])):
  rows=d['pid1'][unit]
  assert all(r['_PID']=='1' and r['_UID']=='0' and r['UNIT']==unit and r['INVOCATION_ID']==iid and r['_BOOT_ID']==d['boot'].replace('-','') and r['__CURSOR'] for r in rows)
  assert sum(r['MESSAGE']==unit+': Deactivated successfully.' for r in rows)==1
 for name in ('ready','guard_sample'):
  assert d['copies'][name]['sha256']==d['evidence'][name]['sha256']
 ready=read(d['copies']['ready']);guard=read(d['copies']['guard_sample'])
 assert ready['invocation']==guard['producer_invocation_id']==d['invocation_id']
 assert ready['pid']==guard['producer']['pid']==d['pid']
 assert guard['guard_invocation_id']==d['guard_invocation_id'] and guard['producer_stop_enabled'] is True and guard['trip_reason'] is None
 return dict(receipt=REFERENCE,invocation=d['invocation_id'],checkpoint_credit=False,retirement_authorized=False)
