"""Explicit V4 or E229 cohort selection. This module performs only metadata joins."""
from pathlib import Path
from datetime import datetime
import copy,re,runpy
HERE=Path(__file__).resolve().parent
OLD=runpy.run_path(str(HERE/'v4_contract.py'))
globals().update({k:v for k,v in OLD.items() if not k.startswith('__')})
SOURCE='tools/horizon257-source-profile/src/bin/epoch212_91692166_compact_diagnostic.rs'
SOURCE_SHA='e403af0708d9e42ccc0a8a882a10b8d6e50ec708712ef1a5cfed98e2500dcd49'
SOURCE_COMMIT='fe0e0e661357b2087295c4462a8f563bb276ad11'
KIT=V/'horizon212-91692166-compact-diagnostic-build-dec13-v1'
CLOSE=V/'horizon212-91692166-retained-source-close-dec13-v1'
UNITS={'compile':'qa-foundation-'+KIT.name.removeprefix('horizon')+'.service'}
V1031=pin('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1031/completion.json','274d8227dac9fe012eac3d31a0b67b969eec850cd576e5fcb1462508d6de2592')
SUPPLEMENT=pin('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1029/supplemental-fleet-repair.json','00215133be9a8204a40db1dd0847e33fea29d5019877d9cefc566000b96c9169')
SUP_ACCEPT=pin(V/'horizon231-99958116-fleet-repair-v1029-dec13-v1/accepted-build.json','3466ce8745195b0107999d65c0040bca13dee5d259636798ad3aa6dba6edfa65')
E229='137005b5d119a094697f2d06bbfde1a354d8e09f'
RESTORED229='8302d1af7ccecca5f2a3a4a92916a0bcd73bd287'
STEM229='horizon229-99001853-controls-v1029-dec13-v1-'
BUILDS229={r:pin(V/(STEM229+r)/'accepted-build.json',h) for r,h in zip(ROLES,(
'ece92f40c291fdc41e4e187f8251e4677576fd95d16d6a5bb76d9c1f7a48e84f',
'c8ccaa1fbeaff137bf8e6380838c3953405530399745c5933fc1c06a63ee54f8',
'bdd4cab2fa0c5feae6f2a0587d795ed6c16aa50f2580faa1b0cb9f7a3e7377e4'))}
RELEASE229=pin(V/(STEM229+'native')/'native-roster-release.json','e18578971004ce5377d3de30aab661b5a1f78d2d57093e31f6e82250687a60bc')
PROOFS229={n:pin(A/'229-99001853-controls-v1029-dec13-v1'/n,h) for n,h in {
'prepared-kits.json':'7f3c2566d5fc9ade09aeae02cfab0ff629918c143a48ca5db854dfd7cdca9fd4',
'sealed-kits.json':'7c3f8d17ef3001c336354d9d1d7e93e1f6b729501da1fa635d2053ad427186d9',
'joint-review.json':'94786f5c8cdbe4030508e44ae7af8e03f04b2b6d6685e2ce4a78240a5f82f1e4'}.items()}

