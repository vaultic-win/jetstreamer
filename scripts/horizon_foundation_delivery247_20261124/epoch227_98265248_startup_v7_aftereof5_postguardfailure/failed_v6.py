"""Preserve the actual V6 guard failure and its successful mount observation."""
from pathlib import Path
FAILURE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-v6-inert-startup-guard-failure-dec13-v1/failure.json',sha256='afe972c3c3f7200c7f589f3d4e7019dada3cea3442ffce5e38ae2f20e2bf5522')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v6')
FIXTURE=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-startup-fixture-v6')
UNIT='horizon-qualify-227-v1625-checkpoint-retained-98265248-v6.service'
GUARD='qa-227-checkpoint-98265248-retained-fixture-guard-v6.service'
IID='2fff00621b684c57b9dd5545663e2bc8'

def evidence(read):
 f=read(FAILURE)
 assert f['schema']=='foundation-epoch227-inert-guard-failure-v6'
 assert (f['unit'],f['invocation_id'],f['pid'],f['start_ticks'])==(UNIT,IID,2648433,29816439)
 assert f['reason']=='wrong split-storage producer unit' and f['failed_at']=='guard before release'
 assert f['physically_drained'] is f['guard_timer_drained'] is f['guard_timer_stopped_after_lease'] is True
 assert all(f[k] is False for k in ('guard_released','guard_sample_observed','worker_started','profile_accepted','production_admitted','publication_authorized'))
 assert f['guard_failed_invocation']=='2029bf05aa3045d283ec694d1a00de06' and f['guard_timer_invocation']=='cc295132604d4b539fcc8ed776a11fc9'
 assert f['controller_exit_status']==1 and 'scratch_bootstrap' in f['cleanup_issue']
 refs={Path(r['path']).name:r for r in f['evidence']};assert len(refs)==7
 assert refs['private-alias-observation.json']==dict(path=str(FIXTURE/'private-alias-observation.json'),sha256='6d00c90f9deaed67092bbead08e47320365fde0ff58e859d2d5fe3a5223dd775')
 docs={k:read(r) for k,r in refs.items()};alias=docs['private-alias.json'];observed=docs['private-alias-observation.json']
 assert alias['observation']==refs['private-alias-observation.json'] and alias['invocation']==IID and alias['unit']==UNIT
 assert alias['proof']['complete_mount_table']==observed['mount_table']
 rows=observed['mount_table'];scratch,=[r for r in rows if r['target'].endswith('/scratch') and r['source']=='foundation-227-v6-private-scratch']
 assert scratch==f['scratch'] and scratch['filesystem']=='tmpfs' and {'rw','nodev','nosuid'}<=set(scratch['flags']) and not {'ro','noexec'}&set(scratch['flags'])
 assert sum(r['device']==scratch['device'] for r in rows)==1
 index,=[r for r in rows if r['target'].endswith('/ledger/compact-indexes')]
 assert index==f['compact_indexes'] and {'ro','noexec'}<=set(index['flags'])
 gp=docs['guard-plan.json'];assert gp['unit']==UNIT and gp['invocation_id']==IID and gp['worker_root']==str(ROOT)
 assert docs['scratch-bootstrap-plan.json']['runner_plan']==refs['runner-plan.json'] and docs['scratch-bootstrap-plan.json']['unit']==UNIT
 assert len(f['drain'])==2 and f['drain'][0]['at']<f['drain'][1]['at']
 for d in f['drain']:
  assert set(d['units'])=={UNIT,GUARD,GUARD.removesuffix('.service')+'.timer','foundation227-inert-v6-after264-controller-v1046.scope'}
  assert d['units'][UNIT]['ActiveState']=='inactive'
  for unit,row in d['units'].items():
   assert row['Id']==unit and row['Job']=='' and row['ActiveState'] in ('inactive','failed')
   if 'ControlGroup' in row:assert row['ControlGroup']==''
   if 'MainPID' in row:assert row['MainPID']==row['ControlPID']=='0'
  assert d['units'][GUARD]['InvocationID']==f['guard_failed_invocation'] and d['units'][GUARD]['ExecMainStatus']=='1'
  assert d['units'][GUARD.removesuffix('.service')+'.timer']['ActiveState']=='inactive'
 for unit,iid in ((UNIT,IID),(GUARD,f['guard_failed_invocation'])):
  events=f['pid1'][unit]
  exits=[r for r in events if r.get('_PID')=='1' and r.get('EXIT_STATUS')=='1']
  assert len(exits)==1 and exits[0]['UNIT']==unit and exits[0]['INVOCATION_ID']==iid
  assert exits[0]['_BOOT_ID']==f['boot'].replace('-','') and exits[0]['__CURSOR'].startswith('s=')
 ready=read(f['ready_observed']);assert ready['producer_invocation_id']==IID and ready['unit']==UNIT and ready['main_pid']==2648433 and ready['main_pid_start_ticks']==29816439
 assert ready['worker_started'] is False and ready['runner_plan_sha256']==refs['runner-plan.json']['sha256']
 return dict(failure=FAILURE,layout=refs['fixture-layout.json'],observation=refs['private-alias-observation.json'],ready=f['ready_observed'],qualification_granted=False)

def retained_root(read,ref):
 e=evidence(read);layout=read(e['layout'])
 assert layout['root']==str(ROOT)
 # The retained directory must keep its original identity; no artifact is removed.
 expected=layout['alias_anchor']['backing_host']
 for name in ('','state','output'):
  st=(ROOT/name).stat();row=expected[name]
  assert (st.st_dev,st.st_ino)==(row['device'],row['inode'])
 return e
