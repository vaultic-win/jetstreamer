"""Offline independent metadata validation. Never opens original indexes or payloads."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import stat

C = runpy.run_path(str(Path(__file__).resolve().with_name('contract.py')))


def validate(end, receipt, reader, pages_only=False):
    schema = C['RPC_SCHEMA'] if pages_only else C['SCHEMA']
    assert receipt['schema'] == schema and receipt['source'] == C['RPC']
    assert type(receipt['through']) is int and receipt['through'] == end
    assert receipt['basis_sha256'] == C['BASIS_SHA']
    assert receipt['network_metadata_only'] is True
    for key in ('payload_read', 'source_qualified', 'admission_issued', 'publication_authorized'):
        assert receipt[key] is False
    root = C['destination'](end)
    if pages_only:
        assert not {'objects', 'rpc', 'authenticated_at'} & receipt.keys()
    else:
        assert receipt['rpc']['path'] == str(root / 'rpc.json')
        original = reader(receipt['rpc'])
        expected = dict(receipt, schema=C['RPC_SCHEMA'])
        for key in ('objects', 'rpc', 'authenticated_at'):
            del expected[key]
        assert json.dumps(original, sort_keys=True) == json.dumps(expected, sort_keys=True)
        assert set(receipt['objects']) == set(C['roles'](end))
        for role, row in receipt['objects'].items():
            assert row['target'] == C['uri'](role) and row['authenticated'] is True
            assert type(row['payload_bytes_read']) is int and row['payload_bytes_read'] == 0
            assert row['metadata']['path'] == str(root / (role + '.gcs-metadata.json'))
            assert C['object_identity'](role, reader(row['metadata'])) == row['identity']

    def response(pair, query):
        for key in ('request', 'response'):
            assert pair[key]['path'] == str(root / (query['id'] + '.' + key + '.json'))
        assert json.dumps(reader(pair['request']), sort_keys=True) == json.dumps(query, sort_keys=True)
        v = reader(pair['response'])
        assert v['jsonrpc'] == '2.0' and v['id'] == query['id']
        assert 'error' not in v and v['result'] is not None
        return v

    slots = []
    for pair, query in zip(receipt['pages'], C['pages'](end), strict=True):
        slots.extend(C['finalized_page'](query, response(pair, query)))
    assert slots == receipt['finalized_slots']
    expected = C['edges'](end, slots)
    assert set(receipt['boundaries']) == {str(slot) for slot in expected}
    headers = {}
    for slot in expected:
        pair = receipt['boundaries'][str(slot)]
        data = response(pair, C['boundary'](slot))
        assert data['result'] == pair['result']
        headers[str(slot)] = data['result']
    summary = C['assess'](end, slots, headers)
    assert json.dumps(summary, sort_keys=True) == json.dumps(receipt['summary'], sort_keys=True)
    return dict(summary, source_qualified=False, publication_authorized=False,
                original_index_comparison_required=True, closure_recheck_required=True)


def review(end, digest, pages_only=False):
    root = C['destination'](end)
    assert root.resolve() == root and root.stat().st_uid == 1000
    assert stat.S_IMODE(root.stat().st_mode) == 0o700
    assert re.fullmatch('[a-f0-9]{64}', digest)
    sizes = {}

    def read(ref):
        path = Path(ref['path'])
        assert path.parent == root and path.resolve() == path
        s = path.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == 1000
        assert stat.S_IMODE(s.st_mode) == 0o400 and s.st_size <= C['MAXIMUM_FILE_BYTES']
        assert path.name not in sizes
        sizes[path.name] = s.st_size
        assert sum(sizes.values()) <= C['MAXIMUM_TOTAL_BYTES']
        b = path.read_bytes()
        assert path.lstat() == s and hashlib.sha256(b).hexdigest() == ref['sha256']
        return json.loads(b)

    name = 'rpc.json' if pages_only else 'retrieval.json'
    receipt = read(dict(path=str(root / name), sha256=digest))
    validate(end, receipt, read, pages_only)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--through', type=int, choices=C['ENDS'], required=True)
    parser.add_argument('digest')
    parser.add_argument('--pages-only', action='store_true')
    args = parser.parse_args()
    result = review(args.through, args.digest, args.pages_only)
    print(json.dumps(dict(summary=result['summary'], source_qualified=False,
                          authenticated_gcs_checked=not args.pages_only,
                          original_index_comparison_required=True, publication_authorized=False),
                     indent=2, sort_keys=True))
