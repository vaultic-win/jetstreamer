"""Validate a separately supplied per-shard disposition decision and its completed check."""
from pathlib import Path
import runpy
import time

CHECK_KIT=Path('/var/lib/jetstreamer/horizon230-99689371-original-shard-ledger-dec12-v1')
CHECK=dict(path=str(CHECK_KIT/'control/check/accepted.json'),sha256='f8ef17efd043220c18ac29314dd359744e3e9bcef71b70aef00a4ef1f620f43a')
BUILD=dict(path=str(CHECK_KIT/'control/build/accepted.json'),sha256='87282b9a55863a3d9479f0d8a8a918a97994b64302611b8f3abd41a7ba774a11')
def previous(C):
    c=C['bound'](CHECK);b=C['bound'](BUILD);d=c['checked_evidence']
    assert c['phase']=='check' and c['artifact']==b['artifact'] and c['manifest']==b['manifest']
    assert c['boot_id']==b['boot_id'] and c['physical_drain']==b['physical_drain']
    assert c['pid1_success']['INVOCATION_ID']==c['invocation_id'] and c['pid1_success']['_PID']=='1'
    assert len(b['tests_passed'])==19 and c['bytes_retired']==0
    assert c['publication_authorized'] is c['disposition_authorized'] is False
    assert d['selected_shards']==list(range(4)) and set(d['checked_ledgers'])==set(map(str,range(4)))
    return c
def validate(C,phase,owner_ref,review,report):
    A=runpy.run_path(str(C['KIT']/'authority.py'))
    d=previous(C)['checked_evidence'];i=int(phase.split('-')[1]);s=d['checked_ledgers'][str(i)]
    c=C['bound'](s['check']);r=C['bound'](owner_ref);build=C['bound'](C['ref'](C['KIT']/'control/build/accepted.json'))
    assert Path(owner_ref['path'])==A['OUT']/('review-'+owner_ref['sha256']+'.json')
    assert r['disposition_authorized'] is True and r['check_only'] is r['publication_authorized'] is False
    assert r['checked_acceptance']==CHECK and r['retirement_authorized_ledger_sha256']==s['ledger']['sha256']==c['sha256']
    assert r['checked_review_sha256']==s['check_review']['sha256']==c['review_sha256']
    assert r['artifact_acceptance']==C['ref'](C['KIT']/'control/build/accepted.json')
    assert r['scope']==s['scope'] and r['target_inode']==A['TARGETS'][i] and r['current_report']==report
    assert r['qualified_binary_sha256']==build['artifact']['sha256'] and all(r[k] is True for k in A['FLAGS'])
    assert r['reproduction_review']==A['DRY']==d['accepted_dry_proof'] and r['staged_launch_review']==review['independent_staging']
    assert 0<=time.time()-r['recorded_unix_seconds']<1800
    A['reviewed_owner'](C,review['independent_staging'],r['accepted_owner_roster'])
    assert [x['shard'] for x in review['classifications']]==list(range(4))
    return dict(phase=phase,shard=i,checked_acceptance=CHECK,accepted_dry_proof=A['DRY'],
                owner_decision=owner_ref,reviewed_owner_census=r['accepted_owner_roster'])
