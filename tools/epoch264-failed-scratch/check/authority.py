"""Bind actual independent check authorities. This module creates no operator declaration."""
import argparse
import json
import os
from pathlib import Path
import runpy
import stat
import time

OUT=Path('/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1')
OLD=Path('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v2')
BUILD_REF=dict(path=str(OLD/'control/build/accepted.json'),sha256='959ee308d61d2a86e1dfc2cbae5231b078d045b0d69ee1ef2acc1f66a561e111')
MANIFEST_REF=dict(path=str(OLD/'manifest.json'),sha256='698e2c3163410f115784ec9e917b2f7bc56101f9d56a425f9a106d27e880fb83')
ARTIFACT=dict(path=str(OLD/'output/build/epoch264-reference-review'),sha256='7bee5544d3d6b6be6a1f5f5b140c94e3165ef941693b993ce6e708db6095fb58')
TURNOVER=dict(path='/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json',sha256='fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784')
DRY_REV='c2b40c0c8b6cc69a09db9f0c390fb4f9e0210aec'
# These two runtime references are generated from the authenticated operator inputs.
DRY=None
DRY_BUILD=None
TARGETS=[65244295,65244296,65244297,65244298]
IID='51bc42829c2a405aaee31939f6417dc9'
RUN='/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1'
FLAGS=['no_staged_or_indirect_reader','private_failed_generation_obsolete','retained_inputs_sufficient_for_reproduction',
       'replay_owner_will_not_resume_failed_generation','all_activation_sources_reviewed']

def reference(ref,phase):
    assert phase in ("proof","build")
    assert type(ref) is dict and set(ref)=={'path','sha256'}
    assert ref['path']==str(OLD/'control'/phase/'accepted.json')
    digest=ref['sha256']
    assert isinstance(digest,str) and len(digest)==64 and all(c in '0123456789abcdef' for c in digest) and int(digest,16)
    if phase=='build':assert ref==BUILD_REF
    else:assert digest!=BUILD_REF['sha256']

def phase(row,name):
    unit=f'qa-foundation-264-114149276-original-reference-{name}-dec12-v2.service'
    assert row['compiler_release']==TURNOVER
    assert row['phase']==name and row['unit']==unit
    iid=row['invocation_id'];assert len(iid)==32 and set(iid)<=set('0123456789abcdef') and iid!='0'*32
    event=row['pid1_success']
    assert event['_PID']=='1' and event['INVOCATION_ID']==iid and event['UNIT']==unit
    assert event['_BOOT_ID']==row['boot_id'].replace('-','') and event['__CURSOR']
    assert event['MESSAGE']==unit+': Deactivated successfully.'
    assert row['physical_drain']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert row['bytes_retired']==0 and row['disposition_authorized'] is row['publication_authorized'] is False

