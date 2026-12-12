"""Read only pinned control receipts, the original captured journals and Git blobs."""
from pathlib import Path
import json
import re
import runpy
import sys

B=runpy.run_path(str(Path(__file__).resolve().with_name('prepare.py')))
A=B['A']
DONOR=A['pin'](A['AUDIT']/'266-next-115155416/controls-union-v989-dec12-v1/prepared-kits.json',
               '9b23e9bf89ef571ab3fd05edc9591d6cb11aaa79f1af92c51949066f2fb41a6a')
BASE=A['pin'](A['AUDIT']/'229-next-98994104/controls-fifth-v995-dec12-v2/sealed-kits.json',
              '4606f2fe60edac9defaf67309b4acfb4051d921c4f6426dd31f9bdca28b18270')


def compilers(packet_ref,records,revision):
    packet=A['bound'](packet_ref)
    evidence={}
    for kind,reference in records.items():
        record=A['bound'](reference)
        launch=A['bound'](record['launch']);admission=A['bound'](launch['admission'])
        drain=A['bound'](A['ref'](Path(reference['path']).with_name('verified-drain.json')))
        proof=B['compiler_chain'](kind,packet[kind],reference,record,launch,admission,drain,revision)
        evidence[kind]=dict(acceptance=reference,sources=len(record['source_hashes']),
                            invocation=proof['invocation_id'],pid1_success=proof['pid1_success_cursor'])
    return evidence


def review(revision):
    assert __debug__ and re.fullmatch('[0-9a-f]{40}',revision)
    closed=A['history']()
    keep,tests=A['retained_sources'](revision)
    old=A['bound'](A['OLD_RELEASE'])['native_builds']
    historic=compilers(DONOR,dict(native=old['roster'],collector=old['collector'],fleet=old['fleet']),A['ORIGINAL_BUILD'])
    current=compilers(BASE,A['BASE_ACCEPTED'],A['CURRENT_BASE'])
    actor=A['git']('show',revision+':'+A['SOURCE'])
    assert actor==(B['HERE']/'verify_private.py').read_bytes()
    registry=A['git']('show',revision+':'+A['REGISTRY'])
    assert A['SOURCE'].encode() in registry and A['NATIVE_TEST'].split('::')[-1].encode() in registry
    for name in ('FAILED_IID','BOOT_ID','RAW_FIRST','RAW_NEXT'):
        assert str(A[name]).encode() in actor
    for name in ('FAILURE','ORIGINAL','FINAL','LAUNCH','COMPARATOR','PROFILE','FULL'):
        assert A[name]['sha256'].encode() in registry and A[name]['sha256'].encode() in actor
    for name in ('FIT','HELPER','PROJECTOR'):
        assert A['ref'](A[name]['path'])==A[name]
    assert (A['git']('show',revision+':'+A['OLD_SOURCE'])==
            Path(A['OLD_ACTOR']['path']).read_bytes())
    assert A['ref'](A['PRIOR_STATE']/'launch.json')==A['bound'](A['PRIOR_DRAIN'])['recovery_launch']
    elapsed=(Path(A['PRIOR_PROOF']['path']).stat().st_mtime_ns-
             (A['PRIOR_STATE']/'launch.json').stat().st_mtime_ns)/1e9
    return dict(checked_revision=revision,original_qualified=historic,base_qualified=current,
        preserved_base_and_reader_paths=len(keep),new_registration_path=A['REGISTRY'],original_paths=804,
        required_test_counts={k:len(v) for k,v in tests.items()},new_native_test=A['NATIVE_TEST'],
        old_failure=A['FAILURE'],original_full=A['FULL'],terminal=closed['terminal'],
        previous_comparator=A['COMPARATOR'],actor_sha256=A['file_sha'](B['HERE']/'verify_private.py'),
        original_failed_iid=A['FAILED_IID'],checkpoint_fields=len(A['FIELDS']),
        raw_start=A['RAW_FIRST'],raw_end=A['RAW_NEXT'],previous_strict_positions=15114,
        previous_recovery_receipt_span_seconds=elapsed,new_strict_positions=A['PRIOR_POSITIONS'],
        comparison_timeout_seconds=A['TIMEOUT']-90,service_timeout_seconds=A['TIMEOUT'],
        actual_new_qualification=False,service_started=False,strict_verified=False,publication_authorized=False)


if __name__=='__main__':
    assert len(sys.argv)==2
    print(json.dumps(review(sys.argv[1]),sort_keys=True,indent=2))
