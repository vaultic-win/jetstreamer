"""Bind the corrected native/fleet pair to the unchanged genuine E264 collector."""
from pathlib import Path
import hashlib,json,re,runpy,stat

HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
STATE=V/'horizon264-114156709-retained-disk-v1'
KIT=V/'horizon264-114156709-membership-incident-recovery-dec13-v2'
PLAN=KIT/'controls-plan.json'
PREFIX='horizon264-114156709-membership-controls-dec13-v3-'
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_membership_v2/'
BASE='26575f05128e3ef4df687677256a372072ca12c0'
PRIVATE='9b8cb171edcbdacb66ece9ee041805ba7198d6fd'
RESTORED='9d98a12c8c8f265944308b18154538ae3c030e5b'
CHANGED={
 'tools/singleton211-launch/src/native262/foundation_roster.rs':'5370e8c3b325047e4962029f8a1f5903775ad4d211457060d50cefcb223a807d',
 'tools/singleton211-launch/src/native262/foundation_roster/focused.rs':'febd39c823fc077d37090d6bf88b08e8a21a4a919e92d93cb9cd1309634a2483'}
NEW_ALIASES={n:n[:-3]+'_membership264_114156709_v2.rs' for n in CHANGED}
ACTOR='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py'
ACTOR_ALIAS=ACTOR[:-3]+'_membership_v4.py'
CHANGED[ACTOR]='4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd'
NEW_ALIASES[ACTOR]=ACTOR_ALIAS
SELECTORS=['native262::foundation_roster::roster_tests::'+n for n in (
 'retained264_114156709_production_cli_reaches_the_exact_scope',
 'retained264_114156709_production_quote_charges_all_lifecycle_owners')]
SELECTORS+=['native262::foundation_roster::focused::tests::'+n for n in (
 'retained264_114156709_control_memory_preserves_prior_producers',
 'retained264_114156709_terminal_requires_actual_producer_drain')]
