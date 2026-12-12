"""Bind this retry to the exact drained cap failure; never inspect live owners."""
import hashlib
import json
from pathlib import Path

BASE = Path('/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1')
IID = '51bc42829c2a405aaee31939f6417dc9'
UNIT = 'horizon-qualify-264-114149276-retained-disk-v1.service'
PLAN_SHA = 'c2b63bee3312b4e516c58093e6c1f5bb24a797bc3f788dfc533f9e9c529d8e04'
FAILED = {
 'terminal': {'path':str(BASE/'terminal.json'),'sha256':'47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26'},
 'intent': {'path':str(BASE/'guard-receipts/stop-intent.json'),'sha256':'7dac35ae51f6e74e06de23bb14217cc15de2c5add3dc785918e2b5cc9c58cc21'},
 'drain': {'path':str(BASE/'guard-receipts/stop-completion.json'),'sha256':'bd8c51037cd34c9d309e5767fae987789f2968b6ae12be3900d9e2001bfd7cb8'},
 'pid1_exit': {'path':str(BASE/'exit/pid1-exit.json'),'sha256':'d46d8e8fe3a970a4e74c21676348f92babcb8d629fb8d0b16ff01646c1ebb8e4'},
}

def read(ref):
 p=Path(ref['path']);s=p.lstat()
 assert p.resolve()==p and p.is_file() and s.st_uid==0 and not s.st_mode&0o022 and s.st_nlink==1
 data=p.read_bytes();assert p.lstat()==s and hashlib.sha256(data).hexdigest()==ref['sha256']
 return json.loads(data)

def validate(docs):
 t,i,d,e=(docs[k] for k in ('terminal','intent','drain','pid1_exit'))
 assert t['unit']==UNIT and t['invocation_id']==IID and t['epoch']==264
 assert (t['bootstrap_slot'],t['first_slot'],t['last_slot'])==(114128536,114128537,114149276)
 assert t['state']=='failed-needs-repair' and t['private_output'] is None and t['publication_authorized'] is False
 assert t['producer_drained'] is t['guard_drained'] is True
 assert t['pid1_exit']==FAILED['pid1_exit'] and t['launch']==e['launch']
 assert e['producer_invocation']==IID and e['properties']==t['producer']
 assert t['producer']['InvocationID']==IID and t['producer']['Id']==UNIT
 assert [t['producer'][k] for k in ('ExecMainCode','ExecMainStatus','ActiveState','MainPID','ControlPID','ControlGroup','Job')]==['2','15','inactive','0','0','','']
 assert i['reason']=='root-physical-budget' and i['producer_invocation_id']==d['producer_invocation_id']==IID
 assert i['plan_sha256']==d['plan_sha256']==PLAN_SHA
 s=i['sample'];r=s['root_physical_observation']
 assert s['plan_sha256']==PLAN_SHA and s['producer_invocation_id']==IID and s['trip_reason']==i['reason']
 assert s['plan']==str(BASE/'guard-plan.json') and s['guard_invocation_id']=='988a9d1b8d224d2eb6d833d1ced8af7d'
 assert r['exceeds_budget'] is True and r['conservative_physical_bytes']==412978851840
 assert s['maximum_root_physical_bytes']==r['maximum_physical_bytes']==384<<30
 assert s['available_bytes']==1783775371264 and s['root_physical_observation_error'] is None
 assert d['intent']==FAILED['intent']['path'] and d['terminal']['invocation_id']==IID
 assert [d['terminal'][k] for k in ('active','pid','cgroup','sub')]==['inactive',0,'','dead']
 for obj in (s,d):
  assert obj['scratch_deleted'] is obj['r2_mutations'] is obj['remote_mutations'] is False
 return FAILED

def resource_failure():
 return validate({k:read(v) for k,v in FAILED.items()})
