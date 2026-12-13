"""Check E231 CPU accounting against the exact three accepted V4 controls."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy

W=Path('/home/ubuntu/.jetstreamer-private')
D='scripts/horizon_foundation_delivery247_20261124'
HERE=Path(__file__).resolve().parent
PRIOR=W/'foundation212-264-266-joint-dispatch-control-v4-dec13'/D/'joint_dispatch_231_controls_v4/review.py'
PRIOR_SHA='358c1412cac8b621aadd9aeed72411862bfdc6b2fba83ac65e75c2b6ee1f5943'
assert __debug__ and PRIOR.resolve(strict=True)==PRIOR and PRIOR.lstat().st_nlink==1
raw=PRIOR.read_bytes()
assert hashlib.sha256(raw).hexdigest()==PRIOR_SHA
old=dict(__name__='previous_generation',__file__=str(PRIOR))
exec(compile(raw,str(PRIOR),'exec'),old)
for key in ('read','sha','ref','pinned','git','encode','leaves','blobs','preflight_proof',
            'ENV_KEY','PREFLIGHT','PROJECT','V','A','ACTUAL_PREFLIGHT'):
    globals()[key]=old[key]

OLD=old['BASE']
BASE=A/'231-99958116-width-v1028-dec13-v1'
STEM='horizon'+BASE.name
OLD_TREE=old['TREE']
PUBLIC='060b04430ed007ec833e4b4ed581c2ff3a55cb93'
ORIGINAL='cd11aaf27616d08e8a229750a4f1dc4b8e615c45'
assert old['BUILD']==ORIGINAL
ROSTER='tools/singleton211-launch/src/native262/foundation_roster.rs'
ALIAS=ROSTER[:-3]+'_retained231_width_v1.rs'
LEDGER=D+'/epoch231_99958116_width/width-alias.json'
ORIGINAL_SHA='5e891ed16c7fda1d2fd00752012dd102d63520035ed2297020e17189fe44be40'
PREPARED=ref(OLD/'prepared-kits.json','834c666256042cbbc58567c762fb37b40c02b0599afa2b97992b656a6971dcb2')
SEALED=ref(OLD/'sealed-kits.json','72680c1d35583496dfe3c34d795a2bd905f700139765858593bc3fe110a30330')
REVIEW=ref(OLD/'joint-review.json','66a9d000f888bcb186633d07928d3beed96db265e19a5ed62b8f65d779acddb3')
FAILURE=ref(V/'horizon262-foundation-roster-231-99958116-launch-1797130914513896412/failure.json',
            '674a36c990581fb58af4f171db0408e84a6dafceb2cf152408c2d9f70659d872')
HANDOFF=ref(PREFLIGHT.parent/'qualified-controls-handoff.json','fbfb3bee3aadf1024016821aaba84aacd5b5dc51ab20317e693194077a4d226c')
INPUTS={
 'native':('1ee01be8afc44f8d73ce0c068a2134b729401429740604bb3f8cd69aeba45883',
           '869d800e756c246fc03a886f6efefeb342a1870db9f9b67f64b4a76b1e3f0edc'),
 'fleet':('649e384b130e8983fa82ed5f49620687f7f87e80197999e24a3c603ebe47292d',
          '66e18c67b11de1c30d022815ea3e8f66d8c72df4a09703b55da59f15b684893a'),
 'collector':('1915ce4e788344a65ada7e0bbb3a8112baf186a88d1f2ba16ef76036f897359f',
              '371ac7e5d86d6c1a4de180734c87e6989e05d83d2f803c4243c7e7653ba34c42')}
def kit_for(k):
    assert k in INPUTS
    return V/(old['STEM']+'-'+k)
RELEASE=kit_for('native')/'native-roster-release.json'
RELEASE_SHA='f6c93bf185ed7e9cdbdce03a4ed8aa4cb64a7352c4195b5680771fd4f14fc92e'
FLEET_REGISTRY_SHA='7319a430588eb1806a65f6e8569590542a307a2892fc242058927d9beb828e60'

def bound(r):
    return pinned(Path(r['path']),r['sha256'])

def donor(k):
    role=kit_for(k)
    a,d=INPUTS[k]
    refs=dict(acceptance=ref(role/'accepted-build.json',a),drain=ref(role/'verified-drain.json',d))
    b,r=bound(refs['acceptance']),bound(refs['drain'])
    assert r['physically_drained'] and not r['publication_authorized']
    assert r['unit']=='qa-foundation-'+role.name.removeprefix('horizon')+'.service'
    assert r['invocation_id']==b['invocation_id'] and r['pid1_success']==b['pid1_success'] and b['pid1_success']
    assert r['launch']==b['launch'] and r['build']==b['native_build']
    assert b['source_revision']==ORIGINAL and b['tests_passed'] is True and not b['publication_authorized']
    assert len(b['additional_exact_tests'])==dict(native=207,collector=331,fleet=69)[k]
    assert len(b['source_hashes'])==dict(native=341,collector=151,fleet=712)[k]
    assert b['source_hashes'].get(ROSTER)==(None if k=='collector' else ORIGINAL_SHA)
    for key,v in b['additional_exact_tests'].items():
        assert 'test '+key+' ... ok' in v.splitlines() and '1 passed; 0 failed; 0 ignored' in v
    launch=bound(b['launch'])
    adm=bound(launch['admission'])
    assert launch['owner']['InvocationID']==b['invocation_id']
    assert adm['unit']==r['unit'] and adm['roster_release']==ref(old['RELEASE'],old['RELEASE_SHA'])
    prepared=bound(PREPARED)[k]
    row=bound(SEALED)[k]
    assert row==dict(prepared,seal=row['seal'],sealed=True)
    assert prepared['unit']==r['unit'] and prepared['source_revision']==ORIGINAL
    plan=bound(prepared['plan'])
    seal=bound(row['seal'])
    assert seal['plan_sha256']==prepared['plan']['sha256'] and seal['destination']==plan['destination']==str(role)
    assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert not any(seal[s] for s in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'))
    assert {m['name']:m['sha256'] for m in seal['members']}=={m['name']:m['sha256'] for m in plan['members']}
    for m in seal['members']:
        name=m['name']
        assert m['mode']=='0444' and name in ('admit.py','build.py','sources.json','account_controller.py')
        assert len(read(role/name,m['sha256']))==m['bytes']
        if name in ('sources.json','build.py'):
            assert adm['source' if name=='sources.json' else 'actor']==ref(role/name,m['sha256'])
    if k=='fleet':
        assert b['native_registry_test_prerequisite']==ref(role/'native-registry-tests.json',FLEET_REGISTRY_SHA)
        registry=bound(b['native_registry_test_prerequisite'])
        assert registry['source_revision']==registry['native_source_revision']==ORIGINAL
        assert registry['native_acceptance']==ref(kit_for('native')/'accepted-build.json',INPUTS['native'][0])
        assert len(registry['selectors'])==168
    assert set().union(*(m.keys() for m in b[leaves(k)].values()))==set(b['source_hashes'])
    for values in b[leaves(k)].values():assert values.items()<=b['source_hashes'].items()
    return b,refs

def previous():
    assert bound(FAILURE)==dict(admission_issued=False,error='exactly 8 native CPUs required')
    report=bound(REVIEW)
    assert report['build']==ORIGINAL and report['restored']==old['RESTORED']
    assert report['active_inputs']==878 and report['published_paths']==991
    assert report['aliases']==old['aliases']()
    history={};maps={};actual={}
    for kind in INPUTS:
        b,refs=donor(kind)
        history[kind]=refs
        actual[kind]=b
        assert all(maps.setdefault(n,h)==h for n,h in b['source_hashes'].items())
    assert len(maps)==878 and blobs(OLD_TREE,ORIGINAL,maps,True)==maps
    assert actual['fleet'][leaves('fleet')]['libhorizon_singleton211_launch.d']==actual['native'][leaves('native')]['libhorizon_singleton211_launch.d']
    published=old['dispatch']['public_rows'](report['aliases'],maps)
    assert len(published)==922 and blobs(OLD_TREE,PUBLIC,published)==published
    release_ref=ref(RELEASE,RELEASE_SHA)
    release=bound(release_ref)
    assert release['build']==history['native']['acceptance'] and release['source_revision']==ORIGINAL
    assert release['roster']==actual['native']['artifact']
    handoff=bound(HANDOFF)
    assert handoff['native_builds']=={('roster' if k=='native' else k):v['acceptance'] for k,v in history.items()}
    assert handoff['check']['preflight']==report['preflight']==ref(PREFLIGHT,ACTUAL_PREFLIGHT)
    assert handoff['producer_admitted'] is handoff['publication_authorized'] is False
    original,installed,scope=(bound(handoff[k]) for k in ('release','installation','scope'))
    assert handoff['release']['sha256']=='7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6'
    assert original['native_builds']==handoff['native_builds']
    assert original['roster']==release['roster'] and original['fleet']==actual['fleet']['artifact']
    assert installed['scope']==handoff['scope'] and scope['roster_release']==handoff['release']
    assert scope['verification_roster']==history['native']['acceptance']
    assert set(original['joint_dispatches'])=={'212','264','266'}
    return dict(donors=history,release=release_ref,registry=actual['fleet']['native_registry_test_prerequisite'],
                previous_handoff=HANDOFF,previous_review=REVIEW,submission_refusal=FAILURE,
                previous_prepared=PREPARED,previous_sealed=SEALED,previous_release=handoff['release'],
                retained_collector=history['collector']['acceptance'],verified_scope=handoff['scope'],
                verified_installation=handoff['installation'],joint_dispatches=original['joint_dispatches']),maps,published

TREE=W/'foundation231-width-private-v1028-dec13'
BUILD='e52553e48fd3be46d680eee16fdfed5a1753b62f'
RESTORED='0aca3f9598c1fd5a3786acf11e1826c4cdc4c9a6'
ROSTER_SHA='590e3f3cd18d674ed1bdc467840482de6a05ba2e3ba8fb477bda5edb30912769'
LEDGER_SHA='017c71de98c32da9333c9a442ccfa88d303be1cb7bb660d35b500b8e7620fe2c'
TEST='native262::foundation_roster::roster_tests::retained231_99958116_quote_charges_the_four_producers_guard_and_watcher'

def translated(mapping):
    result=mapping.copy()
    if ROSTER in result:
        assert result[ROSTER]==ORIGINAL_SHA
        result[ROSTER]=ROSTER_SHA
    return result

def compare_compiled(k,donor,result,revision):
    assert k in ('native','fleet')
    assert result['source_revision']==revision==BUILD and donor['source_revision']==ORIGINAL
    key=leaves(k)
    assert donor['source_hashes'][ROSTER]==ORIGINAL_SHA
    assert len(donor['source_hashes'])==dict(native=341,fleet=712)[k]
    assert result['source_hashes']==translated(donor['source_hashes'])
    assert result[key]=={name:translated(m) for name,m in donor[key].items()}
    assert set().union(*(m.keys() for m in result[key].values()))==set(result['source_hashes'])

def width_alias(row):
    assert row['schema']=='foundation-epoch231-retained-99958116-width-alias-v1'
    assert row['alias']==ALIAS and row['sha256']==ROSTER_SHA
    assert row['private']==BUILD and row['published_parent']==PUBLIC and row['donor_private']==ORIGINAL
    assert row['original_path']==ROSTER and row['original_sha256']==ORIGINAL_SHA
    assert row['selector']==TEST and row['ignored'] is False
    assert row['refusal']==FAILURE and row['publication_authorized'] is False
    assert row['candidate_cpus']==[16,17,18,19,26,27]
    assert row['exclusive_cpus']==row['candidate_cpus']+[80,81,82,83,90,91]

def preflight_document(digest):
    assert digest==ACTUAL_PREFLIGHT
    document=ref(PREFLIGHT,digest)
    assert bound(document)
    return document

def review(online=False):
    history,maps,published=previous()
    assert git(TREE,'rev-parse','HEAD').decode().strip()==BUILD
    assert not git(TREE,'status','--porcelain')
    assert git(TREE,'show','-s','--format=%P',BUILD).decode().split()==[ORIGINAL]
    assert git(TREE,'show','-s','--format=%P',RESTORED).decode().split()==[PUBLIC,BUILD]
    assert git(TREE,'diff','--name-status','--no-renames',ORIGINAL,BUILD).decode().splitlines()==['M\t'+ROSTER]
    assert sorted(git(TREE,'diff','--name-status','--no-renames',PUBLIC,RESTORED).decode().splitlines())==sorted(['A\t'+ALIAS,'A\t'+LEDGER])
    body=git(TREE,'show',RESTORED+':'+LEDGER)
    assert sha(body)==LEDGER_SHA
    alias=json.loads(body)
    width_alias(alias)
    corrected=git(TREE,'show',BUILD+':'+ROSTER)
    assert sha(corrected)==ROSTER_SHA and corrected==git(TREE,'show',RESTORED+':'+ALIAS)
    assert ('#[test]\n    fn '+TEST.split('::')[-1]+'()').encode() in corrected
    assert b'if unit == retained231_99958116::UNIT { 6 } else { 8 }' in corrected
    assert blobs(TREE,BUILD,maps,True)==translated(maps)
    public={**published,ALIAS:ROSTER_SHA,LEDGER:LEDGER_SHA}
    assert len(public)==924 and blobs(TREE,RESTORED,public)==public
    if online:
        operator=HERE.parents[2]
        assert not git(operator,'status','--porcelain')
        revision=git(operator,'rev-parse','HEAD').decode().strip()
        tip=git(TREE,'rev-parse','origin/account-updates').decode().strip()
        for commit in (RESTORED,BUILD,revision):
            git(TREE,'merge-base','--is-ancestor',commit,tip)
        assert not git(TREE,'diff','--name-only','--no-renames','--diff-filter=DMRTUXB',PUBLIC,tip)
        assert blobs(TREE,tip,public)==public
        operators=[str(f.relative_to(operator)) for f in HERE.glob('*.py')]
        assert len(operators)>=2 and blobs(operator,revision,operators,True)==blobs(TREE,tip,operators)
    return dict(schema='foundation-231-99958116-width-controls-review-v1',history=history,build=BUILD,
        restored=RESTORED,alias=alias,ledger=dict(path=LEDGER,sha256=LEDGER_SHA),preflight=preflight_document(ACTUAL_PREFLIGHT),
        selectors={'native':[{'name':TEST,'ignored':False}],'fleet':[]},
        active_inputs=len(maps),published_paths=993,direct_public_paths=len(public),publication_authorized=False)