def prior(C,dry,build):
    reference(dry,'proof');reference(build,'build')
    a=C['bound'](dry);b=C['bound'](build);p=a['dry_review']
    phase(a,'proof');phase(b,'build')
    assert a['invocation_id']!=b['invocation_id']
    assert a['manifest']==b['manifest']==C['ref'](OLD/'manifest.json')==MANIFEST_REF
    assert a['artifact']==b['artifact']==ARTIFACT
    assert a['boot_id']==b['boot_id'] and b['artifact']['path']==str(OLD/'output/build/epoch264-reference-review')
    manifest=C['bound'](b['manifest'])
    assert manifest['source_revision']==DRY_REV and manifest['actual_e212_compiler_release_required'] is True
    assert manifest['native_release']['sha256']=='b6f3856fc3a875cac9d405f95f5f75fa3142a9917f9840f289c646231c8e7783'
    assert manifest['schema']=='foundation-264-original-reference-review-build-v1'
    assert b['tests_passed']==manifest['recipe']['tests'] and len(b['tests_passed'])==19
    assert p['selected_shards']==list(range(4)) and p['retained_passes']==1 and p['retained_input_bytes_rehashed']==26961723602
    assert p['failed_invocation']==IID and p['bytes_retired']==0 and p['disposition_authorized'] is p['publication_authorized'] is False
    assert p['schema']=='foundation-264-original-dry-reference-evidence-v1'
    assert p['boot_id']==a['boot_id'] and set(p['classification_results'])==set(map(str,range(4)))
    assert sum(v['candidate_files'] for v in p['classification_results'].values())==270247
    assert sum(v['leaf_allocated_bytes'] for v in p['classification_results'].values())==376706600960
    for i,v in p['classification_results'].items():
        assert v['scope']=='accounts-state/'+i and v['bytes_retired']==0
        assert v['payloads_opened'] is v['consumers_scanned'] is v['disposition_authorized'] is False
    assert p['plan']==a['proof_plan']==C['ref'](OLD/'control/proof/proof-plan.json')
    assert p['admission']==C['ref'](OLD/'control/proof/admission.json')
    assert a['result']==C['ref'](OLD/'output/proof/result.json')
    ad=C['bound'](p['admission']);plan=C['bound'](p['plan']);result=C['bound'](a['result'])
    assert ad['acceptance']==result['acceptance']==build
    assert ad['manifest']==result['manifest']==MANIFEST_REF
    assert ad['compiler_release']==result['compiler_release']==TURNOVER
    assert ad['unit']==result['unit']==a['unit'] and ad['phase']==result['phase']=='proof'
    previous=C['bound'](b['result'])
    assert previous['invocation_id']==b['invocation_id'] and previous['artifact']==ARTIFACT
    assert result['fit']==ad['fit'] and result['selection']==ad['selection']
    for key in ('build','release','fleet_acceptance','drain','artifact','compiled_source_count'):
        assert ad['selection'][key]==previous['selection'][key]
    assert ad['selection']['compiled_source_count']==704
    assert ad['selection']['release']==manifest['native_release']
    assert ad['selection']['fleet_acceptance']['sha256']=='7c273964244c3fb610e23b912a0897708972848d245276b52d6991504fafa7e3'
    assert ad['fit']['cpus']==[20,21] and ad['fit']['siblings']==[84,85] and ad['fit']['registered_controller_227'] is None
    assert result['artifact']==ARTIFACT and result['boot_id']==a['boot_id'] and result['invocation_id']==a['invocation_id']
    assert plan['admission']==result['admission']==p['admission'] and plan['independent_staging']==p['independent_staging']
    assert ad['census']==result['census']==p['census'] and result['proof_plan']==p['plan'] and result['dry_review']==p
    assert plan['classifier_build']==manifest['original_compiler_acceptance']
    assert [v['shard'] for v in plan['classifications']]==list(range(4))
    for v in plan['classifications']:
        i=v['shard'];acceptance=v['acceptance']
        assert Path(acceptance['path'])==Path(manifest['original_compiler_acceptance']['path']).parents[1]/f'classify-{i}/accepted.json'
        assert C['bound'](acceptance)['classification']==p['classification_results'][str(i)]
    return a

def facts(r,i,boot,executable_sha,staging,owner_ref,ledger_digest,now,dry):
    assert r['schema']=='foundation-264-original-failed-scratch-review-v1'
    assert r['original_iid']==IID and r['boot_id']==boot and r['run_root']==RUN
    assert r['run_inode']==64236678 and r['work_inode']==64237245 and r['target_inode']==TARGETS[i]
    assert r['scope']==f'accounts-state/{i}' and r['scope_ledger_sha256']==ledger_digest
    assert r['qualified_binary_sha256']==executable_sha and 0<=now-r['recorded_unix_seconds']<1800
    assert r['check_only'] is True and r['disposition_authorized'] is r['publication_authorized'] is False
    assert all(r[key] is True for key in FLAGS)
    assert 'retirement_authorized_ledger_sha256' not in r and 'checked_review_sha256' not in r
    assert r['accepted_owner_roster']==owner_ref and r['reproduction_review']==dry and r['staged_launch_review']==staging

