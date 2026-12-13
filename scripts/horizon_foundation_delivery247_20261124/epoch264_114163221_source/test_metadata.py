"""Offline E264 tests. Synthetic future rows stay in memory."""
from pathlib import Path
import copy
import runpy
import struct
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
I = runpy.run_path(str(HERE / 'compare_index.py'))
P, C, R = (I[k] for k in ('P', 'C', 'R'))
B = runpy.run_path(str(HERE / 'budget.py'))
PREV, LAST = C['PREV'], C['LAST']
SLOTS = [s for s in range(PREV+1, LAST+1) if s != PREV+1 and (s % 7 != 0 or s == LAST)]
EXCEPTIONS = (AssertionError, ValueError, TypeError, KeyError, AttributeError)


def header(slot):
    if slot == PREV:
        return dict(C['SEAM'])
    n = SLOTS.index(slot)
    parent = SLOTS[n-1] if n else PREV
    return dict(parentSlot=parent, blockHeight=C['SEAM']['blockHeight']+n+1,
                blockhash='D'*43 if slot == LAST else 'C'*43 if n else 'B'*43,
                previousBlockhash='C'*43 if n else C['SEAM']['blockhash'],
                blockTime=C['SEAM']['blockTime']+n+1)


def object_row(role):
    slot = C['ROLES'][role]
    pin = C['PINNED'].get(slot, dict(generation='2', size=123, crc32c='AAAAAA==',
                                     md5='AAAAAAAAAAAAAAAAAAAAAA=='))
    name = C['KEY'] + C['NAMES'][slot]
    return dict(bucket=C['BUCKET'], name=name, generation=pin['generation'], size=str(pin['size']),
                crc32c=pin['crc32c'], md5Hash=pin['md5'],
                id=C['BUCKET'] + '/' + name + '/' + pin['generation'])


def listing():
    rows = [C['PREFIX']+x for x in C['NAMES'].values()]
    return rows + [C['PREFIX']+'snapshot-114170444-'+'B'*43+'.tar.zst']


def fetch(name, request):
    q = C['decode'](request)
    if name == 'listing':
        return ('\n'.join(listing())+'\n').encode()
    if name in C['ROLES']:
        return C['encode'](object_row(name))
    if q['method'] == 'getBlocks':
        a, b, _ = q['params']
        slots = [s for s in SLOTS if a <= s <= b]
        result = slots
    else:
        result = header(q['params'][0])
    return C['encode'](dict(jsonrpc='2.0', id=q['id'], result=result))


def fixture():
    return dict(R['assemble'](fetch), started_at='2026-12-13T00:00:00+00:00',
                captured_at='2026-12-13T00:01:00+00:00')


class Prior(unittest.TestCase):
    def test_basis_authenticates_real_closure(self):
        result = P['basis']()
        self.assertEqual(C['encode'](result), (HERE/'basis.json').read_bytes())
        self.assertEqual(result['strict']['positions'], 28173)
        self.assertEqual(len(result['expected_checkpoints']), 5)
        self.assertEqual(result['strict']['raw_write_end_exclusive'], 183083200142)
        self.assertIsNone(result['terminal_generation'])
        self.assertFalse(result['publication_authorized'])

    def test_historical_dispatch_and_strict_cannot_be_skipped(self):
        v = P['V']
        for ref, key, value in [(v['H']['FAILURE'], 'admission_issued', True),
                                (v['DRAIN264'], 'dispatch_success', False),
                                (v['STRICT264'], 'raw_write_end_exclusive', 183083200142),
                                (v['FULL264'], 'positions', 20740),
                                (v['RECONCILED264'], 'worker_invocation', ''),
                                (v['LAUNCH264'], 'admission', None)]:
            def read(r):
                row = P['read'](r)
                if r == ref:
                    row[key] = value
                return row
            with self.subTest(key=key), self.assertRaises(EXCEPTIONS):
                P['closure'](read)

    def test_seven_distinct_existing_inputs(self):
        def mutate(ref):
            v = P['read'](ref)
            if ref == P['PROFILE']:
                v['readonly_bindings'][0]['inode'] += 1
            return v
        with self.assertRaises(AssertionError):
            P['basis'](mutate)

    def test_historical_budget_has_no_capacity_credit(self):
        report = B['forecast'](P['basis']())
        self.assertEqual(C['encode'](report), (HERE/'budget-review.json').read_bytes())
        self.assertEqual(report['tree_forecasts_bytes'], dict(
            recent_slope=768157337366, anchored_max=808357696886, proportional_stress=889700091682))
        self.assertTrue(all(m < 0 for m in report['candidates'][0]['margin_bytes'].values()))
        self.assertEqual(report['candidates'][-1]['incremental_home_bytes'], 938584571904)
        self.assertEqual(report['reclamation_credited_bytes'], 0)
        self.assertIsNone(report['selected_tree_bytes'])


