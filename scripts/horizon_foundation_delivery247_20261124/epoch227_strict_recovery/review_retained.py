"""Read small pinned historical metadata and Git blobs only.

Never reads an executable or archive, accesses a service or observes a
running owner. No result produced here can substitute for qualification.
"""
from pathlib import Path
import hashlib
import json
import re
import runpy
import sys

B=runpy.run_path(str(Path(__file__).with_name('prepare.py')))
A=B['A']
DONOR=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/266-next-115155416/controls-union-v989-dec12-v1/prepared-kits.json',
           sha256='9b23e9bf89ef571ab3fd05edc9591d6cb11aaa79f1af92c51949066f2fb41a6a')


def review(revision):
    assert __debug__ and re.fullmatch('[0-9a-f]{40}',revision)
    closed=A['history']()
    old=A['bound'](A['OLD_RELEASE']);packet=A['bound'](DONOR)
    combined={};controls={}
    for kind,ref in old['accepted_controls'].items():
        acc=A['bound'](ref)
        launch=A['bound'](acc['launch']);admission=A['bound'](launch['admission'])
        drain=A['bound'](A['ref'](Path(ref['path']).with_name('verified-drain.json')))
        proof=B['compiler_chain'](kind,packet[kind],ref,acc,launch,admission,drain,old['source_revision'])
        assert proof==old['actual_compiler_drains'][kind]
        for test in old['required_tests'][kind]:A['test_passed'](acc,test)
        for path,sha in acc['source_hashes'].items():assert combined.setdefault(path,sha)==sha
        controls[kind]=acc
    assert len(combined)==804 and controls['collector']['artifact']==A['COMPARATOR']
    A['exact_sources'](old['source_revision'],combined)
    A['exact_sources'](revision,controls['collector']['source_hashes'])
    # The new recovery actor must be included exactly in the proposed union.
    assert A['git']('show',revision+':'+A['SOURCE'])==(B['HERE']/'verify_private.py').read_bytes()
    native_source=A['git']('show',revision+':'+B['REGISTRY']).decode()
    assert A['NATIVE_TEST'].split('::')[-1] in native_source
    targets=A['git']('diff','--name-only',old['source_revision'],revision).decode().splitlines()
    differences=sorted(set(targets)&set(combined))
    # git diff detects filemode changes as well as content changes.
    differences=[path for path in differences if hashlib.sha256(A['git']('show',revision+':'+path)).hexdigest()!=combined[path]]
    A['validate_terminal'](A['bound'](A['FINAL']))
    full=A['bound'](A['FULL']['completion']);A['validate_full_completion'](full,closed)
    drain=A['bound'](A['FULL']['drain'])
    assert drain['completion']==A['FULL']['completion'] and drain['verifier_invocation']==full['verifier_invocation']==A['POH_IID']
    assert drain['verifier_drained'] is True and drain['publication_authorized'] is False
    assert full['stdout']==A['ref'](full['stdout']['path']) and full['stderr']==A['ref'](full['stderr']['path'])
    A['exact_poh'](Path(full['stdout']['path']).read_text())
    assert drain['pid1']==A['ref'](drain['pid1']['path'])
    pid1=json.loads(Path(drain['pid1']['path']).read_text())
    A['pid1_fields'](pid1,A['phase']('poh')['unit'],A['POH_IID'],drain['boot_id'])
    assert pid1['__CURSOR']==drain['pid1_success_cursor']
    doc=A['bound'](A['FAILURE'])
    rows=[json.loads(line) for line in Path(doc['journal']['path']).read_text().splitlines()]
    messages=[row['MESSAGE'] for row in rows if row.get('_SYSTEMD_INVOCATION_ID')==A['FAILED_IID']
              and row['MESSAGE'].startswith('subprocess.TimeoutExpired:')]
    assert len(messages)==1 and all(token in messages[0] for token in
        (A['COMPARATOR']['path'],A['COMPARE'],A['OLD_PLAN_SHA'],'1710 seconds'))
    profile=A['bound'](A['PROFILE'])
    retained=json.loads(A['git']('show',revision+':jetstreamer-node/src/epoch227_checkpoint/retained_98257605-checkpoints.json'))
    assert profile['semantic_contract']['observed_retained_checkpoints']==retained
    assert retained['98217355']['next_write_version']==A['RAW_FIRST']
    assert retained['98249569']['next_write_version']==A['RAW_NEXT']
    for row in retained.values():A['checkpoint'](row)
    return dict(checked_revision=revision,historical_revision=old['source_revision'],
        original_sources_verified=len(combined),original_comparator_sources_unchanged=len(controls['collector']['source_hashes']),
        prior_map_changed_paths=differences,old_failure=A['FAILURE'],original_full=A['FULL'],terminal=A['FINAL'],
        previous_comparator=A['COMPARATOR'],actor_sha256=A['file_sha'](B['HERE']/'verify_private.py'),
        original_poh_iid=A['POH_IID'],original_failed_iid=A['FAILED_IID'],checkpoint_fields=len(A['FIELDS']),
        original_raw_start=A['RAW_FIRST'],original_raw_end=A['RAW_NEXT'],actual_new_qualification=False,
        service_started=False,strict_verified=False,publication_authorized=False)


if __name__=='__main__':
    assert len(sys.argv)==2
    print(json.dumps(review(sys.argv[1]),sort_keys=True,indent=2))
