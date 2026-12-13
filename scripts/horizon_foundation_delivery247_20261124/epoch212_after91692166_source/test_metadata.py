"""Offline tests. All future page/header and GCS results are synthetic."""
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
K = runpy.run_path(str(HERE / 'capture_headers.py'))
R = K['R']
C = K['C']
B = C['BASIS']


def model(end):
    docs = {}
    root = C['destination'](end)

    def put(name, data):
        key = str(root / name)
        docs[key] = copy.deepcopy(data)
        return dict(path=key, sha256=sha256(K['encode'](data)).hexdigest())

    def pair(query, data):
        return dict(request=put(query['id'] + '.request.json', query),
                    response=put(query['id'] + '.response.json',
                                 dict(jsonrpc='2.0', id=query['id'], result=data)))

    slots, pairs = [], []
    for query in C['pages'](end):
        lo, hi, _ = query['params']
        result = [s for s in range(lo, hi + 1) if s % 499 == 0 or s in C['CHECKPOINTS']]
        slots.extend(result)
        pairs.append(pair(query, result))
    hashes = {slot: f'model-{slot}' for slot in slots}
    headers = {str(C['PREV']): copy.deepcopy(B['prefix']['terminal_header'])}
    for slot in [slots[0], *C['checkpoints'](end)]:
        at = slots.index(slot)
        headers[str(slot)] = dict(blockHeight=81896401 + at,
                                  parentSlot=slots[at - 1] if at else C['PREV'],
                                  blockhash=hashes[slot],
                                  previousBlockhash=hashes[slots[at - 1]] if at else
                                  B['prefix']['terminal_header']['blockhash'])
    boundaries = {key: dict(pair(C['boundary'](int(key)), data), result=data)
                  for key, data in headers.items()}
    rpc = dict(schema=C['RPC_SCHEMA'], source=C['RPC'], through=end, basis_sha256=C['BASIS_SHA'],
               pages=pairs, boundaries=boundaries, finalized_slots=slots,
               summary=C['assess'](end, slots, headers), network_metadata_only=True,
               payload_read=False, source_qualified=False, admission_issued=False,
               publication_authorized=False)
    objects = {}
    for role in C['roles'](end):
        row = C['OBJECTS'][role]
        metadata = dict(bucket=row['bucket'], name=row['name'], generation=row['generation'],
                        size=str(row['size']), crc32c_hash=row['crc32c'], md5_hash=row['md5'],
                        storage_url=C['uri'](role))
        objects[role] = dict(target=C['uri'](role), metadata=put(role+'.gcs-metadata.json', metadata),
                             identity=C['object_identity'](role, metadata), authenticated=True,
                             payload_bytes_read=0)
    capture = dict(rpc, schema=C['SCHEMA'], objects=objects, authenticated_at='model',
                   rpc=put('rpc.json', rpc))
    return capture, docs, lambda ref: copy.deepcopy(docs[ref['path']])