def supplemental(report,read):
 assert report['supplemental_fleet_reconciliation']==SUPPLEMENT
 proof=read(SUPPLEMENT);accepted=read(proof['accepted']);drain=read(proof['drain'])
 assert proof['accepted']==SUP_ACCEPT and proof['original_controls']==OLD['BUILDS']
 assert proof['artifact']==accepted['artifact'] and proof['publication_authorized'] is False
 assert len(accepted['additional_exact_tests'])==70 and accepted['tests_passed'] is True
 name='fleet::tests::actual_epoch231_v4_launch_registration_and_raw_units_are_bound'
 out=accepted['additional_exact_tests'][name]
 assert out.splitlines().count('test '+name+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in out
 assert drain['build']==accepted['native_build'] and drain['launch']==accepted['launch']
 assert drain['invocation_id']==accepted['invocation_id'] and drain['pid1_success']==accepted['pid1_success']
 assert drain['physically_drained'] is True and drain['publication_authorized'] is False
 return proof

def e229_builds(read,review):
 prepared,sealed,joint=(read(PROOFS229[n]) for n in ('prepared-kits.json','sealed-kits.json','joint-review.json'))
 assert joint['build']==E229 and joint['restored']==RESTORED229 and joint['active_inputs']==885 and joint['published_paths']==942
 assert review['build']==E229 and review['restored']==RESTORED229 and review['builds']==BUILDS229 and review['release']==RELEASE229
 accepted={}
 for role,row in BUILDS229.items():
  b=read(row);base=V/(STEM229+role);tests=b['additional_exact_tests']
  assert b['source_revision']==E229 and b['tests_passed'] is True and b['publication_authorized'] is False
  assert len(b['source_hashes'])==dict(native=345,collector=154,fleet=716)[role]
  assert len(tests)==dict(native=216,collector=368,fleet=73)[role]
  for name,out in tests.items():assert out.splitlines().count('test '+name+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in out
  assert b['launch']['path']==str(base/'launch.json') and b['native_build']['path']==str(base/'output/build.json')
  launch,built=read(b['launch']),read(b['native_build']);admission=read(launch['admission'])
  assert b['invocation_id']==launch['owner']['InvocationID']==built['invocation_id']
  assert built['admission']==launch['admission'] and launch['admission']['path']==str(base/'admission.json')
  assert admission['unit']=='qa-foundation-'+base.name.removeprefix('horizon')+'.service'
  assert admission['publication_authorized'] is False
  dr=review['drains'][role];assert dr['path']==str(base/'verified-drain.json');d=read(dr)
  assert d['launch']==b['launch'] and d['build']==b['native_build'] and d['invocation_id']==b['invocation_id']
  assert d['pid1_success']==b['pid1_success'] and d['physically_drained'] is True and d['publication_authorized'] is False
  assert prepared[role]['source_revision']==sealed[role]['source_revision']==E229
  assert prepared[role]['plan']==sealed[role]['plan'] and sealed[role]['sealed'] is True
  seal=read(sealed[role]['seal']);assert seal['plan_sha256']==sealed[role]['plan']['sha256']
  assert sealed[role]['kit']==str(base) and sealed[role]['published_revision']==RESTORED229
  accepted[role]=b
 release=read(RELEASE229)
 assert release['build']==BUILDS229['native'] and release['roster']==accepted['native']['artifact'] and release['source_revision']==E229
 assert release['producer_admitted'] is release['publication_authorized'] is False
 return accepted,release

def report_clock(report_ref,report,config,fleet,read):
 path=Path(report_ref['path']);m=re.fullmatch(r'horizon-foundation-seven-lane-v(\d+)',path.parent.name)
 assert path.parent.parent==Path('/home/ubuntu/.codex/diagnostics') and path.name=='completion.json' and m and int(m[1])>=1031
 assert report['configuration']['path']==str(path.with_name('reporting-config.json')) and report['fleet']['path']==str(path.with_name('fleet.json'))
 observer=read(report['observer'])
 assert report['observer']['path']==str(path.parent.parent/f'horizon-resume-observer-20261120-v{m[1]}.json')
 assert (fleet['observer_receipt'],fleet['observer_sha256'])==(report['observer']['path'],report['observer']['sha256'])
 assert fleet['sampled_at_utc']==observer['recorded_at_utc'] and (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
 assert fleet['publication_authorized'] is False
 cadence=observer['cadence'];assert cadence['minimum_interval_seconds']==1800 and cadence['routine_minimum_interval_enforced'] is True and cadence['observation_reason']=='routine'
 parse=lambda x:datetime.fromisoformat(x.replace('Z','+00:00')).timestamp()
 start=parse(observer['recorded_at_utc']);end=parse(cadence['next_routine_observation_not_before_utc']);assert end==start+1800
 return start,end

FAILURE=pin(A/'212-91692166-v1-failure-v1032/failure.json','16a73690bb5245a4122bcc0b5ce59b4ac5b5e24702e35795913ddb4a5c28b928')
REQUEST=pin(A/'metadata-212-91692166-1032-v1/static-request.json','2e4886cc10735391ccde4f56e0dd17a3c1fa47ba755378351b469466c0d3a450')
def failed_generation(read):
 f=read(FAILURE);assert f['schema']=='foundation-212-91692166-static-validation-failure-v1'
 assert f['invocation_id']=='1084436a75634c9a8157dc314ef9a3a9' and f['physically_drained'] is True
 assert f['failure']=='Error: new compact-only slot needs independent correction qualification'
 assert f['source_accepted'] is f['replay_admitted'] is f['publication_authorized'] is False
 assert len(f['tests'])==8 and len(set(f['tests']))==8 and all(t.startswith('test tests::') and t.endswith(' ... ok') for t in f['tests'])
 m=f['manager'];assert m['InvocationID']==f['invocation_id'] and m['ActiveState']=='failed' and m['Result']=='exit-code' and m['ExecMainStatus']=='1'
 assert [m[k] for k in ['MainPID','ControlPID','ControlGroup','Job']]==['0','0','',''] and f['pid1_exit'].startswith('s=')
 launch=read(f['launch']);admission=read(f['admission']);sources=read(f['sources'])
 assert launch['admission']==f['admission'] and launch['owner']['InvocationID']==f['invocation_id'] and admission['source']==f['sources']
 assert sources['source_request']==REQUEST and read(REQUEST)['capture']['sha256']=='3082c4ba50fdd57045a66ce598a56598ea21ad01b82ff12c344d6d9feb766ee6'
 return f

def cohort(spec,read):
 failed_generation(read)
 assert spec['schema']=='foundation-212-91692166-diagnostic-qualification-inputs-v1' and spec['cohort'] in ('v4','e229')
 assert spec['mode'] in UNITS and spec['publication_authorized'] is False
 selected_cpus(spec['cpus']);assert spec['ram_bytes']==((1<<30) if spec['mode']=='compile' else (512<<20))
 assert spec['persistent_bytes']==128<<20 and spec['duration_seconds']==120
 report_ref=binding(spec['report']);report=read(report_ref);config=read(report['configuration']);fleet=read(report['fleet'])
 original=copy.deepcopy(spec);original['schema']='foundation-264-source-compiler-v4-inputs-v1'
 original['native_release']=OLD['NATIVE_RELEASE']
 if spec['cohort']=='e229':original['report']=V1031
 # Validate the preserved V4 evidence with its original exact contract. The
 # selected new report is independently bound below and never rewritten.
 baseline=OLD['cohort'](original,read);supplemental(baseline['report'],read)
 if spec['cohort']=='v4':
  assert spec['native_release']==OLD['NATIVE_RELEASE'] and 'after229_dispatches' not in config
  proof=baseline
 else:
  assert spec['native_release']==RELEASE229 and report['controls']==BUILDS229
  assert {k:config[k+'_acceptance'] for k in ROLES}==BUILDS229
  historical=config['after231_dispatches'];older=baseline['config']['after231_dispatches']
  for key in ('builds','activation','registrations'):assert historical[key]==older[key]
  for key in ('build','restored','builds','release'):assert historical['review'][key]==older['review'][key]
  packet=config['after229_dispatches'];assert packet['builds']==BUILDS229 and packet['activation']['builds']==BUILDS229
  accepted,release=e229_builds(read,packet['review'])
  assert set(packet['activation']['closed'])|set(packet['activation'].get('retained',{}))=={'212','264','266'}
  assert not set(packet['activation']['closed'])&set(packet['activation'].get('retained',{}))
  assert packet['activation'].get('registrations',{})==packet.get('registrations',{})
  for e,drain_ref in packet['activation']['closed'].items():
   refs=packet['review']['closed'][e];assert refs['drain']==drain_ref
   d=read(drain_ref);c=read(refs['completion'])
   assert d['completion']==refs['completion'] and d['verifier_invocation']==c['verifier_invocation']
   assert d['guarded_producer_closed'] is True and d['pid1_success_cursor'].startswith('s=')
   assert c['full_poh_verified'] is c['strict_overlap_verified'] is True
   assert c['publication_authorized'] is d['publication_authorized'] is False
  # Retained verification is still active authority, never converted into closure.
  for e,launch_ref in packet['activation'].get('retained',{}).items():
   refs=packet['review']['retained'][e];assert refs['launch']==launch_ref and 'drain' not in refs
   launch=read(launch_ref);full=read(refs['poh'])
   assert launch['owner']['InvocationID']==full['verifier_invocation'] and full['launch']==refs['launch']
   assert full['terminal']==launch['terminal'] and full['full_poh_verified'] is True and full['publication_authorized'] is False
  # E227 requires its own later, explicitly qualified cohort; no automatic drift.
  assert 'after227_controls' not in config
  proof=dict(baseline,builds=BUILDS229,native_release=release,report=report,config=config,fleet=fleet)
 start,end=report_clock(report_ref,report,config,fleet,read)
 proof.update(report_start=start,report_deadline=end,selected_cohort=spec['cohort'])
 return proof
