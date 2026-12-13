"""Qualified corrected producer pair; immutable V4 verification stays separate."""
from pathlib import Path
import hashlib,json,os,re,runpy
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C']
W=runpy.run_path(str(HERE/'width_contract.py'))
I=runpy.run_path(str(HERE/'operator_io.py'))

def original():
    value=I['read'](W['ORIGINAL_REF'])
    for name,digest in value['operator_hashes'].items():
        assert I['ref'](W['ORIGINAL']/name)['sha256']==digest
    return runpy.run_path(str(W['ORIGINAL']/'controls.py')),value

def verify_release(reference,value):
    old_controls,old=original();h=old_controls['common']()
    assert runpy.run_path(str(HERE/'after_trigger.py'))['verify_release'](old_controls,W['ORIGINAL_REF'],old)==(W['ORIGINAL_REF'],old)
    accepted={role:I['read'](r) for role,r in value['producer_builds'].items()}
    donors={role:I['read'](old['native_builds']['roster' if role=='native' else role]) for role in ('native','fleet')}
    combined=W['release'](reference,value,old,accepted,donors)
    assert value['operator_hashes'].keys()==set(T['OPERATOR_FILES'])
    revision=value['operator_revision'];assert re.fullmatch('[a-f0-9]{40}',revision)
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    h['git']('merge-base','--is-ancestor',revision,tip)
    h['git']('merge-base','--is-ancestor',W['PRIVATE'],tip)
    for name,digest in value['operator_hashes'].items():
        path=HERE/name;assert I['ref'](path)['sha256']==digest
        assert h['git']('show',revision+':'+W['PACKAGE']+name)==path.read_bytes()==h['git']('show',tip+':'+W['PACKAGE']+name)
    # The corrected private canonical file is published as a dedicated alias;
    # existing public foundation_roster.rs and all V4 artifacts remain untouched.
    assert hashlib.sha256(h['git']('show',W['PRIVATE']+':'+W['SOURCE'])).hexdigest()==W['SOURCE_SHA']
    assert hashlib.sha256(h['git']('show',tip+':'+W['PAYLOAD'])).hexdigest()==W['SOURCE_SHA']
    assert value['alias']['sha256']=='017c71de98c32da9333c9a442ccfa88d303be1cb7bb660d35b500b8e7620fe2c'
    alias=I['read'](value['alias'])
    assert alias['private']==W['PRIVATE'] and alias['sha256']==W['SOURCE_SHA'] and alias['alias']==W['PAYLOAD'] and alias['selector']==W['SELECTOR']
    assert hashlib.sha256(h['git']('show',tip+':scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_width/width-alias.json')).hexdigest()==value['alias']['sha256']
    for role,b in accepted.items():
        assert b['artifact']==I['ref'](b['artifact']['path'])
        old_controls['build_chain'](h,value['producer_builds'][role],b,old['boot_id'],role)
    nr=I['read'](value['native_release'])
    assert value['native_release']['path']==str(W['V']/(W['STEM']+'native')/'native-roster-release.json')
    assert nr['build']==value['producer_builds']['native'] and nr['roster']==value['roster'] and nr['source_revision']==W['PRIVATE']
    assert nr['publication_authorized'] is nr['producer_admitted'] is False
    assert accepted['native']['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']==accepted['fleet']['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']
    registry=I['read'](accepted['fleet']['native_registry_test_prerequisite'])
    assert accepted['fleet']['native_registry_test_prerequisite']['path']==str(W['V']/(W['STEM']+'fleet')/'native-registry-tests.json')
    assert registry['native_acceptance']==value['producer_builds']['native'] and registry['native_release']==value['native_release']
    assert registry['source_revision']==registry['native_source_revision']==W['PRIVATE'] and registry['native_launch']==accepted['native']['launch']
    assert registry['compiled_input_count']==len(accepted['native']['source_hashes'])==341
    assert W['SELECTOR'] in registry['selectors'] and len(registry['selectors'])==169
    assert registry['fleet_test_execution_claimed'] is False
    for key,name in [('preserved_verification_scope','dispatch-scope.json'),('preserved_verification_installation','installation.json')]:
        assert I['ref'](C['VERIFY']/name)==value[key]
    return W['ORIGINAL_REF'],combined

def producer_release(digest):
    assert re.fullmatch('[a-f0-9]{64}',digest)
    reference=W['ref'](C['STATE']/('producer-release-'+digest+'.json'),digest)
    return verify_release(reference,I['read'](reference))
