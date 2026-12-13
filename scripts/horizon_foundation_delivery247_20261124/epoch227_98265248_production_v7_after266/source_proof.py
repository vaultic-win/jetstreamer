"""Authenticate the actual joint control generation and every E227 V7 operator byte."""
from pathlib import Path
import hashlib,json,re,runpy,subprocess
V=Path('/var/lib/jetstreamer')
TOOLS=V/'horizon227-checkpoint-98265248-retained-launch-tools-v7'
PLAN=TOOLS/'launch-plan.json'
STATE=V/'horizon227-checkpoint-98265248-retained-production-v7'
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/'
REPO='/home/ubuntu/workspace/jetstreamer'
ROLES=('native','collector','fleet')

def git(*args,raw=None):
 return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+REPO,'-C',REPO,*args],input=raw,timeout=42)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def pin(value,path):
 assert value==dict(path=str(path),sha256=value['sha256'])
 assert re.fullmatch('[0-9a-f]{64}',value['sha256']) and int(value['sha256'],16)
 return value

def module(plan,read,ref,tip):
 gate=pin(plan['joint_source_gate'],TOOLS/'joint_source_gate.py')
 assert ref(gate['path'])==gate
 source=plan['joint_source_gate_source']
 assert source['sha256']==gate['sha256'] and not Path(source['path']).is_absolute()
 assert '..' not in Path(source['path']).parts and source['path'].endswith('/source_gate.py')
 for rev in (plan['operator_revision'],tip):
  assert digest(git('show',rev+':'+source['path']))==gate['sha256']
 companions=plan['joint_source_gate_dependencies']
 family=plan.get('joint_source_gate_family','original-v7')
 assert family in ('original-v7','after256-self-contained-v1')
 if family=='after256-self-contained-v1':
  assert companions=={} and source['path']=='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_peers_v1/source_gate.py'
 else:assert set(companions)=={'qualification.py','prior_gate.py','peers.py'}
 for name,row in companions.items():
  reference=pin(row['binding'],TOOLS/name);source_path=row['source']
  assert source_path.endswith('/'+name) and not Path(source_path).is_absolute() and '..' not in Path(source_path).parts
  assert ref(reference['path'])==reference
  for rev in (plan['operator_revision'],tip):assert digest(git('show',rev+':'+source_path))==reference['sha256']
 return runpy.run_path(gate['path'])

def required_selectors(plan,expected):
 assert set(expected)==set(plan['required_tests'])==set(ROLES)
 assert plan['source_overlay']['selectors']==expected
 for role in ROLES:
  rows=plan['required_tests'][role]
  assert rows and all(isinstance(row,(list,tuple)) and len(row)==2 for row in rows)
  assert all(isinstance(name,str) and name and type(ignored) is bool for name,ignored in rows)
  actual=dict(rows);assert len(actual)==len(rows)
  required=expected[role]
  assert required and all(set(row)=={'name','ignored'} for row in required)
  assert all(isinstance(row['name'],str) and row['name'] and type(row['ignored']) is bool for row in required)
  assert len({row['name'] for row in required})==len(required)
  assert all(row['name'] in actual and actual[row['name']] is row['ignored'] for row in required)
 return True