class Future(unittest.TestCase):
    def test_plan_spans_exact_suffix(self):
        self.assertEqual(C['encode'](C['plan']()), (HERE/'request-plan.json').read_bytes())
        pages = C['pages']()
        spans = [s for q in pages for s in range(q['params'][0], q['params'][1]+1)]
        self.assertEqual(len(pages), 26)
        self.assertEqual(spans, list(range(PREV+1, LAST+1)))
        self.assertTrue(all(q['params'][2] == {'commitment':'finalized'} for q in pages))
        self.assertEqual(C['HEADER']['transactionDetails'], 'none')
        self.assertFalse(C['HEADER']['rewards'])

    def test_synthetic_metadata_success_keeps_qualification_pending(self):
        packet = fixture()
        out = R['validate'](packet, fetch)
        self.assertEqual(len(packet['evidence']), 35)
        self.assertEqual(out['full']['positions'], 34685)
        self.assertEqual(out['new']['positions'], 6512)
        self.assertEqual(out['first_new'], PREV+2)
        self.assertEqual(out['full']['blocks'], 26800+len(SLOTS))
        self.assertIs(out['source_qualified'], False)
        self.assertIs(out['original_index_verified'], False)

    def test_listing_rejects_earlier_new_duplicate_and_wrong_slot(self):
        rows = listing()
        for bad in [rows[:-1], rows[1:], rows+[rows[0]],
                    rows+[rows[-1].replace('114170444', '114157000')],
                    rows+[rows[-1].replace('114170444', '114163221')],
                    [x.replace('114047032', '114047033') for x in rows]]:
            with self.assertRaises(AssertionError):
                C['listing'](bad)

    def test_raw_and_normalized_gcs_identity(self):
        for role in C['ROLES']:
            row = object_row(role)
            expected = C['identity'](role, row)
            row['storage_url'] = f"gs://{row['bucket']}/{row['name']}#{row['generation']}"
            row['crc32c_hash'] = row.pop('crc32c')
            row['md5_hash'] = row.pop('md5Hash')
            row.pop('id')
            self.assertEqual(C['identity'](role, row), expected)

    def test_gcs_missing_conflicting_or_wrong_identity(self):
        row = object_row('seam')
        for k, v in [('generation', '01'), ('bucket', ''), ('size', True), ('name', ''),
                     ('crc32c_hash', 'AAAAAA=='), ('md5_hash', 'A'), ('etag', ''),
                     ('storage_url', 'gs://different'), ('id', None), ('md5Hash', None)]:
            bad = dict(row)
            if v is None:
                bad.pop(k)
            else:
                bad[k] = v
            with self.subTest(k=k), self.assertRaises(EXCEPTIONS):
                C['identity']('seam', bad)

    def test_generation_recheck_rejects_mutation(self):
        def mismatch(name, body):
            if name == 'pinned_terminal':
                return C['encode'](dict(object_row(name), size=9999))
            return fetch(name, body)
        with self.assertRaises(AssertionError):
            R['assemble'](mismatch)

    def test_invalid_pages(self):
        q = C['pages']()[0]
        good = C['decode'](fetch(q['id'], C['encode'](q)))
        for result in [[PREV], [PREV+2, PREV+2], [PREV+3, PREV+2], [True], [LAST], None]:
            with self.assertRaises(EXCEPTIONS):
                C['response'](q, dict(good, result=result))
        for bad in [dict(good, error='busy'), dict(good, id='x'), dict(good, jsonrpc='1')]:
            with self.assertRaises(AssertionError):
                C['response'](q, bad)
        with self.assertRaises(AssertionError):
            C['decode']('{"id":"x","id":"y"}')

    def test_both_header_joins(self):
        edges = {str(s):header(s) for s in C['boundaries'](SLOTS)}
        for s in C['boundaries'](SLOTS):
            for k in ['blockHeight', 'parentSlot', 'previousBlockhash']:
                if k == 'previousBlockhash' and s == SLOTS[-2]:
                    continue
                mutated = copy.deepcopy(edges)
                mutated[str(s)][k] = 'H'*43 if k == 'previousBlockhash' else 1
                with self.assertRaises(AssertionError):
                    C['assess'](SLOTS, mutated)
        with self.assertRaises(AssertionError):
            C['assess'](SLOTS[:10]+SLOTS[11:], edges)

    def test_cannot_include_transaction_bodies(self):
        q = C['boundary'](LAST)
        good = C['decode'](fetch(q['id'], C['encode'](q)))
        for k in ('transactions', 'rewards', 'signatures'):
            with self.assertRaises(AssertionError):
                C['response'](q, dict(good, result=dict(good['result'], **{k: ['body']})))

    def test_receipt_cannot_claim_unperformed_work(self):
        packet = fixture()
        for k, value in [('source_qualified', True), ('payload_read', 0), ('evidence', {}),
                         ('finalized_slots', SLOTS[1:]), ('admission_issued', True),
                         ('captured_at', '2026-12-13T01:00:00+00:00')]:
            with self.subTest(k=k), self.assertRaises(AssertionError):
                R['validate'](dict(packet, **{k:value}), fetch)


