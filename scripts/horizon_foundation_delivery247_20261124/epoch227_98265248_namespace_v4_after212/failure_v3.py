"""Require the exact failed V3 attempt and physical drain; never grant checkpoint credit."""
from pathlib import Path
REFERENCE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v3-workerless-bootstrap-failure-dec13-v1/failure.json',sha256='3a66eeb3e514258357f92045d2133e03d3590057a0856bd652f0b3f6ab43fc1e')
def check(read):
 d=read(REFERENCE)
 assert d['schema']=='foundation-227-98265248-v3-workerless-bootstrap-failure-v1'
 assert d['invocation_id']=='11c383491f554eaabdc3c7c8a4331f8a'
 assert d['unit']=='horizon-qualify-227-98265248-retained-workerless-dec13-v3.service'
 assert d['failed_at']=='mount_namespace.py:157' and d['exit_status']==1
 assert d['physically_drained'] is d['baseline_rechecked'] is d['original_unchanged_by_alias_check'] is True
 assert all(d[k] is False for k in ('guard_released','ready_observed','worker_denial_qualified','production_admitted','publication_authorized'))
 assert len(d['drain'])==2
 for row in d['drain']:
  assert row['both_cgroups_absent'] is row['main_process_absent'] is True
  assert row['actor']['InvocationID']==d['invocation_id'] and row['actor']['ExecMainStatus']=='1'
  assert row['actor']['MainPID']==row['actor']['ControlPID']=='0' and row['actor']['ControlGroup']==row['actor']['Job']==''
  assert row['guard']['ActiveState']=='inactive' and row['guard']['LoadState']=='not-found' and row['guard']['MainPID']=='0'
 return dict(receipt=REFERENCE,invocation=d['invocation_id'],checkpoint_credit=False,retirement_authorized=False)
