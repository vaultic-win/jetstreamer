"""Additive E227 V7 report bindings; no observation, activation or write on import.

The real reporter supplies authenticated metadata readers and a local Git reader.
Historical V1050 configuration remains a separate view of the same evidence.
"""
from pathlib import Path
import copy,hashlib,json,re,runpy
KEY='retained227_v7_after256'
V=Path('/var/lib/jetstreamer')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7')
STATE=V/'horizon227-checkpoint-98265248-retained-production-v7'
TOOLS=V/'horizon227-checkpoint-98265248-retained-launch-tools-v7'
QUALIFIED=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-98265248-joint-controls-after256-dec13-v1/qualified-controls.json')
PLAN=TOOLS/'launch-plan.json';REG=STATE/'launch.json'
PRODUCER='horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
CONTROLLER='qa-227-checkpoint-98265248-retained-controller-v7.service'
VERIFY=V/'horizon227-98265248-private-verification-v7'
OVERLAP=V/'horizon227-98265248-private-overlap-v7'
UNITS=[(f'qa-foundation-227-98265248-private-{phase}-v7.service' if role=='unit' else f'foundation-227-98265248-private-{phase}-{role}-v7.service') for phase in ('verification','overlap') for role in ('unit','dispatch','collect')]
ROLES=('native','collector','fleet')
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/'
PROFILE=dict(path=str(STATE/'profile.json'),sha256='a6e31b610e52e62f6f8f3ab30060898de7ce57063a37d907fbabe600b8c98d88')
STARTUP=dict(path=str(V/'horizon227-checkpoint-98265248-retained-startup-fixture-v7/startup-fixture.json'),sha256='dc60024ca7d366744241d5c711958078109f3ef0a2a5631bac81e861568f2cf7')
GUARD=dict(path=str(V/'horizon227-checkpoint-98265248-retained-guard-build-dec13-v7/accepted-build.json'),sha256='8550d667e8abb1098bfdf2d4123b3496c30acb9741f6ba24e2278c2ffc7619e7')

def pin(path,digest):
 assert isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
 return dict(path=str(path),sha256=digest)
def exact(r,path):
 assert r==pin(path,r['sha256']);return r
def once(seq,values):
 for v in values:
  if v not in seq:seq.append(v)
 return seq

def activation(qualified,plan,peers,registration=None,installation=None):
 assert set(peers)=={'212','264','266'}
 for epoch in ('212','266'):
  assert set(peers[epoch])=={'path','sha256'};pin(peers[epoch]['path'],peers[epoch]['sha256'])
 if registration is not None:exact(registration,REG)
 if installation is not None:
  assert registration is not None;exact(installation,VERIFY/'installation.json')
 return dict(schema='foundation-227-v7-report-activation-v1',qualified=exact(qualified,QUALIFIED),plan=exact(plan,PLAN),
  peers=copy.deepcopy(peers),registration=registration,installation=installation,publication_authorized=False)

def explicit(p):
 assert p==activation(p['qualified'],p['plan'],p['peers'],p['registration'],p['installation']);return p

