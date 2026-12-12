"""Record a composite only after both the recovery and collector have drained.

No status, upload, replay, repeated PoH or systemd mutation is performed.
The operator supplies the exact SHA-256 of the collector's drain.
"""
import json
import os
from pathlib import Path
import re
import runpy
import sys

B=runpy.run_path(str(Path(__file__).resolve().with_name('prepare.py')))
A=B['A']
P=B['P']
STATE=P['state']


def checked_drain(doc,complete,launch,iid,overlap):
    assert doc['schema']=='foundation-epoch231-99950049-recovered-verification-drain-v1'
    assert doc['completion']==complete and doc['launch']==doc['recovery_launch']==launch
    assert doc['recovery_unit']==P['unit'] and doc['boot_id']==A['BOOT_ID']
    assert doc['full_poh_invocation']==A['FAILED_IID'] and doc['full_poh']==A['FULL']
    assert doc['failure']==A['FAILURE'] and doc['strict_overlap']==overlap
    assert doc['overlap_invocation']==doc['verifier_invocation']==iid and iid!=A['FAILED_IID']
    assert doc['original_unit_succeeded'] is doc['publication_authorized'] is doc['normalization_authorized'] is False
    assert doc['overlap_unit_succeeded'] is doc['recovery_cgroup_gone'] is True
    assert doc['verifier_drained'] is doc['guarded_producer_closed'] is True
    owner=doc['collector_owner']
    assert owner['Id']==P['collect'] and owner['ControlGroup']=='/system.slice/'+P['collect']
    assert owner['AllowedCPUs']=='44' and owner['MemoryMax']==str(A['ADMIN_RAM']) and owner['MemorySwapMax']=='0'
    assert owner['ActiveState']=='active' and int(owner['MainPID'])>0
    actor=owner['InvocationID']
    assert re.fullmatch('[0-9a-f]{32}',actor) and int(actor,16) and actor not in (iid,A['INVOCATION'],A['FAILED_IID'])
    return actor


def main():
    assert os.geteuid()==0 and __debug__ and len(sys.argv)==2
    os.umask(0o077)
    _,tip=B['source_tip']()
    actor=runpy.run_path(str(STATE/'verify-private.py'))
    scope_ref,scope,release=actor['load_scope'](P)
    assert scope['actor']==A['ref'](STATE/'verify-private.py')
    assert A['file_sha'](B['HERE']/'verify_private.py')==scope['actor']['sha256']
    h=A['helper']()
    for unit in (P['unit'],P['dispatch'],P['collect']):h['drained'](unit)
    drain_ref=A['pin'](STATE/'verified-drain.json',sys.argv[1])
    drain=A['bound'](drain_ref)
    result=actor['verified_result'](P,scope_ref)
    complete,launch,iid,overlap=result
    collector_iid=checked_drain(drain,*result)
    assert drain['pid1']==A['ref'](STATE/'pid1.jsonl')
    worker=A['pid1_success'](P['unit'],iid,A['BOOT_ID'])
    assert worker['__CURSOR']==drain['pid1_success_cursor'] and worker==A['bound'](drain['pid1'])
    collector=A['pid1_success'](P['collect'],collector_iid,A['BOOT_ID'])
    assert actor['retained'](scope)==A['bound'](A['bound'](launch)['admission'])['closure']
    assert actor['verified_result'](P,scope_ref)==result
    for unit in (P['unit'],P['dispatch'],P['collect']):h['drained'](unit)
    accepted=dict(schema='foundation-epoch231-99950049-recovery-acceptance-v1',tip=tip,
        completion=complete,full_poh=A['FULL'],full_poh_invocation=A['FAILED_IID'],
        terminal=A['FINAL'],full_poh_verified=True,original_unit_succeeded=False,
        overlap_invocation=iid,overlap_positions=A['PRIOR_POSITIONS'],positions=A['POSITIONS'],
        recovery_drain=drain_ref,strict_overlap=overlap,strict_overlap_verified=True,
        collector_owner=drain['collector_owner'],collector_pid1_success=collector,
        collector_drained=True,normalization_authorized=False,publication_authorized=False)
    print(json.dumps(A['immutable'](STATE/'root-accepted-composite.json',accepted),sort_keys=True))


if __name__=='__main__':main()