class Contract(unittest.TestCase):
    def test_targets_and_contiguous_requests(self):
        for target, pages, size, last, count in [(91699179, 15, 7013, 91699167, 3),
                                                  (91720454, 57, 28288, 91720167, 6)]:
            request = C['plan'](target)
            self.assertEqual(K['encode'](request), (HERE / f'request-{target}.json').read_bytes())
            self.assertEqual(len(request['pages']), pages)
            self.assertEqual(len(request['objects']), count)
            self.assertEqual(len(request['headers']), count)
            self.assertEqual(request['pages'][0]['params'][:2], [91692167, 91692666])
            self.assertEqual(request['pages'][-1]['params'][:2], [last, target])
            self.assertEqual(request['new_positions'], size)
            self.assertEqual(request['full_positions'], 56625 + size)
            for args in request['objects']:
                self.assertEqual(args[:4], ['gcloud', 'storage', 'objects', 'describe'])
                self.assertIn('#', args[4])
        for bad in (91692166, 91699178, 91706305, 91720455, 91751825):
            with self.assertRaises(AssertionError):
                C['plan'](bad)

    def test_synthetic_pages_and_authenticated_join(self):
        for end in C['ENDS']:
            receipt, docs, read = model(end)
            rpc = read(receipt['rpc'])
            self.assertGreater(rpc['summary']['first_new'], 91692167)
            self.assertFalse(R['validate'](end, rpc, read, True)['source_qualified'])
            result = R['validate'](end, receipt, read)
            self.assertFalse(result['source_qualified'])
            self.assertTrue(result['original_index_comparison_required'])
            self.assertEqual(result['full_blocks'] + result['full_skips'], result['full_positions'])
            for argument, flag in ((rpc, False), (receipt, True)):
                with self.assertRaises(AssertionError):
                    R['validate'](end, argument, read, flag)
            docs[receipt['rpc']['path']]['pages'].pop()
            with self.assertRaises(AssertionError):
                R['validate'](end, receipt, read)

    def test_all_generation_aliases(self):
        for role, row in C['OBJECTS'].items():
            _, docs, _ = model(91720454)
            normal = docs[str(C['destination'](91720454) / (role + '.gcs-metadata.json'))]
            raw = dict(bucket=row['bucket'], name=row['name'], generation=int(row['generation']),
                       size=row['size'], id=f"{row['bucket']}/{row['name']}/{row['generation']}",
                       crc32c=row['crc32c'], md5Hash=row['md5'])
            self.assertEqual(C['object_identity'](role, raw), C['object_identity'](role, normal))
            for key in (raw | normal).keys():
                with self.subTest(role=role, key=key), self.assertRaises(AssertionError):
                    C['object_identity'](role, {**raw, **normal, key: 'x'})
            for key in ['id', 'crc32c', 'md5Hash']:
                bad = raw.copy()
                del bad[key]
                with self.assertRaises(AssertionError):
                    C['object_identity'](role, bad)
            for val in [True, None, 1.2, '３３３']:
                with self.assertRaises(AssertionError):
                    C['object_identity'](role, dict(raw, size=val))

    def test_malformed_pages_and_requests(self):
        for case in ('id', 'delete', 'duplicate', 'range', 'transaction', 'float', 'commitment'):
            receipt, docs, read = model(91720454)
            rpc = read(receipt['rpc'])
            pair = rpc['pages'][0]
            page = docs[pair['response']['path']]
            if case == 'id':
                page['id'] = 'wrong'
            if case == 'delete':
                rpc['pages'].pop()
            if case == 'duplicate':
                page['result'] *= 2
            if case == 'range':
                page['result'][0] = 91692166
            if case == 'transaction':
                docs[rpc['boundaries']['91706305']['request']['path']]['params'][1]['transactionDetails'] = 'full'
            if case == 'float':
                page['result'][0] = float(page['result'][0])
            if case == 'commitment':
                docs[pair['request']['path']]['params'][2]['commitment'] = 'processed'
            with self.subTest(case=case), self.assertRaises((AssertionError, ValueError)):
                R['validate'](91720454, rpc, read, True)

    def test_header_rules_at_all_four_checkpoints(self):
        receipt, docs, read = model(91720454)
        rpc = read(receipt['rpc'])
        headers = {s: row['result'] for s, row in rpc['boundaries'].items()}
        slots = rpc['finalized_slots']
        for key in headers:
            for field in ['parentSlot', 'blockHeight', 'transactions', 'rewards']:
                bad = copy.deepcopy(headers)
                bad[key][field] = ['unexpected'] if field in ('transactions', 'rewards') else 0
                with self.assertRaises(AssertionError):
                    C['assess'](91720454, slots, bad)
        bad = copy.deepcopy(headers)
        bad[str(slots[0])]['previousBlockhash'] = 'another-seam'
        with self.assertRaises(AssertionError):
            C['assess'](91720454, slots, bad)
        for target in C['CHECKPOINTS']:
            bad = [x for x in slots if x != target]
            with self.assertRaises((ValueError, AssertionError)):
                C['assess'](91720454, bad, headers)

    def test_denies_authority_and_unchecked_objects(self):
        for key in ['publication_authorized', 'admission_issued', 'payload_read', 'source_qualified']:
            r, _, read = model(91699179)
            rpc = read(r['rpc'])
            rpc[key] = True
            with self.assertRaises(AssertionError):
                R['validate'](91699179, rpc, read, True)
        r, docs, read = model(91720454)
        r['objects']['checkpoint-91713367']['authenticated'] = False
        with self.assertRaises(AssertionError):
            R['validate'](91720454, r, read)

    def test_deadline_and_import_are_inert(self):
        with patch('time.monotonic', return_value=10):
            self.assertEqual(K['remaining'](11, 45), 1)
            with self.assertRaises(AssertionError):
                K['remaining'](10, 45)
        with patch('subprocess.run', side_effect=AssertionError('process')), \
             patch('urllib.request.urlopen', side_effect=AssertionError('network')):
            for name in ('capture_headers', 'review_capture', 'contract'):
                path = HERE / (name + '.py')
                ast.parse(path.read_text())
                runpy.run_path(str(path))

    def test_pinned_prefix_and_exact_alias(self):
        self.assertEqual(B['prefix']['raw_end_exclusive'], 92150856689)
        self.assertEqual(B['prefix']['car_end_exclusive'], 61151135096)
        self.assertEqual(B['prefix']['exclusions'], [91638123, 91647491, 91659980, 91686820])
        self.assertEqual(B['prefix']['compact_correction']['matching_key'], 91751825)
        self.assertEqual(len(B['prefix']['checkpoint_obligations']), 9)
        self.assertEqual(sum(x['size'] for x in B['prior']['held_inputs']), 16367277715)
        self.assertEqual(B['prior']['guard_after_producer']['ExecMainStatus'], '1')
        self.assertEqual(B['prefix']['positions'] % 8, 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
