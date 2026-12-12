"""Bind actual independent check authorities. This module creates no operator declaration."""
import argparse
import json
import os
from pathlib import Path
import runpy
import stat
import time

OUT=Path('/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-dec12-v1')
OLD=Path('/var/lib/jetstreamer/horizon230-99689371-original-reference-review-dec12-v3')
DRY=dict(path=str(OLD/'control/proof/accepted.json'),sha256='9ebbce71bcd75164e9e73b56ac196cb178ea830e505b9afe2e368299a2753761')
DRY_BUILD=dict(path=str(OLD/'control/build/accepted.json'),sha256='7e17d42c60c8593c78473fd9217990b43e445406be61392aed7a9726d9ba9bcd')
TARGETS=[58204261,58204264,58204265,58204267]
IID='1d77cf51874f4131bfee8d78491abc84'
RUN='/home/ubuntu/.jetstreamer-private/qualification-230-99689371-retained-v1'
FLAGS=['no_staged_or_indirect_reader','private_failed_generation_obsolete','retained_inputs_sufficient_for_reproduction',
       'replay_owner_will_not_resume_failed_generation','all_activation_sources_reviewed']

def prior(C):
    a=C['bound'](DRY);b=C['bound'](DRY_BUILD);p=a['dry_review']
    assert a['phase']=='proof' and a['unit']=='qa-foundation-230-99689371-original-reference-proof-dec12-v3.service'
    assert a['manifest']==b['manifest'] and a['artifact']==b['artifact'] and len(b['tests_passed'])==17
    assert a['pid1_success']['_PID']=='1' and a['pid1_success']['INVOCATION_ID']==a['invocation_id']
    assert a['physical_drain']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert p['selected_shards']==list(range(4)) and p['retained_passes']==1 and p['retained_input_bytes_rehashed']==20859659246
    assert p['failed_invocation']==IID and p['bytes_retired']==0 and p['disposition_authorized'] is p['publication_authorized'] is False
    return a

def facts(r,i,boot,executable_sha,staging,owner_ref,ledger_digest,now):
    assert r['schema']=='foundation-230-original-failed-scratch-review-v1'
    assert r['original_iid']==IID and r['boot_id']==boot and r['run_root']==RUN
    assert r['run_inode']==57709206 and r['work_inode']==57709242 and r['target_inode']==TARGETS[i]
    assert r['scope']==f'accounts-state/{i}' and r['scope_ledger_sha256']==ledger_digest
    assert r['qualified_binary_sha256']==executable_sha and 0<=now-r['recorded_unix_seconds']<1800
    assert r['check_only'] is True and r['disposition_authorized'] is r['publication_authorized'] is False
    assert all(r[key] is True for key in FLAGS)
    assert 'retirement_authorized_ledger_sha256' not in r and 'checked_review_sha256' not in r
    assert r['accepted_owner_roster']==owner_ref and r['reproduction_review']==DRY and r['staged_launch_review']==staging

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
    kit=C['KIT'];a=prior(C);data=a['dry_review']
    completed=C['bound'](C['ref'](kit/'control/build/accepted.json'))
    assert bundle['schema']=='foundation-230-original-checked-shard-authorities-v1'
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
        facts(r,i,a['boot_id'],completed['artifact']['sha256'],review['independent_staging'],owner_ref,data['classification_results'][str(i)]['ledger_sha256'],time.time())
    return dict(accepted_dry_proof=DRY,scope_reviews=refs,reviewed_owner_census=owner_ref)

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
    bundle=dict(schema='foundation-230-original-checked-shard-authorities-v1',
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
