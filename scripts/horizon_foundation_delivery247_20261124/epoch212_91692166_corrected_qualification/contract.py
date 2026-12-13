"""Use the E227 cohort after validating V4 and E229 history. This module performs only metadata joins."""
from pathlib import Path
from datetime import datetime
import copy,re,runpy
HERE=Path(__file__).resolve().parent
OLD=runpy.run_path(str(HERE/'v4_contract.py'))
globals().update({k:v for k,v in OLD.items() if not k.startswith('__')})
SOURCE='tools/horizon257-source-profile/src/bin/epoch212_91692166_retained_source_v2.rs'
SOURCE_SHA='79771a8f548a4bc9b26d13bfdb4f4e6c278f67e534836129262f1de6a69c090b'
SOURCE_COMMIT='1bba5dae8eed89b8d3b6c0e1242badc4505e25f1'
KIT=V/'horizon212-91692166-retained-source-build-dec13-v2'
CLOSE=V/'horizon212-91692166-retained-source-close-dec13-v2'
UNITS={m:'qa-foundation-'+k.name.removeprefix('horizon')+'.service' for m,k in [('compile',KIT),('close',CLOSE)]}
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

def cohort(spec,read):
 assert spec['schema']=='foundation-212-91692166-source-qualification-inputs-v1' and spec['cohort'] in ('v4','e229')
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