def reviewed_owner(C,staging_ref,owner_ref):
    staging=C['bound'](staging_ref)
    owner=C['bound'](owner_ref)
    assert owner['schema']=='foundation-active-capacity-census-v1'
    sources=staging['inventory']['native_owner_guard_auxiliary_and_retained_mounts']['sources']
    views=[C['bound'](row) for row in sources]
    assert any(v.get('source_census')==owner_ref and v.get('owner_invocations')==staging['owner_invocations']
               and v.get('boot_id')==staging['boot_id'] and v.get('report')==staging['current_report']
               and v.get('native_release')==staging['native_release'] for v in views)

def validate(C,bundle,review):
    assert __debug__
    kit=C['KIT'];a=prior(C,DRY,DRY_BUILD);data=a['dry_review']
    manifest=C['config']()
    assert manifest['accepted_dry_proof']==DRY and manifest['previous_reviewer_acceptance']==DRY_BUILD
    completed=C['bound'](C['ref'](kit/'control/build/accepted.json'))
    assert bundle['schema']=='foundation-264-original-checked-shard-authorities-v1'
    assert bundle['accepted_check_build']==C['ref'](kit/'control/build/accepted.json')
    assert bundle['accepted_dry_proof']==DRY and bundle['independent_staging']==review['independent_staging']
    assert review['classifications'] and [row['shard'] for row in review['classifications']]==list(range(4))
    assert OUT.resolve(strict=True)==OUT
    m=OUT.lstat();assert stat.S_ISDIR(m.st_mode) and (m.st_dev,m.st_uid,m.st_gid,stat.S_IMODE(m.st_mode))==(66305,0,0,0o700)
    owner_ref=bundle['reviewed_owner_census']
    reviewed_owner(C,review['independent_staging'],owner_ref)
    refs=bundle['scope_reviews'];assert set(refs)==set(map(str,range(4)))
    for i in range(4):
        ref=refs[str(i)];assert Path(ref['path'])==OUT/('review-'+ref['sha256']+'.json')
        r=C['bound'](ref)
        facts(r,i,a['boot_id'],completed['artifact']['sha256'],review['independent_staging'],owner_ref,data['classification_results'][str(i)]['ledger_sha256'],time.time(),DRY)
    return dict(accepted_dry_proof=DRY,accepted_dry_build=DRY_BUILD,scope_reviews=refs,reviewed_owner_census=owner_ref)

def verify(C,authority_ref,review):
    result=validate(C,C['bound'](authority_ref),review)
    return dict(result,check_authority_set=authority_ref)

def compose(args):
    assert __debug__ and os.geteuid()==0
    C=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
    assert Path(__file__).resolve()==C['KIT']/'authority.py'
    def pair(values):return dict(zip(('path','sha256'),values,strict=True))
    inputs=C['bound'](pair(args.review_inputs))
    refs={}
    for values in args.scope_review:
        ref=pair(values);r=C['bound'](ref)
        i=r['scope'].removeprefix('accounts-state/')
        assert i in ('0','1','2','3') and i not in refs
        refs[i]=ref
    bundle=dict(schema='foundation-264-original-checked-shard-authorities-v1',
                accepted_check_build=C['ref'](C['KIT']/'control/build/accepted.json'),accepted_dry_proof=DRY,
                independent_staging=inputs['independent_staging'],reviewed_owner_census=pair(args.owner_census),scope_reviews=refs)
    validate(C,bundle,inputs)
    assert args.output.is_absolute() and args.output.parent.resolve(strict=True)==args.output.parent
    print(json.dumps(C['write'](args.output,bundle)))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--review-inputs',nargs=2,required=True)
    ap.add_argument('--owner-census',nargs=2,required=True)
    ap.add_argument('--scope-review',nargs=2,action='append',required=True)
    ap.add_argument('--output',type=Path,required=True)
    compose(ap.parse_args())