def authenticate_plan(reference,read,ref,git,tip):
 """Use the actual deployed V7 source gate, not an independently weakened copy."""
 plan=read(exact(reference,PLAN))
 source=exact(plan['source_gate'],TOOLS/'source_proof.py')
 assert ref(source['path'])==source
 raw=Path(source['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==source['sha256']
 for rev in (plan['operator_revision'],tip):
  assert git('show',rev+':'+PACKAGE+'source_proof.py')==raw
 module=runpy.run_path(source['path'])
 assert module['controls'](reference,read,ref)==plan
 gate=module['module'](plan,read,ref,tip)
 controls=gate['validate_controls'](plan['scope_bindings'],read,git,tip)
 peers=gate['validate_peers'](plan['scope_bindings'],plan['peer_bindings'],read,ref,git,tip)
 return plan,controls,peers

def review(p,read,ref,git,tip,*,authenticate=authenticate_plan,claims=None):
 explicit(p);plan,accepted,peers=authenticate(p['plan'],read,ref,git,tip)
 q=read(p['qualified'])
 assert q['schema']=='foundation-227-98265248-after256-qualified-controls-v1'
 assert q['scope_bindings']==plan['scope_bindings'] and q['publication_authorized'] is q['admission_issued'] is False
 assert plan['peer_bindings']==p['peers'] and peers['scope_bindings']==q['scope_bindings']
 assert peers['publication_authorized'] is peers['admission_issued'] is False
 assert peers['source_tip']==tip
 builds={r:q['scope_bindings'][r] for r in ROLES};release=q['scope_bindings']['roster_release']
 assert builds==plan['accepted_controls'] and release==plan['native_release']
 assert accepted['release']['roster']==plan['roster']
 assert accepted['proof']['checked_tip']==tip
 assert (plan['profile'],plan['startup_fixture'],plan['guard_acceptance'])==(PROFILE,STARTUP,GUARD)
 refs=[p['qualified'],p['plan'],PROFILE,STARTUP,GUARD]
 for k,r in q['scope_bindings'].items():
  once(refs,r.values() if k=='drains' else [r])
 claim=None
 if p['registration']:
  assert ref(REG)==p['registration'] and claims is not None
  claim=claims(read(p['registration']),read)
  assert claim['schema']=='foundation-epoch227-checkpoint-98265248-launch-v7'
  assert claim['launch_plan']==p['plan'] and claim['unit']==PRODUCER and claim['run_root']==str(ROOT)
  assert claim['profile']==PROFILE and claim['launched'] is True
  assert claim['terminal_slot']==98265248 and claim['bootstrap_slot']==98217355
  for k,n in (('private_alias','private-alias.json'),('scratch_bootstrap','scratch-bootstrap-plan.json')):
   exact(claim[k],STATE/n);read(claim[k]);once(refs,[claim[k]])
  assert set(claim['alias_observations'])=={'before-release','registration'}
  for k,n in (('before-release','private-alias-observation-before-release.json'),('registration','private-alias-observation-registration.json')):
   exact(claim['alias_observations'][k],STATE/n);read(claim['alias_observations'][k])
  once(refs,[p['registration'],claim['controller_launch'],claim['startup_release'],claim['active_guard'],claim['guard_plan'],*claim['alias_observations'].values()])
 if p['installation']:
  installed=read(p['installation'])
  assert installed['schema']=='foundation-epoch227-98265248-verification-installed-v1'
  prepared=read(installed['prepared']);release_doc=read(installed['verification_release'])
  assert prepared['schema']=='foundation-epoch227-98265248-verification-prepared-v7' and prepared['sealed'] is True
  assert installed['verification_release']==prepared['verification_release'] and installed['scopes']==prepared['scopes']
  assert release_doc['schema']=='foundation-epoch227-98265248-verification-release-v7'
  assert release_doc['launch']==p['registration'] and release_doc['profile']==PROFILE
  assert release_doc['accepted_controls']==builds and release_doc['native_release']==release
  assert release_doc['actual_compiler_drains']==plan['control_drains']
  assert release_doc['roster']==plan['roster'] and release_doc['comparator']==plan['collector'] and release_doc['fleet']==plan['fleet']
  assert set(installed['scopes'])=={'poh','strict'}
  for phase,directory,units in (('poh',VERIFY,UNITS[:3]),('strict',OVERLAP,UNITS[3:])):
   sr=exact(installed['scopes'][phase],directory/'dispatch-scope.json');scope=read(sr)
   assert scope['schema']=='foundation-epoch227-98265248-verification-scope-v7' and scope['phase']==phase
   assert scope['producer_launch']==p['registration'] and scope['guarded_replay_profile']==PROFILE
   assert scope['verification_release']==installed['verification_release'] and scope['producer']==PRODUCER and scope['controller']==CONTROLLER
   assert [scope['worker_unit'],scope['handback_unit'],scope['collection_unit']]==units
   assert scope['verification_roster']==builds['native'] and scope['publication_authorized'] is scope['normalization_authorized'] is False
   assert scope['actor']==pin(directory/'verify-private.py',plan['verification_actor']['sha256'])
   assert (scope['verifier_cpus'],scope['admin_cpu'],scope['memory_bytes'],scope['evidence_bytes'])==([38,39],45,16<<30,128<<20)
   once(refs,[sr,scope['actor']])
  once(refs,[installed['prepared'],installed['verification_release']])
  assert installed['publication_authorized'] is installed['verifier_admitted'] is False
  assert installed['producer_release_unchanged'] is True
  once(refs,[p['installation']])
 for r in refs:assert ref(r['path'])==r
 return dict(builds=builds,release=release,claim=claim,plan=p['plan'],qualified=p['qualified'],peers=peers,
  proof=accepted['proof'],artifacts={r:accepted['builds'][r]['artifact'] for r in ROLES},shared=refs,tip=tip,
  publication_authorized=False)

def prior(c):
 if KEY not in c:return c
 copy_c=copy.deepcopy(c);record=copy_c.pop(KEY);old=record['previous']
 assert {r:c[r+'_acceptance'] for r in ROLES}==record['review']['builds']
 copy_c.update({r+'_acceptance':old['controls'][r] for r in ROLES})
 copy_c['live_diagnostics']['227']=old['registration']
 copy_c['verification_states']['227']=old['verification_state']
 for field,value in old['notes'].items():
  copy_c.setdefault(field,{}).pop('227',None)
  if value is not None:copy_c[field]['227']=value
 return copy_c

def install(c,p,checked):
 """Pure configuration overlay, after real source/receipt review has succeeded."""
 assert KEY not in c;explicit(p)
 assert checked['qualified']==p['qualified'] and checked['plan']==p['plan']
 assert (checked['claim'] is not None)==(p['registration'] is not None)
 previous=dict(controls={r:c[r+'_acceptance'] for r in ROLES},registration=c['live_diagnostics']['227'],
  verification_state=c['verification_states']['227'],notes={f:c.get(f,{}).get('227') for f in ('phase_notes','waiting_notes','closed_progress','operator_work')})
 assert previous['controls']==c['recovery_delivery256']['review']['builds']
 out=copy.deepcopy(c);out[KEY]=dict(activation=copy.deepcopy(p),review=copy.deepcopy(checked),previous=previous)
 out.update({r+'_acceptance':checked['builds'][r] for r in ROLES})
 if p['registration']:
  out['live_diagnostics']['227']=p['registration'];out['verification_states']['227']=str(VERIFY)
  for f in previous['notes']:out.setdefault(f,{}).pop('227',None)
 for e in ('212','227','264','266'):
  refs=out['evidence_additions'].setdefault(e,[]);once(refs,checked['shared'])
  if e!='227':once(refs,checked['peers']['peers'][e]['evidence'])
 assert prior(out)['live_diagnostics']==c['live_diagnostics']
 return out

def registered(c,e=227):return str(e)=='227' and KEY in c and c[KEY]['activation']['registration'] is not None

def recorded(c,exists=Path.exists):
 """An actual V7 claim or handoff must never be hidden by an older packet."""
 assert bool(exists(REG))==registered(c),'supply the exact E227 V7 registration'
 packet=c.get(KEY,{}).get('activation',{})
 assert bool(exists(VERIFY/'installation.json'))==bool(packet.get('installation')),'supply the exact E227 V7 verification installation'

def configure(c,original,tip,read):
 if KEY not in c:return original
 r=c[KEY]['review'];assert r['tip']==tip==r['proof']['checked_tip']
 builds={k:read(v) for k,v in r['builds'].items()};private=r['proof']['private']
 assert all(v['source_revision']==private for v in builds.values())
 return dict(native_revision=private,collector_revision=private,fleet_revision=private,current_tip=tip,
  **{k+'_inputs':len(v['source_hashes']) for k,v in builds.items()},all_native_inputs_match_fleet_revision=True,
  all_compiled_inputs_match_current_tip=True,all_compiled_inputs_at_same_paths=False,
  **{k+'_acceptance':v for k,v in r['builds'].items()},original_256_source_equivalence=original,
  exact_module_relocation=r['proof'],qualified_controls=r['qualified'])

def fleet(c,plan,observed,result):
 if not registered(c):return
 r=c[KEY]['review'];claim=r['claim'];registration=c[KEY]['activation']['registration']
 diagnostic,=[x for x in plan['diagnostics'] if x['epoch']==227]
 status,=[x for x in result['diagnostics'] if x['epoch']==227]
 sample,=[x for x in observed['diagnostic_replays'] if x['range']=='227-227']
 assert diagnostic['launch_receipt']==registration==pin(status['launch_receipt'],status['launch_receipt_sha256'])
 assert diagnostic['unit']==claim['unit']==sample['producer_unit']==PRODUCER
 assert diagnostic['invocation_id']==claim['invocation_id']==sample['expected_producer_invocation_id']==status['launch_invocation_id']
 active=[x for x in result['active'] if x['epoch']==227]
 assert status['live']==bool(active)
 if active:
  row,=active;assert sample['status']=='observed' and sample['observation']['invocation_binding_stable'] is True
  assert row['phase']=='diagnostic-qualification' and row['ordinary_replay_claim'] is False
  assert row['scope_first_epoch']==row['scope_last_epoch']==227 and row['scratch_path']==str(ROOT)
  assert pin(row['launch_receipt'],row['launch_receipt_sha256'])==registration
  owner=row['producer'];assert owner==result['unit_census'][PRODUCER]
  assert (owner['Id'],owner['InvocationID'],owner['MainPID'])==(PRODUCER,claim['invocation_id'],str(claim['main_pid']))
  assert [owner[k] for k in ('ActiveState','SubState','NRestarts')]==['active','running','0']
 else:assert sample['status']=='unavailable'
 assert all(v in plan['gates']['227']['evidence'] for v in r['shared'])

def measurements(c,rows,read):
 if KEY not in c:return
 r=c[KEY]['review']
 # The original recovery256 adapter has already preserved the pre-256 history.
 # Only a real successor installation changes the displayed dispatcher. A used
 # after256 dispatcher retains its original controls and invocation evidence.
 for e in ('212','266'):
  x=rows[int(e)];peer=r['peers']['peers'][e]
  old=c['recovery_delivery256']['review']['peers'][e]['additive_references']
  assert x['registration']==old['registration'] and x['retained_worker_scope']==old['worker_scope']
  assert x['dispatcher_scope']==old['scope'] and x['verified_dispatcher_installation']==old['verified_installation']
  if peer['mode']=='qualified-dispatch':
   sr=exact(peer['dispatch_scope'],PEER_DIR[e]/'dispatch-scope.json');scope=read(sr)
   installed=read(exact(peer['installed_dispatch'],PEER_DIR[e]/'verified-installation.json'))
   assert installed['scope']==sr and installed['switched'] is True
   assert installed['installation']==exact(installed['installation'],PEER_DIR[e]/'installation.json')
   assert scope['previous_dispatch']==old['verified_installation']
   assert scope['worker_scope']==old['worker_scope'] and scope['registration']==old['registration']
   assert scope['control_bindings']==read(c[KEY]['activation']['plan'])['scope_bindings']
   history={k:x[k] for k in ('dispatcher_scope','dispatcher_installation','dispatcher_controls',
    'dispatcher_roster_release','dispatcher_report','verified_dispatcher_installation') if k in x}
   x.update(before_227_dispatch=history,previous_dispatcher_scope=x['dispatcher_scope'],dispatcher_scope=sr,
    verified_dispatcher_installation=peer['installed_dispatch'],dispatcher_installation=installed['installation'],
    dispatcher_controls=r['builds'],dispatcher_roster_release=r['release'],dispatcher_report=peer)
  else:
   assert peer['mode'] in ('verification-started','verified-closed') and peer['original_dispatch_retained'] is True
   assert peer['preceding_scope']==x['dispatcher_scope']
  if 'verifier_dispatch' in x:assert x['verifier_dispatch']['dispatcher_scope']==x['dispatcher_scope']
  x.update(qualified_cut_controls=r['builds'],current_roster_release=r['release'],qualified_control_plan=r['qualified'],
   peer_lifecycle_evidence=peer)
 if registered(c):
  row=rows[227];registration=c[KEY]['activation']['registration']
  assert row['registration']==c[KEY]['previous']['registration']
  # Historical measurement functions describe the original interrupted worker.
  # Keep those fields explicitly under history; do not let them overwrite the
  # new measured invocation or label its profile and installation as V1.
  assert row.get('launch',registration)==registration
  fields=('registration','profile','replay_plan','controller','startup_fixture','verification_controls_installed',
   'verification_installation','verification_scopes','automatic_verifier_installed','failed_peer_incident','interrupted_verifier_credited')
  history={k:row.pop(k) for k in fields if k in row}
  installed=c[KEY]['activation']['installation']
  row.update(interrupted_checkpoint=history,registration=registration,launch=registration,replay_plan=r['plan'],
   profile=PROFILE,controller=r['claim']['controller_launch'],startup_fixture=STARTUP,
   full_poh_positions=47893,strict_overlap_positions=40250,verification_controls_installed=bool(installed),
   automatic_verifier_installed=bool(installed),qualified_cut_controls=r['builds'],
   current_roster_release=r['release'],qualified_control_plan=r['qualified'],
   retained_v7_profile=PROFILE,retained_v7_startup=STARTUP,retained_v7_guard=GUARD,peer_lifecycle_evidence=r['peers'],
   interrupted_registration=c[KEY]['previous']['registration'],publication_authorized=False)
  if installed:
   row.update(verification_installation=installed,verification_scopes=read(installed)['scopes'])

PEER_DIR={e:V/f'horizon{e}-{slot}-retained-after227v7-dispatch-dec13-v1' for e,slot in (('212',91692166),('266',115174703))}

def peer_path(epoch,admission):return admission.get('joint_scope',{}).get('path')==str(PEER_DIR[str(epoch)]/'dispatch-scope.json')

def peer_admission(epoch,a,d,iid,read,ref,plan):
 e=str(epoch);root=PEER_DIR[e];scope_ref=exact(a['joint_scope'],root/'dispatch-scope.json');s=read(scope_ref)
 assert scope_ref==ref(root/'dispatch-scope.json') and d['scope']==scope_ref
 assert s['control_bindings']==plan['scope_bindings'] and s['qualified']==pin(QUALIFIED,s['qualified']['sha256'])
 assert read(s['qualified'])['scope_bindings']==plan['scope_bindings']
 assert s['schema']==f'foundation-epoch{e}-{91692166 if e=="212" else 115174703}-after227v7-dispatch-v1'
 installation=ref(root/'verified-installation.json')
 assert plan['peer_bindings'][e]==installation
 installed=read(installation)
 assert installed['scope']==scope_ref and installed['switched'] is True
 assert installed['original_link_retained'] is installed['original_files_unchanged'] is True
 assert installed['publication_authorized'] is installed['unit_started_by_operator'] is False
 assert a['dispatch']==ref(root/f'dispatch-{iid}.json') and d['owner']['InvocationID']==iid
 assert a['scope']==s['worker_scope'] and a['actor']==s['worker_actor']==read(a['scope'])['actor']
 assert a['verifier']==read(a['scope'])['reader'] and d['actor']==s['actor']
 assert a['publication_authorized'] is d['publication_authorized'] is False
 assert a['closure']==d['closure'] and a['terminal']==d['closure']['terminal']
 for k in ('registration','watcher'):assert s[k]==a['closure'][k]
 assert a['fit']['verification_roster']==s['native']==plan['accepted_controls']['native']
 assert a['fit']['fleet']==s['fleet']==plan['accepted_controls']['fleet']
 assert a['fit']['roster_release']==s['roster_release']==plan['native_release']
 assert a['fit']['worker_collector']==s['worker_collector']
 assert a['fit']['memory_bytes']==5<<30 and a['fit']['evidence_bytes']==64<<20
 cpus=[20,21] if e=='212' else [56,57]
 assert a['fit']['cpus']==cpus and a['fit']['siblings']==[v+64 for v in cpus]
 return scope_ref

def matches_peer(epoch,current,previous,read,plan):
 e=str(epoch)
 if current==previous:return True
 exact(current,PEER_DIR[e]/'dispatch-scope.json');scope=read(current)
 assert scope['control_bindings']==plan['scope_bindings']
 installed=read(plan['peer_bindings'][e]);assert installed['scope']==current and installed['switched'] is True
 old=read(scope['previous_dispatch']);assert old['scope']==previous
 return True

def gate(c,plan):
 if not registered(c):return
 meta=c[KEY];r=meta['review'];g=plan['gates']['227']
 row,=[d for d in plan['diagnostics'] if d['epoch']==227]
 assert row['launch_receipt']==meta['activation']['registration'] and row['unit']==PRODUCER
 assert row['invocation_id']==r['claim']['invocation_id']
 once(g['evidence'],r['shared'])
 assert g['state'] in ('staged-admissible','blocked-qualification','failed-needs-repair')
 g['next_action']=('Check guarded V7 replay through 98,265,248, full PoH over all 47,893 positions and strict overlap over 40,250 positions.'
  if g['state']=='staged-admissible' else 'Reconcile the V7 producer exit and guard drain, then its independent full PoH and strict overlap.')
 if not meta['activation']['installation']:g['next_action']+=' Install the exact independent verification handoff.'
 for unit in [PRODUCER,CONTROLLER,*UNITS]:
  if unit not in plan['tracked_units']:plan['tracked_units'].append(unit)