SUPERSEDED={
 'native':dict(path=str(V/'horizon264-114156709-membership-controls-dec13-v2-native/accepted-build.json'),sha256='25c2c3d0ad8377cebe5a787cd26933a19123737b1b61854ebb5d19036b3aca27'),
 'native_drain':dict(path=str(V/'horizon264-114156709-membership-controls-dec13-v2-native/verified-drain.json'),sha256='db5222bc4add8d7fa9d3af38f1af5a3c153db96ae4a0f55de8c468628412e3fa'),
 'fleet':dict(path=str(V/'horizon264-114156709-membership-controls-dec13-v2-fleet/accepted-build.json'),sha256='93dfb658e3cdcd4219d413240737800c9dde02e6b85eeb890bc67128cbc9f71a'),
 'fleet_drain':dict(path=str(V/'horizon264-114156709-membership-controls-dec13-v2-fleet/verified-drain.json'),sha256='48b942d264f34113a5dd648f60b0ae0fecd476a1d4860a38538e29b4aad2ab76'),
 'release':dict(path=str(V/'horizon264-114156709-membership-controls-dec13-v2-native/native-roster-release.json'),sha256='d4def48b88bec2db51ebfce9a9b062277bdb8f3de053f25f53d95b7b7ca89fa8'),
 'registry':dict(path=str(V/'horizon264-114156709-membership-controls-dec13-v2-fleet/native-registry-tests.json'),sha256='27672ec4a4773db64c7922176ee12d7a859218f4945d293d67b24f030bf1a9c2')}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def reference(path):
 p=Path(path)
 with p.open('rb') as stream:return dict(path=str(p),sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def bound(row):
 p=Path(row['path']);s=p.lstat()
 assert p.resolve()==p and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222 and stat.S_ISREG(s.st_mode) and s.st_size<=16<<20
 raw=p.read_bytes();assert sha(raw)==row['sha256'];return json.loads(raw)


def original():
 path=STATE/'source_gate.py'
 assert sha(path.read_bytes())=='e80923465f08e7f87b9eaebcfd30ba158f2421517060e5a16b3e8093acb5184a'
 return runpy.run_path(str(path))


def prior(reference,read=bound,ref=reference):
 assert reference['path']==str(STATE/'controls-plan.json')
 gate=original();plan=gate['controls'](reference,read,ref)
 assert plan['source_revision']=='ca2f33677d20add4bfa7078834d1251d1aec7707'
 assert plan['restored']=='30a5134deb67e1504bfa009a3577687717b51eea'
 return gate,plan


def expected_maps(role,old,gate):
 out={}
 for dep,rows in gate['maps'](role,old).items():
  rows=rows.copy()
  for name,digest in CHANGED.items():
   if name in rows:
    assert rows[name]!=digest
    rows[name]=digest
  out[dep]=rows
 return out


def fields(role,body,old,gate):
 assert role in ('roster','fleet') and old['source_revision']=='ca2f33677d20add4bfa7078834d1251d1aec7707'
 assert body['source_revision']==PRIVATE and body['tests_passed'] is True and body['publication_authorized'] is False
 assert body['pid1_success'] and re.fullmatch('[a-f0-9]{32}',body['invocation_id'])
 expected=expected_maps(role,old,gate)
 assert gate['maps'](role,body)==expected and body['source_hashes']==gate['combine'](expected)
 assert len(body['source_hashes'])=={'roster':353,'fleet':723}[role]
 assert all(body['source_hashes'][name]==digest for name,digest in CHANGED.items())
 wanted=set(old['additional_exact_tests'])|(set(SELECTORS) if role=='roster' else set())
 assert len(wanted)=={'roster':238,'fleet':75}[role] and set(body['additional_exact_tests'])==wanted
 for name,text in body['additional_exact_tests'].items():
  assert text.splitlines().count('running 1 test')==1 and text.splitlines().count('test '+name+' ... ok')==1
  assert '0 failed; 0 ignored' in text and 'FAILED' not in text
 return expected


def overlay(gate,tip):
 old='ca2f33677d20add4bfa7078834d1251d1aec7707'
 aliases=gate['ALIASES']|NEW_ALIASES
 prior={n:sha(gate['git']('show',old+':'+n)) for n in gate['ALIASES']}
 expected=prior|CHANGED
 assert gate['git']('show','-s','--format=%P',PRIVATE).decode().strip()==BASE
 assert gate['git']('show','-s','--format=%P',RESTORED).decode().strip()==PRIVATE
 delta=lambda a,b:dict(row.split('\t')[::-1] for row in gate['git']('diff','--name-status','--no-renames',a,b).decode().splitlines())
 assert delta(BASE,PRIVATE)==dict.fromkeys(expected,'M')
 assert delta(BASE,RESTORED)=={ACTOR_ALIAS:'A'}
 gate['exact'](BASE,{NEW_ALIASES[n]:digest for n,digest in CHANGED.items() if n!=ACTOR})
 gate['git']('merge-base','--is-ancestor',RESTORED,tip)
 gate['exact'](PRIVATE,expected)
 gate['exact'](tip,{aliases[n]:digest for n,digest in expected.items()}|{gate['ALIASES'][n]:digest for n,digest in prior.items()})
 return dict(schema='foundation-264-114156709-membership-source-overlay-v2',donor=old,
  restored_donor='30a5134deb67e1504bfa009a3577687717b51eea',changes=list(CHANGED),
  paths={n:dict(compiled_copy=aliases[n],compiled_sha256=digest) for n,digest in expected.items()},
  retained_aliases={gate['ALIASES'][n]:digest for n,digest in prior.items()},required_tests=SELECTORS,
  original_registry=195,corrected_registry=199,source_counts=dict(native=353,collector=159,fleet=723),
  exact_counts=dict(native=238,collector=381,fleet=75),original_collector_unchanged=True,
  compiled=False,admission_issued=False,base=BASE,private=PRIVATE,restored=RESTORED)


def verify(role,body,operator_revision,tip,prior_plan_ref=None):
 role={'native':'roster'}.get(role,role)
 assert role in ('roster','collector','fleet')
 if prior_plan_ref is None:
  final=bound(reference(PLAN));prior_plan_ref=final['prior_plan']
  key={'roster':'native'}.get(role,role)
  assert body==bound(final['accepted_controls'][key])
  assert reference(__file__)['sha256']==final['source_gate']['sha256']
 gate,old_plan=prior(prior_plan_ref)
 old_ref=old_plan['accepted_controls'][{'roster':'native'}.get(role,role)]
 old=bound(old_ref)
 gate['verify'](role,old,old_plan['restored'],tip)
 if role=='collector':
  assert body==old
  return dict(role=role,unchanged_acceptance=old_ref,source_revision=old['source_revision'],publication_authorized=False)
 fields(role,body,old,gate)
 gate['git']('merge-base','--is-ancestor',RESTORED,operator_revision)
 gate['git']('merge-base','--is-ancestor',operator_revision,tip)
 assert gate['git']('show','-s','--format=%P',PRIVATE).decode().strip()==BASE
 assert gate['git']('show','-s','--format=%P',RESTORED).decode().strip()==PRIVATE
 gate['exact'](PRIVATE,body['source_hashes'])
 aliases=gate['ALIASES']|NEW_ALIASES
 public=dict(gate['RETAINED'])
 for name,alias in gate['ALIASES'].items():
  public[alias]=sha(gate['git']('show',old['source_revision']+':'+name))
 for name,digest in body['source_hashes'].items():
  name=aliases.get(name,name);assert public.setdefault(name,digest)==digest
 gate['exact'](tip,public)
 return dict(role=role,prior_acceptance=old_ref,source_revision=PRIVATE,restored=RESTORED,
             changed=list(CHANGED),compiled=len(body['source_hashes']),retained=len(public),
             publication_authorized=False)


def controls(row,read,ref):
 assert row['path']==str(PLAN)
 plan=read(row)
 assert plan['schema']=='foundation-264-114156709-membership-controls-plan-v2'
 assert plan['base']==BASE and plan['source_revision']==PRIVATE and plan['restored']==RESTORED
 assert plan['source_gate']==ref(KIT/'source_gate.py')
 assert plan['publication_authorized'] is plan['replay_admitted'] is False
 assert plan['superseded_controls']==SUPERSEDED
 superseded={k:read(r) for k,r in SUPERSEDED.items()}
 for role in ('native','fleet'):
  body=superseded[role];drain=superseded[role+'_drain']
  assert body['source_revision']=='d01c3b54032e4b3391e9e57e9e9d99bb15ad79ad' and body['tests_passed'] is True
  assert drain['physically_drained'] is True and drain['invocation_id']==body['invocation_id'] and drain['pid1_success']==body['pid1_success']
  assert drain['build']==body['native_build'] and drain['launch']==body['launch']
 assert superseded['release']['build']==SUPERSEDED['native'] and superseded['registry']['native_acceptance']==SUPERSEDED['native']
 gate,old=prior(plan['prior_plan'],read,ref)
 assert plan['profile']==old['profile'] and plan['projector']==old['projector']
 assert plan['collector']==old['collector']
 assert set(plan['accepted_controls'])==set(plan['control_drains'])=={'native','collector','fleet'}
 assert plan['accepted_controls']['collector']==old['accepted_controls']['collector']
 assert plan['control_drains']['collector']==old['control_drains']['collector']
 tip=gate['git']('rev-parse','origin/account-updates').decode().strip()
 assert plan['source_overlay']==overlay(gate,tip)
 for role in ('native','collector','fleet'):
  accepted=plan['accepted_controls'][role];body=read(accepted)
  verify(role,body,plan['operator_revision'],tip,plan['prior_plan'])
  if role!='collector':assert accepted==ref(V/(PREFIX+role)/'accepted-build.json')
  review=plan['control_drains'][role];assert review['acceptance']==accepted
  if role!='collector':assert review['drain']==ref(V/(PREFIX+role)/'verified-drain.json')
  drain=read(review['drain'])
  assert drain['physically_drained'] is True and drain['invocation_id']==body['invocation_id']
  assert drain['pid1_success']==body['pid1_success'] and drain['publication_authorized'] is False
  assert drain['build']==body['native_build'] and drain['launch']==body['launch']
  assert body['artifact']==plan['roster' if role=='native' else role]==ref(body['artifact']['path'])
 release=read(plan['native_release'])
 assert plan['native_release']==ref(V/(PREFIX+'native')/'native-roster-release.json')
 assert release['build']==plan['accepted_controls']['native'] and release['roster']==plan['roster']
 assert release['source_revision']==PRIVATE and release['publication_authorized'] is release['producer_admitted'] is False
 registry=read(ref(V/(PREFIX+'fleet')/'native-registry-tests.json'))
 previous_registry=read(ref(V/'horizon264-114156709-controls-dec13-v1-fleet/native-registry-tests.json'))
 assert registry['native_acceptance']==plan['accepted_controls']['native']
 assert len(registry['selectors'])==len(set(registry['selectors']))==199 and set(SELECTORS)<=set(registry['selectors'])
 assert set(registry['selectors'])==set(previous_registry['selectors'])|set(SELECTORS)
 gate['exact'](tip,{PACKAGE+n:ref(KIT/n)['sha256'] for n in ('source_gate.py','launch.py','policy.py','finish.py','prepare_verification.py')})
 return plan