class Index(unittest.TestCase):
    def test_synthetic_raw_extent_failures(self):
        raw = bytearray(I['LENGTH'])
        base = (PREV-I['START'])*12
        struct.pack_into('<QI', raw, base, 20, 10)
        struct.pack_into('<QI', raw, base+24, 30, 5)
        self.assertEqual(list(I['rows'](raw, PREV, PREV+2)), [(PREV,20,10), (PREV+2,30,5)])
        for start, n in [(0, 1), (1, 0), (31, 5), (29, 1), (I['CAR_BYTES'], 1)]:
            struct.pack_into('<QI', raw, base+12, start, n)
            with self.assertRaises(AssertionError):
                list(I['rows'](raw, PREV, PREV+2))
        with self.assertRaises(AssertionError):
            I['check'](raw, SLOTS)

    def test_synthetic_full_raw_and_replaced_slot(self):
        raw = bytearray(I['LENGTH'])
        old = list(range(PREV-26799, PREV+1))
        offset = 1000
        for slot in old + SLOTS:
            n = (30951839983//26800 if slot < PREV else
                 30951839983-26799*(30951839983//26800) if slot == PREV else 300)
            struct.pack_into('<QI', raw, (slot-I['START'])*12, offset, n)
            offset += n
        # Synthetic bytes are injected only here. The production digest remains pinned.
        with patch.dict(I['P'], INDEX_DIGEST=C['sha'](raw)):
            result = I['check'](raw, SLOTS)
            self.assertEqual(result['full']['indexed_bytes'], 30951839983+300*len(SLOTS))
            with self.assertRaises(AssertionError):
                I['check'](raw, [PREV+1]+SLOTS[1:])


if __name__ == '__main__':
    unittest.main()
