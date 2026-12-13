"""Offline checks: closed failure metadata and synthetic negative projections only."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'common.py'))
J=runpy.run_path(str(HERE/'joint.py'))
FAIL=C['bound'](J['PROOF'])
EVENTS=J['historical_failure'](C['bound'])
PACKAGES={k:HERE.with_name('epoch227_98265248_'+k+'_v3_after212') for k in ('guard','namespace','startup')}

PACKAGES['guard']=HERE

def properties(states):
 def read(name,keys):
  row=dict(states[name],Id=name)
  return {key:row[key] for key in keys}
 return read

class Tests(unittest.TestCase):
 def test_exact_helpers_and_placements(self):
  for kind,folder in PACKAGES.items():
   with self.subTest(kind=kind):
    self.assertEqual(hashlib.sha256((folder/'joint.py').read_bytes()).hexdigest(),'0c5f4c1949adf0199c104d2952fae07c2301f7ddb3b4e0304fb2a9809d67a7f3')
    self.assertEqual(hashlib.sha256((folder/'transition_runner.py').read_bytes()).hexdigest(),'5f53756b234a9118015df81b73b8aec520870cf346d46cd5686716c5eeb560d8')
    cap=runpy.run_path(str(folder/'capacity.py'))
    self.assertEqual(cap['CPUS'],{'guard':{38,39},'namespace':{38,39,40,41},'startup':{38,44}}[kind])
    self.assertEqual(cap['J']['P']['CPUS'],cap['CPUS'])
    self.assertEqual(cap['J']['KEYS'],('qualified','dispatch','handoff'))
    self.assertNotIn('registration',cap['J']['arguments'](*J['ACTUAL']))
  for index in range(3):
   values=list(J['ACTUAL']);values[index]='f'*64
   with self.subTest(index=index),self.assertRaises(AssertionError):J['arguments'](*values)

 def test_actual_failure_and_identity_mutations(self):
  self.assertEqual(len(EVENTS),4)
  for key,value in [('invocation_id','f'*32),('physically_drained',False),('guard_released',True),
                    ('replay_credit',True),('worker_started',True),('publication_authorized',True),
                    ('exit_status',0),('main_pid',1),('failed_at','other.py:1')]:
   with self.subTest(key=key),self.assertRaises(AssertionError):J['historical_failure'](lambda r:FAIL|{key:value} if r==J['PROOF'] else C['bound'](r))

 def test_rejects_restarted_units_and_any_retained_activity(self):
  states=FAIL['drain'][-1]['states']
  J['drained'](properties(states),lambda p:False,EVENTS)
  cases=[(J['UNIT'],'InvocationID','a'*32),(J['UNIT'],'ActiveState','active'),
         (J['UNIT'],'MainPID','100'),(J['UNIT'],'ControlGroup','/unexpected')]
  cases.extend((name,'ActiveState','active') for name in (*J['IDLE'],J['SCOPE'],J['GUARD']+'.timer'))
  for unit,key,value in cases:
   bad=copy.deepcopy(states);bad[unit][key]=value
   with self.subTest(unit=unit,key=key),self.assertRaises(AssertionError):J['drained'](properties(bad),lambda p:False,EVENTS)
  paths=[Path('/sys/fs/cgroup/system.slice')/n for n in (J['UNIT'],*J['IDLE'],J['SCOPE'])]
  paths.extend(J['STATE']/n for n in J['ABSENT'])
  paths.extend(J['VERIFY']/n for n in ('admission.json','launch.json','verified-drain.json'))
  for path in paths:
   with self.subTest(path=path),self.assertRaises(AssertionError):J['drained'](properties(states),lambda p:p==path,EVENTS)

 def test_archived_proof_rejects_fake_registration_and_failure(self):
  for kind in ('namespace','startup'):
   cap=runpy.run_path(str(PACKAGES[kind]/'capacity.py'));j=cap['J']
   refs=j['arguments'](*j['ACTUAL'])
   release={'path':'/offline/native-release','sha256':'a'*64}
   binds={role:{'path':'/offline/'+role,'sha256':'b'*64} for role in j['S']['ROLES']}
   binds['roster_release']=release
   report={'path':'/offline/completion','sha256':'c'*64}
   failure=dict(failed_startup=j['FAILED'],admission=j['ADMISSION'],runner_plan=j['RUNNER'])
   pair=dict(activation=refs,report=report,scope_bindings=binds,roster={'offline':True},publication_authorized=False,
      failed_invocation=j['IID'],drain_212=j['PROOF'],inhibited_212=failure,
      sampled_at_utc='2026-12-13T09:37:05Z',deadline='2026-12-13T10:07:05Z')
   reviewed=dict(controls=refs,proof=pair,report=report,report_deadline_unix=j['Q']['timestamp'](pair['deadline']))
   observed={'path':'/offline/observer','sha256':'d'*64};configured={'path':'/offline/config','sha256':'e'*64}
   blocked=dict(failure,ready_observed=False,replay_credit=False)
   live=dict(registration=None,startup_failure=blocked)
   expected=dict(builds={r:binds[r] for r in j['S']['ROLES']},release=release,registration=None,**{k:refs[k] for k in j['KEYS']})
   config=dict(joint_91692166=dict(activation=expected,review={'212':live}),
       staged_delivery253={'claim':refs['staged']['claim']},staged_controls253={'activation':{'shipment':{'claim':refs['staged']['claim']}}})
   docs={report['path']:dict(observer=observed,configuration=configured),observed['path']:{'recorded_at_utc':pair['sampled_at_utc']},
         configured['path']:config,refs['qualified']['path']:{'scope_bindings':binds},release['path']:{'roster':pair['roster']},refs['handoff']['path']:{'offline':True}}
   def read(r):return docs[r['path']]
   with patch.dict(cap['archived'].__globals__,binding=lambda read:{'activation':refs}),patch.dict(j,
       report_lineage=lambda *args:1040,historical_failure=lambda read:EVENTS,failed_inert=lambda hand,read:failure):
    self.assertEqual(cap['archived'](reviewed,read),refs)
    for key,value in [('failed_invocation','f'*32),('drain_212',{}),('inhibited_212',{}),('publication_authorized',True)]:
     with self.subTest(kind=kind,key=key),self.assertRaises(AssertionError):cap['archived'](reviewed|{'proof':pair|{key:value}},read)
    for target,key,value in [(live,'registration',{'invented':True}),(live,'invocation','f'*32),
          (blocked,'ready_observed',True),(blocked,'replay_credit',True),(blocked,'runner_plan',{}),
          (expected,'registration',{'invented':True})]:
     missing=key not in target;old=target.get(key);target[key]=value
     try:
      with self.subTest(kind=kind,key=key),self.assertRaises(AssertionError):cap['archived'](reviewed,read)
     finally:
      if missing:target.pop(key)
      else:target[key]=old
if __name__=='__main__':unittest.main()
