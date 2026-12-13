"""Rehash the entire diagnostic output, including refusals; never infer causal proof."""
from pathlib import Path
import json,runpy,stat
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'runtime.py'));C=H['C'];F=H['F']
BASE={'journal-intent.json','journal.jsonl','journal-stderr.txt','journal-command.json','journal-review.json',
      'rpc-request.json','rpc-intent.json','rpc-http-response.bin','rpc-stderr.txt','rpc-command.json','rpc-response.json',
      'signed-transaction.bin','signed-message.bin','capture.json'}
OLD_IID='2402d10cd5884ddcb55eb3f7ce3473d3'
OLD_UNIT='horizon-qualify-229-99001853-retained-disk-v5.service'
DENIALS=('signature_to_trace_binding_proven','native_cause_proven','repair_selected','source_qualified',
         'replay_authorized','publication_authorized','phase_c_or_d_executed')


def take(expected_directory):
    assert H['output_identity']()==expected_directory
    out=HERE/'output';rows={};total=0
    for p in sorted(out.iterdir()):
        s=H['identity'](p)
        assert s[3:5]==[0,0] and stat.S_IMODE(s[5])==0o400
        assert s[2]<=C['DISK']
        total+=s[2];assert total<=C['DISK']
        rows[p.name]=dict(H['ref'](p),bytes=s[2],identity=s)
    assert H['output_identity']()==expected_directory
    assert {p.name for p in out.iterdir()}==rows.keys()
    return dict(directory=expected_directory,files=rows,total_bytes=total)


def bound_refs(doc,files):
    if isinstance(doc,dict):
        if set(doc)=={'path','sha256','bytes','identity'}:
            name=Path(doc['path']).name
            assert name in files and doc==files[name]
        else:
            for value in doc.values():bound_refs(value,files)
    elif isinstance(doc,list):
        for value in doc:bound_refs(value,files)


def validate(capture,admission,permit,files,documents):
    assert capture['schema']=='foundation-229-98997265-ab-capture-v1'
    assert capture['admission_sha256']==admission['sha256'] and capture['permit']==permit
    assert (capture['old_invocation'],capture['old_unit'],capture['boot'])==(OLD_IID,OLD_UNIT,H['BOOT'])
    assert (capture['slot'],capture['entry_from_parent'],capture['block_transaction_from_parent'],capture['instruction'])==(98997265,420,438,0)
    assert all(capture[k] is False for k in DENIALS)
    assert permit['issued_unix_seconds']<=capture['completed_at']<=permit['expires_unix_seconds']
    signatures=capture['verified_signatures'];assert 1<=len(signatures)<=16
    assert [r['ordinal'] for r in signatures]==list(range(len(signatures)))
    assert signatures[0]['signature']==F['SIG']
    expected=set(BASE)
    for i in range(len(signatures)):
        expected|={f'public-key-{i}.der',f'signature-{i}.bin',f'signature-{i}-stdout.txt',f'signature-{i}-stderr.txt',f'signature-{i}-verification.json'}
    assert set(files)==expected and set(documents)=={n for n in expected if n.endswith('.json')}
    assert capture==documents['capture.json']
    for key,name in [('journal','journal.jsonl'),('journal_review','journal-review.json'),('rpc_response','rpc-response.json'),('signed_wire','signed-transaction.bin')]:assert capture[key]==files[name]
    for doc in documents.values():bound_refs(doc,files)
    journal=documents['journal-intent.json']
    assert journal['boot']==H['BOOT'] and journal['invocation']==OLD_IID and journal['unit']==OLD_UNIT
    assert (journal['start_us'],journal['end_us'],journal['max_rows'],journal['raw_cap'],journal['deadline_seconds'])==(1797199609572874,1797199669629464,64,2<<20,15)
    assert journal['admission_sha256']==admission['sha256'] and journal['permit']==permit
    for name in ['journal-command.json','rpc-command.json']+[f'signature-{i}-verification.json' for i in range(len(signatures))]:
        row=documents[name];assert row['exit']==0 and row['limited'] is row['timed_out'] is False
    intent=documents['rpc-intent.json']
    assert intent['url']==F['URL'] and intent['request']==files['rpc-request.json'] and intent['admission_sha256']==admission['sha256']
    assert (intent['requests'],intent['retries'],intent['redirects'],intent['response_cap'],intent['timeout_seconds'])==(1,0,0,256<<10,20)
    assert intent['proxies'] is intent['authorization_header'] is False
    assert documents['rpc-request.json']==F['request']()
    review=documents['journal-review.json']
    assert review['signature_to_trace_binding_proven'] is False and review['canonical_parent_rows']==1 and 0<review['parent_rows']<=review['rows']<=64
    assert review['worker_rows'] and review['distinct_worker_messages']
    assert capture['program_ids'] and len(capture['program_ids'])==len(capture['instruction_accounts'])==len(capture['instruction_data_hex'])
    assert len(capture['header'])==3
    assert files['journal.jsonl']['bytes']<=2<<20 and files['rpc-http-response.bin']['bytes']<=(256<<10)+16384
    return capture


def success(admission,permit,directory,stdout):
    ledger=take(directory);files=ledger['files']
    documents={n:json.loads(H['raw'](r,64<<20)) for n,r in files.items() if n.endswith('.json')}
    capture=validate(documents['capture.json'],admission,permit,files,documents)
    assert json.loads(stdout)==files['capture.json']
    # Both scans must agree after all JSON joins and byte readbacks.
    assert take(directory)==ledger
    return ledger,capture
