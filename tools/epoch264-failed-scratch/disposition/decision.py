"""Validate a separately supplied per-shard disposition decision and its completed check."""
from pathlib import Path
import runpy
import time
import re

CHECK_KIT=Path('/var/lib/jetstreamer/horizon264-114149276-original-shard-ledger-dec12-v8')
CHECK=dict(path=str(CHECK_KIT/'control/check/accepted.json'),sha256='d10881d28943346264420bcc9f1d7672130abe63826e9264411d86617ba5a951')
BUILD=dict(path=str(CHECK_KIT/'control/build/accepted.json'),sha256='d89de8cc472b4b498e232334d69ce9eb1172195df868d4227ddf5fa58d7a81e3')
RESULT=dict(path=str(CHECK_KIT/'output/check/result.json'),sha256='7c0d76a7f1509a619938e841105ea9655e8bb1b7ee231941fd830f4231135ff9')
def previous(C):
    c=C['bound'](CHECK);b=C['bound'](BUILD);d=c['checked_evidence']
    assert c['phase']=='check' and c['artifact']==b['artifact'] and c['manifest']==b['manifest']
    assert c['boot_id']==b['boot_id'] and c['physical_drain']==b['physical_drain']
    assert c['pid1_success']['INVOCATION_ID']==c['invocation_id'] and c['pid1_success']['_PID']=='1'
    assert len(b['tests_passed'])==24 and c['bytes_retired']==0
    assert c['publication_authorized'] is c['disposition_authorized'] is False
    assert d['selected_shards']==list(range(4)) and set(d['checked_ledgers'])==set(map(str,range(4)))
    assert c['result']==RESULT
    result=C['bound'](RESULT)
    assert result['acceptance']==BUILD and result['checked_evidence']==d
    for k in ('phase','unit','invocation_id','boot_id','artifact','manifest','bytes_retired','publication_authorized','disposition_authorized'):
        assert c[k]==result[k]
    assert sum(x['candidate_files'] for x in d['checked_ledgers'].values())==270247
    assert sum(x['leaf_allocated_bytes'] for x in d['checked_ledgers'].values())==376706600960
    return c

def facts(A,phase,r,s,c,build,build_ref,review,report,boot,now):
    assert re.fullmatch(r'apply-[0-3]-[0-9a-f]{16}',phase)
    i=int(phase.split('-')[1])
    assert r['schema']=='foundation-264-original-failed-scratch-review-v1'
    assert r['original_iid']==A['IID'] and r['boot_id']==boot and r['run_root']==A['RUN']
    assert r['run_inode']==64236678 and r['work_inode']==64237245
    assert r['authorized_phase']==phase
    assert r['disposition_authorized'] is True and r['check_only'] is r['publication_authorized'] is False
    assert r['checked_acceptance']==CHECK and r['retirement_authorized_ledger_sha256']==s['ledger']['sha256']==c['sha256']
    assert r['scope_ledger_sha256']==s['ledger']['sha256']
    assert r['checked_review_sha256']==s['check_review']['sha256']==c['review_sha256']
    assert r['artifact_acceptance']==build_ref
    assert r['scope']==s['scope']==f'accounts-state/{i}' and r['target_inode']==A['TARGETS'][i] and r['current_report']==report
    assert r['qualified_binary_sha256']==build['artifact']['sha256'] and all(r[k] is True for k in A['FLAGS'])
    assert r['reproduction_review']==A['DRY'] and r['staged_launch_review']==review['independent_staging']
    assert type(r['recorded_unix_seconds']) is int and 0<=now-r['recorded_unix_seconds']<1800
    assert [x['shard'] for x in review['classifications']]==list(range(4))
    return i

def validate(C,phase,owner_ref,review,report):
    A=runpy.run_path(str(C['KIT']/'authority.py'))
    d=previous(C)['checked_evidence'];i=int(phase.split('-')[1]);s=d['checked_ledgers'][str(i)]
    c=C['bound'](s['check']);r=C['bound'](owner_ref);build=C['bound'](C['ref'](C['KIT']/'control/build/accepted.json'))
    assert Path(owner_ref['path'])==A['OUT']/('review-'+owner_ref['sha256']+'.json')
    facts(A,phase,r,s,c,build,C['ref'](C['KIT']/'control/build/accepted.json'),review,report,previous(C)['boot_id'],time.time())
    A['reviewed_owner'](C,review['independent_staging'],r['accepted_owner_roster'])
    assert [x['shard'] for x in review['classifications']]==list(range(4))
    return dict(phase=phase,shard=i,checked_acceptance=CHECK,accepted_dry_proof=A['DRY'],
                accepted_dry_build=A['DRY_BUILD'],owner_decision=owner_ref,reviewed_owner_census=r['accepted_owner_roster'])