# V4 and the subsequent E229 compiler/closure family are immutable history.
# Only the selected E227 generation supplies a live roster for this operation.
HISTORY=cohort
HISTORICAL_REPORT=pin('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1032/completion.json','ed5ec2d23d87410b38d9ec9221cd88ee668e9bbf170273f34d7f6e23a7cfa282')
REPORT227=pin('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1033/completion.json','917af0590ee7d0a00e4329be6559f335b791b19a78a63592243ccfffd23fafd4')
PRIVATE227='234303882b99fc158a2116fb8dc0a64a6848e493'
RESTORED227='a2f2c89b7c148763ed006ca43e781592637176f1'
STEM227='horizon227-98265248-replay-build-dec13-v1-'
BUILDS227={role:pin(V/(STEM227+role)/'accepted-build.json',h) for role,h in zip(('native','collector','fleet'),(
'bdd2c14525e049ed62db61898c38d004f5932f0241c71a0e6b12e0383ecd66f9',
'7b3baa92245afc6fca0ce6a5de499da2c5401f4b325c521703c498c03524dee7',
'514f9c5a8b5a5b14543857be1a856ee7ba529da4dd6d5c54f61b786fc3207be5'),strict=True)}
RELEASE227=pin(V/(STEM227+'native')/'native-roster-release.json','c6debbda30b2e6b8232253e4862c7c57a6bba5b1a9234e2e7d7fa88c5447f317')
REG227=pin(V/'horizon227-checkpoint-98265248-retained-production-v1/launch.json','39c20fa002d4303e0530141efdeb332dcc2b1bcb864099794832f64a10ffbee0')
REG229=pin(V/'horizon229-99001853-retained-disk-v1/cadence-registration.json','53b7e3aeed2fe779379bf779ab5bc5a2540391f649e9881111e721cea7b01010')
REQUEST=pin(A/'metadata-212-91692166-1032-v1/static-request.json','2e4886cc10735391ccde4f56e0dd17a3c1fa47ba755378351b469466c0d3a450')
FROZEN=pin(A/'212-91685157-physical-closure-v1033-v2/receipts.json','9f50bf64eb0b85eea85a1e48dca3e19217675b9711a79c5f3c9fb3b0d9fdb64f')
def chain227(config,read):
 packet=config['after227_evidence'];act=packet['activation'];review=packet['review'];planned=config['after227_controls']
 assert act['revision']==review['build']==PRIVATE227 and act['restored']==review['restored']==RESTORED227
 assert planned['builds']==act['builds']==review['builds']==BUILDS227
 assert planned['release']==act['release']==review['release']==RELEASE227
 assert planned['registration']==act['registration']==REG227
 assert planned['overlay']==review['overlay'] and len(planned['overlay']['paths'])==17
 assert review['compiled_paths']==892 and review['published_paths']==951
 assert review['boot']=='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
 assert act['dispatches']==config['after227_dispatches'] and not act['closed']
 assert {k:v['sha256'] for k,v in act['dispatches'].items()}=={'229':'6aa0ce8f4ab987fe69aac93fa5a6c61664db433ff5d4d6cf35bc941f3eded2f3','231':'7efec0e59cac5115973ddcb1dc9c5ef350ba2c982f424ab85d403cb47135c05e'}
 for row in act['dispatches'].values():read(row)
 assert act['installation']['sha256']=='25deadcadad5384b885a9d613c8232cfd730c28a6a160fb1ed9b140a348dd166'
 installed=read(act['installation']);recheck=read(installed['reattestation'])
 assert recheck['launch']==REG227 and recheck['current_census']==installed['census']
 assert installed['automatic_handoff_armed'] is True and installed['controller_restart'] is False
 assert installed['controller_before']==installed['controller_after'] and installed['controller_after']['OnSuccess']=='foundation-227-98265248-private-verification-dispatch-v1.service'
 assert config['after229_dispatches']['registrations']=={'229':REG229}
 assert read(REG229)['invocation_id']=='92c5bbb0ccd6446095137ac7780dead9'
 assert read(REG227)['invocation_id']=='7e91832df26c42c2bca4cc5cbe5b6aa2'
 prior=config['after229_dispatches'];e229_builds(read,prior['review'])
 assert set(prior['activation']['closed'])=={'212','264','266'} and not prior['activation'].get('retained')
 for e,dr in prior['activation']['closed'].items():
  refs=prior['review']['closed'][e];assert refs['drain']==dr
  d=read(dr);c=read(refs['completion'])
  assert d['completion']==refs['completion'] and c['verifier_invocation']==d['verifier_invocation']
  assert d['guarded_producer_closed'] is True and d['pid1_success_cursor'].startswith('s=')
  assert c['full_poh_verified'] is c['strict_overlap_verified'] is True
  assert c['publication_authorized'] is d['publication_authorized'] is False
 assert prior['activation']['closed']['212']==read(FROZEN)['drain']
 docs=review['compiler_evidence']
 assert len(docs)==12
 prepared,joint,sealed=map(read,docs[:3])
 for r in docs[3:]:read(r)
 assert joint['publication_authorized'] is False and joint['compiler_started'] is False
 sources={}
 for role,r in BUILDS227.items():
  b=read(r);x=review['controls'][role];root=V/(STEM227+role)
  assert x['acceptance']==r and b['source_revision']==PRIVATE227 and b['tests_passed'] is True and b['publication_authorized'] is False
  assert prepared[role]['source_revision']==sealed[role]['source_revision']==PRIVATE227 and prepared[role]['published_revision']==RESTORED227
  assert sealed[role]['plan']==prepared[role]['plan'] and sealed[role]['sealed'] is True and sealed[role]['kit']==str(root)
  assert read(sealed[role]['seal'])['plan_sha256']==prepared[role]['plan']['sha256']
  assert b['launch']==x['launch'] and b['launch']['path']==str(root/'launch.json') and b['native_build']['path']==str(root/'output/build.json')
  l=read(x['launch']);built=read(b['native_build']);adm=read(x['admission']);drain=read(x['drain'])
  assert built['admission']==l['admission']==x['admission'] and adm['unit']==x['unit']==prepared[role]['unit']
  assert b['invocation_id']==l['owner']['InvocationID']==x['invocation_id']==built['invocation_id']==drain['invocation_id']
  assert drain['physically_drained'] is x['physically_drained'] is True and drain['publication_authorized'] is False
  assert drain['launch']==x['launch'] and drain['build']==b['native_build'] and drain['pid1_success']==b['pid1_success']==x['pid1_success']
  assert len(b['source_hashes'])==dict(native=349,collector=157,fleet=719)[role]
  assert len(b['additional_exact_tests'])==dict(native=225,collector=377,fleet=74)[role]
  for name,out in b['additional_exact_tests'].items():
   assert out.splitlines().count('test '+name+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in out
  for path,digest in b['source_hashes'].items():assert sources.setdefault(path,digest)==digest
 assert len(sources)==892
 registry=read(review['registry']);assert registry['native_acceptance']==BUILDS227['native'] and registry['native_release']==RELEASE227
 assert len(set(registry['selectors']))==186 and registry['compiled_input_count']==349
 assert set(registry['selectors'])<=read(BUILDS227['native'])['additional_exact_tests'].keys()
 release=read(RELEASE227)
 assert release['build']==BUILDS227['native'] and release['source_revision']==PRIVATE227
 assert release['roster']==read(BUILDS227['native'])['artifact'] and release['producer_admitted'] is release['publication_authorized'] is False
 return release

def cohort(spec,read):
 assert spec['cohort']=='e227' and spec['schema']=='foundation-212-91692166-source-qualification-inputs-v2'
 assert spec['native_release']==RELEASE227 and spec['registration231'] and not spec['denial231']
 if spec['mode']=='compile':assert spec['source_request']==REQUEST
 else:
  assert spec['mode']=='close' and spec['compiler_acceptance']['path']==str(KIT/'accepted-build.json')
  closure=read(spec['closure_references'])
  assert closure['receipts']==read(FROZEN) and closure['prepared']==spec['static_source'] and closure['publication_authorized'] is False
 # Verify the registrations and releases dating back to the authenticated V4 report.
 historical=dict(spec,schema='foundation-212-91692166-source-qualification-inputs-v1',
                 cohort='e229',native_release=RELEASE229,report=HISTORICAL_REPORT)
 proof=HISTORY(historical,read)
 report_ref=binding(spec['report']);report=read(report_ref);config=read(report['configuration']);fleet=read(report['fleet'])
 start,end=report_clock(report_ref,report,config,fleet,read)
 assert start>=datetime.fromisoformat('2026-12-13T05:53:07+00:00').timestamp()
 if start==datetime.fromisoformat('2026-12-13T05:53:07+00:00').timestamp():assert report_ref==REPORT227
 pinned=read(read(REPORT227)['configuration'])
 for k in ('after227_controls','after227_dispatches'):assert config[k]==pinned[k]
 assert config['after227_evidence']['activation']==pinned['after227_evidence']['activation']
 assert report['controls']==BUILDS227 and {k:config[k+'_acceptance'] for k in ROLES}==BUILDS227
 assert config['after231_dispatches']['registrations']=={'231':spec['registration231']}
 assert not fleet['publication_authorized']
 release=chain227(config,read)
 proof.update(report=report,config=config,fleet=fleet,builds=BUILDS227,native_release=release,
              report_start=start,report_deadline=end,selected_cohort='e227')
 return proof