def controls(reference,read,ref):
 assert __debug__ and reference['path']==str(PLAN)
 plan=read(reference)
 assert plan['schema']=='foundation-epoch227-checkpoint-98265248-first-launch-plan-v7'
 assert plan['publication_authorized'] is plan['replay_admitted'] is False
 profile=pin(plan['profile'],STATE/'profile.json')
 assert read(profile)['schema']=='foundation-epoch227-checkpoint-98265248-prepared-profile-v7'
 tip=git('rev-parse','origin/account-updates').decode().strip()
 for key in ('source_revision','restored','operator_revision'):
  assert re.fullmatch('[0-9a-f]{40}',plan[key])
  git('merge-base','--is-ancestor',plan[key],tip)
 for name,key in (('launch.py','launcher'),('source_proof.py','source_gate'),('account_controller.py','projector'),('account_controller_v1.py','original_projector'),('account_controller_previous.py','previous_projector'),('startup_proof.py','startup_proof_checker'),('inputs.py','qualification_inputs_checker'),('guard_binding.py','guard_binding_checker'),('guard_deployment.py','guard_deployment_checker')):
  value=pin(plan[key],TOOLS/name)
  assert ref(value['path'])==value
  for rev in (plan['operator_revision'],tip):assert digest(git('show',rev+':'+PACKAGE+name))==value['sha256']
 inputs=runpy.run_path(plan['qualification_inputs_checker']['path'])
 assert inputs['validate'](plan['qualification_inputs'],read)==plan['new_compiler_environment']
 assert plan['qualification_inputs']['profile']==plan['profile']
 assert plan['qualification_inputs']['prerequisites']==plan['prerequisites']
 assert plan['qualification_inputs']['inert']==plan['startup_fixture']
 for revision in (plan['operator_revision'],tip):
  required_selectors(plan,json.loads(git('show',revision+':'+PACKAGE+'selectors.json')))
 gate=module(plan,read,ref,tip)
 expected=plan['scope_bindings']
 result=gate['validate_controls'](expected,read,git,tip)
 if plan.get('joint_source_gate_family')=='after256-self-contained-v1':
  assert plan['delivery256_controls']==expected['delivery256_controls']
  delivery=read(plan['delivery256_controls'])['scope_bindings']
  assert plan['preceding_report_controls']=={r:delivery[r] for r in ROLES}
  state=V/'horizon256-recovery-reader-delivery-dec13-v1'
  claim=pin(plan['delivery256_claim'],state/'pipeline-claim.json');assert ref(claim['path'])==claim
  claimed=read(claim);admission,launchref=claimed['evidence']
  pin(admission,state/'admission.json');pin(launchref,state/'launch.json')
  launch=read(launchref);booked=read(admission)
  assert launch['schema']=='foundation-epoch256-recovery-delivery-launch-v1' and launch['admission']==admission
  assert claimed==dict(epoch=256,unit='horizon-upload-256-recovery-reader-dec13-v1.service',invocation_id=launch['owner']['InvocationID'],phase='upload-readback',expected_exec_start=launch['owner']['ExecStart'],evidence=[admission,launchref])
  assert booked['schema']=='foundation-epoch256-recovery-delivery-admission-v1'
  assert booked['qualification']['native']==delivery['native'] and booked['qualification']['fleet']==delivery['fleet']
  assert booked['qualification']['release']==delivery['roster_release']
  assert launch['owner']['Id']==claimed['unit'] and launch['owner']['MemoryMax']==str(32<<30)
  assert launch['owner']['MemorySwapMax']=='0' and launch['owner']['AllowedCPUs']=='52-55'
  assert type(launch['process_start_ticks']) is int and launch['process_start_ticks']>0
 assert result['release']['roster']==plan['roster']
 assert expected['roster_release']==plan['native_release']
 assert set(plan['accepted_controls'])==set(plan['control_drains'])==set(ROLES)
 policy=read(expected['source_policy'])
 for path,row in plan['source_overlay']['paths'].items():
  assert policy['published'][row['compiled_copy']]==row['compiled_sha256']
  assert policy['aliases'].get(path,path)==row['compiled_copy']
  assert any(b['source_hashes'].get(path)==row['compiled_sha256'] for b in result['builds'].values())
 for role in ROLES:
  accepted=read(expected[role]);build=result['builds'][role]
  assert plan['accepted_controls'][role]==expected[role]
  assert build==accepted and accepted['source_revision']==plan['source_revision']
  assert accepted['artifact']==plan[{'native':'roster','collector':'collector','fleet':'fleet'}[role]]==ref(accepted['artifact']['path'])
  drain=read(expected['drains'][role]);link=plan['control_drains'][role]
  assert link['acceptance']==expected[role] and link['drain']==expected['drains'][role]
  assert drain['invocation_id']==accepted['invocation_id']==link['invocation_id']
  assert drain['physically_drained'] is True and drain['pid1_success']==accepted['pid1_success']
  tests=accepted['additional_exact_tests']
  for name,ignored in plan['required_tests'][role]:assert tests[name].splitlines().count('test '+name+' ... ok')==1
  if role in ('native','fleet'):
   assert accepted['source_hashes'][PACKAGE+'verify_private.py']==plan['verification_actor']['sha256']
 assert plan['verification_actor']['path']==str(TOOLS/'verify_private.py')
 assert ref(plan['verification_actor']['path'])==plan['verification_actor']
 assert git('rev-parse','origin/account-updates').decode().strip()==tip
 return plan
