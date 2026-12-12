"""Require both completed v3 phases and a new independent review before checking."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import stat
import time

OUT=Path('/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1')
OLD=Path('/var/lib/jetstreamer/horizon264-114149276-original-reference-review-dec12-v3')
VETO='d3c669cf9cd04a60855e04287dd84b8c'
PRIOR_IIDS=(VETO,'63df2ed48f1449a983ae8a46dc8339de')
BAD_BUILD='959ee308d61d2a86e1dfc2cbae5231b078d045b0d69ee1ef2acc1f66a561e111'
TURNOVER=dict(path='/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json',sha256='fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784')
DRY=None
DRY_BUILD=None
DRY_BINDINGS=None
TARGETS=[65244295,65244296,65244297,65244298]
IID='51bc42829c2a405aaee31939f6417dc9'
RUN='/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1'
FLAGS=['no_staged_or_indirect_reader','private_failed_generation_obsolete','retained_inputs_sufficient_for_reproduction',
       'replay_owner_will_not_resume_failed_generation','all_activation_sources_reviewed']
UNITS=['horizon-qualify-264-114149276-retained-disk-v1.service','horizon-264-114149276-retained-disk-protective-v1.service',
       'horizon-264-114149276-retained-disk-protective-v1.timer','epoch264-114149276-retained-disk-terminal-v1.service',
       'foundation-264-114149276-retained-verification-dispatch-v1.service','qa-foundation-264-114149276-retained-private-verification-v1.service',
       'foundation-264-114149276-retained-verification-collect-v1.service']


def reference(ref,phase):
    assert phase in ('proof','build')
    expected=DRY if phase=='proof' else DRY_BUILD
    assert expected is None or ref==expected
    assert type(ref) is dict and set(ref)=={'path','sha256'}
    assert ref['path']==str(OLD/'control'/phase/'accepted.json')
    digest=ref['sha256']
    assert isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
    assert digest!=BAD_BUILD


def phase(row,name):
    unit=f'qa-foundation-264-114149276-original-reference-{name}-dec12-v3.service'
    assert row['compiler_release']==TURNOVER
    assert row['phase']==name and row['unit']==unit
    iid=row['invocation_id']
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16) and iid not in PRIOR_IIDS
    event=row['pid1_success']
    assert event['_PID']=='1' and event['INVOCATION_ID']==iid and event['UNIT']==unit
    assert event['_BOOT_ID']==row['boot_id'].replace('-','')=='6d947943ee2d44eaa0b5bf86f46c9f1f' and event['__CURSOR']
    assert event['MESSAGE']==unit+': Deactivated successfully.'
    assert row['physical_drain']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert row['bytes_retired']==0 and row['disposition_authorized'] is row['publication_authorized'] is False


def invocation(C,row,m):
    phase_name=row['phase']
    d=OLD/'control'/phase_name
    assert row['result']==C['ref'](OLD/'output'/phase_name/'result.json')
    result=C['bound'](row['result'])
    assert result['admission']==C['ref'](d/'admission.json') and result['launch']==C['ref'](d/'launch.json')
    ad=C['bound'](result['admission'])
    launch=C['bound'](result['launch'])
    assert launch['admission']==result['admission']
    assert C['bound'](C['ref'](d/'release.json'))==dict(launch=result['launch'],invocation_id=row['invocation_id'])
    for k in ('invocation_id','artifact','boot_id','manifest','unit','phase','compiler_release'):
        assert result[k]==row[k],k
    assert launch['unit']==ad['unit']==row['unit'] and ad['phase']==launch['phase']==phase_name
    assert launch['owner']==dict(InvocationID=row['invocation_id'],ControlGroup='/system.slice/'+row['unit'],
        MainPID=str(result['main_pid']),AllowedCPUs='0-1',MemoryMax=str(2<<30),MemorySwapMax='0')
    assert result['main_pid']>0 and result['publication_authorized'] is result['disposition_authorized'] is False
    assert ad['publication_authorized'] is False and ad['reported_bytes_retired']==result['bytes_retired']==0
    assert ad['duration_seconds']==(780 if phase_name=='proof' else 240)
    assert ad['ram_bytes']==result['max_memory_bytes']==2<<30 and result['max_swap_bytes']==0
    assert ad['persistent_bytes']==512<<20 and ad['manifest']==row['manifest'] and ad['compiler_release']==TURNOVER
    assert ad['actor']==dict(path=str(OLD/'actor.py'),sha256=m['member_hashes']['actor.py'])
    for k in ('selection','fit','census'):
        assert result[k]==ad[k]
    s=ad['selection'];activation=m['controls_activation']
    assert s['compiled_source_count']==709 and s['release']==m['native_release']==activation['release']
    assert s['build']['sha256']==activation['acceptances']['native']
    assert s['fleet_acceptance']['sha256']==activation['acceptances']['fleet']
    report=s['report']
    match=re.fullmatch(r'/home/ubuntu/\.codex/diagnostics/horizon-foundation-seven-lane-v([0-9]+)/completion\.json',report['path'])
    assert match and int(match[1])>=1001
    assert C['bound'](report)['controls']==dict(native=s['build'],fleet=s['fleet_acceptance'])
    assert ad['fit']['cpus']==[0,1] and ad['fit']['siblings']==[64,65] and ad['fit']['registered_controller_227'] is None
    assert ad['fit']['ram_bytes']==2<<30 and ad['fit']['persistent_bytes']==512<<20
    assert 'held_and_auxiliary_ram_bytes' in ad['fit']
    if phase_name=='proof':
        assert launch['proof_plan']==row['proof_plan']==result['proof_plan']
    else:
        assert launch['proof_plan'] is ad['acceptance'] is None and result['tests_passed']==row['tests_passed']
    return ad,result


def bindings(a,b,m):
    return dict(manifest=b['manifest'],artifact=b['artifact'],revision=m['source_revision'],
                proof_iid=a['invocation_id'],build_iid=b['invocation_id'],
                native=m['native_release'],acceptances=m['controls_activation']['acceptances'])


def prior(C,dry,build):
    reference(dry,'proof');reference(build,'build')
    assert dry['sha256']!=build['sha256']
    a=C['bound'](dry);b=C['bound'](build);p=a['dry_review']
    phase(a,'proof');phase(b,'build')
    assert a['invocation_id']!=b['invocation_id'] and a['boot_id']==b['boot_id']
    assert a['manifest']==b['manifest']==C['ref'](OLD/'manifest.json')
    assert a['artifact']==b['artifact']==C['ref'](OLD/'output/build/epoch264-reference-review')
    assert b['artifact']['sha256']!='7bee5544d3d6b6be6a1f5f5b140c94e3165ef941693b993ce6e708db6095fb58'
    manifest=C['bound'](b['manifest'])
    assert DRY_BINDINGS is None or bindings(a,b,manifest)==DRY_BINDINGS
    assert manifest['schema']=='foundation-264-original-reference-review-build-v1'
    assert manifest['actual_e212_compiler_release_required'] is True and manifest['compiler_release']==TURNOVER
    assert manifest['prior_proof_reused'] is False and manifest['prior_reference_build']['sha256']==BAD_BUILD
    assert manifest['prior_failure']['v2_proof_invocation']==VETO and manifest['prior_failure']['proof_accepted'] is False
    assert manifest['controls_activation']['minimum_report_version']==1001
    assert b['tests_passed']==manifest['recipe']['tests'] and len(b['tests_passed'])==19
    assert p['selected_shards']==list(range(4)) and p['retained_passes']==1 and p['retained_input_bytes_rehashed']==26961723602
    assert p['failed_invocation']==IID and p['bytes_retired']==0 and p['disposition_authorized'] is p['publication_authorized'] is False
    assert p['schema']=='foundation-264-original-dry-reference-evidence-v1'
    assert p['live_observations']['exact_units']==UNITS
    assert p['boot_id']==a['boot_id'] and set(p['classification_results'])==set(map(str,range(4)))
    assert sum(v['candidate_files'] for v in p['classification_results'].values())==270247
    assert sum(v['leaf_allocated_bytes'] for v in p['classification_results'].values())==376706600960
    for i,v in p['classification_results'].items():
        assert v['scope']=='accounts-state/'+i and v['bytes_retired']==0
        assert v['payloads_opened'] is v['consumers_scanned'] is v['disposition_authorized'] is False
    assert p['plan']==a['proof_plan']==C['ref'](OLD/'control/proof/proof-plan.json')
    assert p['admission']==C['ref'](OLD/'control/proof/admission.json')
    ad,result=invocation(C,a,manifest);_,previous=invocation(C,b,manifest)
    assert result['admission']==p['admission'] and ad['acceptance']==result['acceptance']==build
    plan=C['bound'](p['plan'])
    for key in ('build','release','fleet_acceptance','drain','artifact','compiled_source_count'):
        assert ad['selection'][key]==previous['selection'][key]
    assert plan['admission']==p['admission'] and plan['independent_staging']==p['independent_staging']
    assert ad['census']==p['census'] and result['proof_plan']==p['plan'] and result['dry_review']==p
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
    assert DRY_BINDINGS and manifest['dry_v3_bindings']==DRY_BINDINGS
    assert manifest['controls_activation']['acceptances']==DRY_BINDINGS['acceptances']
    assert manifest['native_release']==DRY_BINDINGS['native']
    assert manifest['prior_failure']['v2_proof_invocation']==VETO
    assert review['independent_staging']!=data['independent_staging']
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
