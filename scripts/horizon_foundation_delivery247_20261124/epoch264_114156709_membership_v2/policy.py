"""Exact failed-peer absence after the 06:30:16 restart, without completion credit."""
from datetime import datetime
from pathlib import Path
import hashlib,json,re,runpy
V=Path('/var/lib/jetstreamer')
STATE=V/'horizon264-114156709-retained-disk-v1'
KIT=V/'horizon264-114156709-membership-incident-recovery-dec13-v2'
INCIDENT={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/incident-063016-v1034-dec13-v1/incident.json','sha256':'1cc08ae9f5f302c5aa4f695cb37a2f4acf7c1efe3f09b7f82992e9d2fe739872'}
GUARDS={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/incident-063016-v1034-dec13-v1/orphan-guards-drain.json','sha256':'63c6c51c787aa9f6da5bb13c40f38faa4f0313c9391ac92636a83e8fe6154284'}
BOOT='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
FAILED_EPOCHS={'212','227','229','231','253'}
EXTRA={
 'foundation-227-98265248-private-overlap-dispatch-v1.service',
 'qa-foundation-227-98265248-private-verification-v1.service',
 'qa-foundation-227-98265248-private-overlap-v1.service',
 'foundation-227-98265248-private-verification-collect-v1.service',
 'foundation-227-98265248-private-overlap-collect-v1.service',
 'qa-foundation-229-99001853-retained-private-verification-v1.service',
 'foundation-229-99001853-retained-verification-collect-v1.service',
 'foundation-229-99001853-retained-strict-prefix-v1.service',
 'qa-foundation-231-99958116-retained-private-verification-v1.service',
 'foundation-231-99958116-retained-verification-collect-v1.service',
}
KEYS='Id,ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID'

def drained(row):
 assert row['ActiveState'] in ('inactive','failed')
 assert [row[k] for k in ('MainPID','ControlPID','ControlGroup','Job')]==['0','0','','']

def facts(event,guards):
 assert event['schema']=='foundation-unattended-restart-20261213-v1' and event['boot_id']==BOOT
 assert event['all_interrupted_drained'] is True and event['verification_accepted'] is False
 assert event['publication_authorized'] is False and event['reclaimed_bytes']==0
 assert set(event['epochs'])==FAILED_EPOCHS and event['guard_drain']==GUARDS
 assert guards['boot_id']==BOOT and guards['production_authorized'] is False
 assert set(guards['guards'])=={'229','231'}
 units={};timers={}
 for epoch,row in event['epochs'].items():
  assert row['epoch']==int(epoch) and row['physically_drained'] is True and row['publication_authorized'] is False
  assert row['original_iid']!=row['replacement_iid'] and all(re.fullmatch('[0-9a-f]{32}',row[k]) for k in ('original_iid','replacement_iid'))
  assert row['exit_properties']['Id']==row['unit'] and row['exit_properties']['InvocationID']==row['replacement_iid']
  assert row['exit_properties']['ExecMainStatus']=='1' and row['exit_properties']['Result']=='exit-code'
  assert row['original_stop'] and row['replacement_exit'];drained(row['exit_properties'])
  units[row['unit']]=row['exit_properties']
  if epoch in ('227','229','231'):
   assert row['guard_drained'] is True;drained(row['guard_exit'])
   units[row['guard_exit']['Id']]=row['guard_exit']
   timer=row['timer_exit'];assert timer['ActiveState']=='inactive' and timer['Job']=='';timers[timer['Id']]=timer
   dispatch=row['dispatch'];drained(dispatch['exit_properties'])
   assert dispatch['unit']==dispatch['exit_properties']['Id'] and dispatch['invocation_id']==dispatch['exit_properties']['InvocationID']
   assert dispatch['exit_properties']['ExecMainStatus']=='1' and dispatch['journal']
   units[dispatch['unit']]=dispatch['exit_properties']
  if epoch in ('229','231'):
   w=row['watcher'];drained(w['exit_properties'])
   assert w['physically_drained'] is True and w['original_iid']!=w['replacement_iid']
   assert w['exit_properties']['InvocationID']==w['replacement_iid'] and w['unit']==w['exit_properties']['Id']
   units[w['unit']]=w['exit_properties']
   g=guards['guards'][epoch]
   assert g['registration']==row['registration'] and g['producer']==row['exit_properties']
   assert g['guard_after']==row['guard_exit'] and g['timer_after']['ActiveState']=='inactive'
  if epoch=='227':
   ctl=row['controller']['exit_properties'];drained(ctl);units[ctl['Id']]=ctl
 return units,timers

def history(ops):
 read,ref=ops['bound'],ops['reference']
 assert ref(INCIDENT['path'])==INCIDENT and ref(GUARDS['path'])==GUARDS
 event=read(INCIDENT);guards=read(GUARDS);facts(event,guards)
 # Bind current immutable original metadata, but never use failed partials as output.
 for row in event['epochs'].values():assert ref(row['registration']['path'])==row['registration']
 return event

def absent(ops,event):
 units,timers=facts(event,ops['bound'](GUARDS));observed={}
 for name in sorted(set(units)|EXTRA):
  row=ops['props'](name,KEYS);assert row['Id']==name;drained(row)
  if name in units:assert row['InvocationID'] in ('',units[name]['InvocationID'])
  assert not (Path('/sys/fs/cgroup/system.slice')/name).exists()
  observed[name]=row
 for name in timers:
  row=ops['props'](name,'Id,ActiveState,Job');assert row==dict(Id=name,ActiveState='inactive',Job='')
 assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==BOOT
 return observed

def bind(ops,reference,expected=None):
 gate=runpy.run_path(str(KIT/'source_gate.py'));plan=gate['controls'](reference,ops['bound'],ops['reference'])
 event=history(ops);absent(ops,event)
 result=dict(schema='foundation-264-114156709-failed-peer-absence-v1',incident=INCIDENT,guard_drain=GUARDS,
  controls_plan=reference,controls=plan['accepted_controls'],retained_registrations={e:r['registration'] for e,r in event['epochs'].items()},
  peer_completion_credit=False,verification_accepted=False,reclaimed_bytes=0,publication_authorized=False)
 if expected is not None:assert result==expected
 return result

def postcut(ops,quote):
 event=history(ops);units,timers=facts(event,ops['bound'](GUARDS));absent(ops,event)
 assert set(units).isdisjoint(quote['owners']) and EXTRA.isdisjoint(quote['owners'])
 assert not ({'227','229','231'}&set(quote['periodic_guards']))
 assert quote['checkpoint_227_controllers']==[] and quote['capacity']['checkpoint_227_controller_memory_bytes']==0
 assert not quote.get('active_diagnostic_227_registration') and not quote.get('active_hourly_231_registration')
 assert not quote.get('active_delivery_253_launch')
 completion=ops['bound'](quote['completion']);observer=ops['bound'](quote['observer']);fleet=ops['bound'](quote['fleet'])
 assert completion['observer']==quote['observer'] and completion['fleet']==quote['fleet']
 report_postcut(event,completion,observer,fleet,quote)
 return dict(incident=INCIDENT,postcut_completion=quote['completion'],postcut_observer=quote['observer'],postcut_fleet=quote['fleet'],peer_completion_credit=False)

def report_postcut(event,completion,observer,fleet,quote):
 assert completion['observer']==quote['observer'] and completion['fleet']==quote['fleet']
 # A precut report remains immutable history; a fresh accepted post-cut report
 # must actually remove the stopped claims before the native launch quote.
 observed=datetime.fromisoformat(observer['recorded_at_utc'].replace('Z','+00:00')).timestamp()
 incident_time=datetime.fromisoformat(event['observed_at']).timestamp()
 assert observed>=incident_time
 assert not any(row['epoch'] in (227,229,231,253) for row in fleet['active'])
 assert quote['recorded_unix_seconds']>=observed
