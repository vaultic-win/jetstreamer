"""Pure producer-only width correction; original V4 verification remains authoritative."""
from pathlib import Path
import re
V=Path('/var/lib/jetstreamer')
STATE=V/'horizon231-99958116-retained-runtime-dec12-v1'
ORIGINAL=V/'horizon231-99958116-retained-launcher-dec13-v4'
ORIGINAL_SHA='7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6'
ORIGINAL_REF=dict(path=str(STATE/('dispatch-release-'+ORIGINAL_SHA+'.json')),sha256=ORIGINAL_SHA)
PRIVATE='e52553e48fd3be46d680eee16fdfed5a1753b62f'
SOURCE='tools/singleton211-launch/src/native262/foundation_roster.rs'
PAYLOAD='tools/singleton211-launch/src/native262/foundation_roster_retained231_width_v1.rs'
SOURCE_SHA='590e3f3cd18d674ed1bdc467840482de6a05ba2e3ba8fb477bda5edb30912769'
SELECTOR='native262::foundation_roster::roster_tests::retained231_99958116_quote_charges_the_four_producers_guard_and_watcher'
STEM='horizon231-99958116-width-v1028-dec13-v1-'
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_producer_width_v1/'
DONORS={'native':'1ee01be8afc44f8d73ce0c068a2134b729401429740604bb3f8cd69aeba45883',
        'fleet':'649e384b130e8983fa82ed5f49620687f7f87e80197999e24a3c603ebe47292d'}
COLLECTOR=dict(path=str(V/'horizon231-99958116-controls-v1023-dec13-v4-collector/accepted-build.json'),sha256='1915ce4e788344a65ada7e0bbb3a8112baf186a88d1f2ba16ef76036f897359f')

def ref(path,sha):
    assert Path(path).is_absolute() and re.fullmatch('[a-f0-9]{64}',sha)
    return dict(path=str(path),sha256=sha)

def pair(role,reference,new,old):
    assert role in DONORS and reference['path']==str(V/(STEM+role)/'accepted-build.json')
    assert new['source_revision']==PRIVATE and old['source_revision']=='cd11aaf27616d08e8a229750a4f1dc4b8e615c45'
    assert new['tests_passed'] is True and new['publication_authorized'] is False
    assert new['pid1_success'].startswith('s=') and re.fullmatch('[a-f0-9]{32}',new['invocation_id'])
    assert new['invocation_id']!=old['invocation_id']
    assert new['artifact']['path']==str(V/(STEM+role)/'output'/Path(old['artifact']['path']).name)
    assert re.fullmatch('[a-f0-9]{64}',new['artifact']['sha256']) and new['artifact']['sha256']!=old['artifact']['sha256']
    a,b=new['source_hashes'],old['source_hashes']
    assert set(a)==set(b) and {p for p in a if a[p]!=b[p]}=={SOURCE}
    assert a[SOURCE]==SOURCE_SHA
    for dep,rows in new['per_depfile_source_hashes'].items():
        assert dep in old['per_depfile_source_hashes'] and set(rows)==set(old['per_depfile_source_hashes'][dep])
        assert all(digest==(SOURCE_SHA if name==SOURCE else old['per_depfile_source_hashes'][dep][name]) for name,digest in rows.items())
    assert set(new['per_depfile_source_hashes'])==set(old['per_depfile_source_hashes'])
    assert set(new['additional_exact_tests'])==set(old['additional_exact_tests'])|({SELECTOR} if role=='native' else set())
    for name in old['additional_exact_tests']:
        out=new['additional_exact_tests'][name]
        assert out.splitlines().count('test '+name+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in out
    if role=='native':
        out=new['additional_exact_tests'][SELECTOR]
        assert out.splitlines().count('test '+SELECTOR+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in out
    assert 'test result: ok.' in new['suite'] and '0 failed;' in new['suite']
    return new['artifact']

def release(reference,value,old,accepted,donors):
    assert reference==ref(STATE/('producer-release-'+reference['sha256']+'.json'),reference['sha256'])
    assert value['schema']=='foundation-231-99958116-width-producer-release-v1'
    assert value['verification_release']==ORIGINAL_REF and value['original_collector']==COLLECTOR
    assert value['publication_authorized'] is value['admission_issued'] is False
    assert value['boot_id']==old['boot_id'] and value['source_revision']==PRIVATE
    assert set(value['producer_builds'])=={'native','fleet'}
    assert old['native_builds']['collector']==COLLECTOR
    for role in ('native','fleet'):
        key='roster' if role=='native' else role
        assert old['native_builds'][key]['sha256']==DONORS[role]
        artifact=pair(role,value['producer_builds'][role],accepted[role],donors[role])
        assert value['roster' if role=='native' else 'fleet']==artifact
    assert value['preserved_verification_scope']['path']==str(V/'horizon231-99958116-retained-private-verification-v1/dispatch-scope.json')
    assert value['preserved_verification_scope']['sha256']=='fe86204b0abbbf564395b4abf188fffe90d943e75772986adddad1f39bd9a426'
    assert value['preserved_verification_installation']['path']==str(V/'horizon231-99958116-retained-private-verification-v1/installation.json')
    assert value['preserved_verification_installation']['sha256']=='b2907ae95d8e7c030f1f5d4c8925fc406e3b137aa1f04aa0cd02171bf8f21d60'
    return dict(old,producer_control_release=reference,producer_roster=value['roster'],producer_fleet=value['fleet'])
