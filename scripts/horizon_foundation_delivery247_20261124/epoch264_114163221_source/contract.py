"""Fixed metadata-only plan for E264. Imports perform no I/O."""
from pathlib import Path
import base64
import hashlib
import json
import re

if not __debug__:
    raise RuntimeError("Metadata checks require assertions enabled")

BOOT = 114128536
PREV = 114156709
LAST = 114163221
NEXT = 114170444
PAGE = 256
SEAM = {
    'blockHeight': 102954500, 'blockTime': 1640953877, 'parentSlot': 114156708,
    'blockhash': 'GcpAUFdRDDrsSrtuAR3iAvReQv9yD9fswMzHrBD8aUNp',
    'previousBlockhash': 'CvybSZSDbPzNJUZMzpCZa2XrhtmYjg7yZjgzmiEsDju7',
}
RPC = 'https://api.mainnet-beta.solana.com'
HEADER = dict(commitment='finalized', transactionDetails='none', rewards=False,
              maxSupportedTransactionVersion=0)
CAPTURE = Path('/home/ubuntu/.jetstreamer-private/epoch264-114163221-header-capture-dec13-v1')
BUCKET = 'mainnet-beta-ledger-us-ny5'
KEY = '114047032/hourly/'
PREFIX = f'gs://{BUCKET}/{KEY}'
PATTERN = PREFIX + 'snapshot-114*'
BASE58 = r'[1-9A-HJ-NP-Za-km-z]{32,44}'
NAMES = {
    114128536: 'snapshot-114128536-8RAsqGL6Z5sW26dJebY1BCNGswogb6wGt4eDxZm3Xfh2.tar.zst',
    114135306: 'snapshot-114135306-3tqEN2Quk6piSnbj3fdYbr5eMb6RziP5ghp27gy9qHHi.tar.zst',
    114141852: 'snapshot-114141852-LacY7qRov96jHS8ztPiskqJrq8AvTc7qzww83VpEHrd.tar.zst',
    114149276: 'snapshot-114149276-3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD.tar.zst',
    114156709: 'snapshot-114156709-9HjkCAtLR4K8Qt6fdsuPCeHvusa1nfBm9vMb6HNVa35B.tar.zst',
    114163221: 'snapshot-114163221-ABwHacggRKdhzfX8JVTtKdNpampbVfNMxiJePMW67Yr8.tar.zst',
}
PINNED = {
    BOOT: dict(generation='1641252998165930', size=15549422023,
               crc32c='vsZ2GQ==', md5='Dhe6fzL8zcFMvJ/h8PK+OQ=='),
    PREV: dict(generation='1641253010123779', size=15671678522,
               crc32c='qDzUYA==', md5='T6A+FBvVVJQDMMLIfER/Mw=='),
}
PRIOR = dict(positions=28173, blocks=26800, skips=1373, indexed_bytes=30951839983)
ROLES = dict(bootstrap=BOOT, seam=PREV, discovery=LAST, pinned_terminal=LAST)
FLAGS = dict(network_metadata_only=True, payload_read=False, source_qualified=False,
             original_index_verified=False, admission_issued=False, publication_authorized=False)
SCHEMA = 'foundation-264-114163221-finalized-capture-v1'
DEADLINE_SECONDS = 900
MAXIMUM_FILE_BYTES = 1 << 20
MAXIMUM_TOTAL_BYTES = 32 << 20


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    assert len(pairs) == len(dict(pairs)), 'duplicate JSON keys'
    return dict(pairs)


def decode(data):
    return json.loads(data, object_pairs_hook=unique)


def same(a, b):
    # Distinguish e.g. false from 0 and true from 1.
    return encode(a) == encode(b)


def listing(rows):
    assert type(rows) is list and 2 <= len(rows) <= 1000
    found = {}
    for row in rows:
        m = re.fullmatch(re.escape(PREFIX) + r'snapshot-(114[0-9]{6})-(' + BASE58 + r')\.tar\.zst', row)
        assert m, 'unexpected hourly name'
        slot = int(m[1])
        assert slot not in found, 'ambiguous hourly slot'
        found[slot] = row[len(PREFIX):]
    assert {s: n for s, n in found.items() if BOOT <= s <= LAST} == NAMES
    assert sorted(s for s in found if s > PREV)[:2] == [LAST, NEXT]
    return dict(unique_rows=len(found), first_successor=LAST, next_after_successor=NEXT,
                terminal_uri=PREFIX + NAMES[LAST])


def generation_of(value):
    assert type(value) in (int, str) and re.fullmatch('[1-9][0-9]{0,19}', str(value))
    return str(value)


def gcloud(role, generation=None):
    if role == 'listing':
        return ['gcloud', 'storage', 'ls', PATTERN, '--quiet']
    slot = ROLES[role]
    uri = PREFIX + NAMES[slot]
    if slot in PINNED:
        uri += '#' + PINNED[slot]['generation']
    elif role == 'pinned_terminal':
        uri += '#' + generation_of(generation)
    return ['gcloud', 'storage', 'objects', 'describe', uri, '--format=json', '--quiet']


def identity(role, row):
    slot = ROLES[role]
    name = KEY + NAMES[slot]
    assert row['bucket'] == BUCKET and row['name'] == name
    generation = generation_of(row['generation'])
    size = int(generation_of(row['size']))
    versions = dict(storage_url=PREFIX + NAMES[slot] + '#' + generation,
                    id=f'{BUCKET}/{name}/{generation}')
    assert versions.keys() & row.keys(), 'missing generation-qualified identity'
    for alias, expected in versions.items():
        if alias in row:
            assert row[alias] == expected, 'conflicting object identity'
    result = dict(bucket=BUCKET, name=name, generation=generation, size=size)
    for key, aliases, length in [('crc32c', ('crc32c_hash', 'crc32c'), 4),
                                  ('md5', ('md5_hash', 'md5Hash'), 16)]:
        values = {row[a] for a in aliases if a in row}
        assert len(values) == 1, 'missing or conflicting digest'
        value, = values
        raw = base64.b64decode(value, validate=True)
        assert len(raw) == length and base64.b64encode(raw).decode() == value
        result[key] = value
    if 'etag' in row:
        assert type(row['etag']) is str and row['etag']
        result['etag'] = row['etag']
        if slot == PREV:
            assert row['etag'] == 'CIPYnvXflvUCEAE='
    if slot in PINNED:
        assert all(result[k] == v for k, v in PINNED[slot].items())
    return result


def query(name, method, params):
    return dict(jsonrpc='2.0', id=name, method=method, params=params)


def pages():
    queries = []
    for a in range(PREV + 1, LAST + 1, PAGE):
        b = min(a + PAGE - 1, LAST)
        queries.append(query(f'blocks-{a}-{b}', 'getBlocks', [a, b, {'commitment': 'finalized'}]))
    return queries


def boundary(slot):
    return query(f'block-{slot}', 'getBlock', [slot, HEADER])


def response(request, row):
    assert row.keys() == {'jsonrpc', 'id', 'result'}
    assert row['jsonrpc'] == '2.0' and row['id'] == request['id']
    result = row['result']
    if request['method'] == 'getBlocks':
        a, b, _ = request['params']
        assert type(result) is list and len(result) <= b - a + 1 <= PAGE
        assert all(type(x) is int and a <= x <= b for x in result)
        assert result == sorted(set(result))
    else:
        assert request['method'] == 'getBlock' and result.keys() == SEAM.keys()
        assert all(type(result[k]) is int and result[k] > 0 for k in ('blockHeight', 'parentSlot', 'blockTime'))
        assert all(re.fullmatch(BASE58, result[k]) for k in ('blockhash', 'previousBlockhash'))
    return result


def boundaries(slots):
    assert all(type(s) is int and PREV < s <= LAST for s in slots)
    assert slots == sorted(set(slots)) and len(slots) >= 3 and slots[-1] == LAST
    return (PREV, slots[0], slots[-2], LAST)


def assess(slots, edges):
    expected = boundaries(slots)
    assert set(edges) == {str(s) for s in expected}
    seam, first, penultimate, last = (edges[str(s)] for s in expected)
    assert same(seam, SEAM)
    assert first['parentSlot'] == PREV and first['previousBlockhash'] == seam['blockhash']
    assert first['blockHeight'] == seam['blockHeight'] + 1
    assert penultimate['blockHeight'] == seam['blockHeight'] + len(slots) - 1
    assert penultimate['parentSlot'] == slots[-3]
    assert last['parentSlot'] == slots[-2] and last['previousBlockhash'] == penultimate['blockhash']
    assert last['blockHeight'] == seam['blockHeight'] + len(slots)
    new = dict(positions=LAST-PREV, blocks=len(slots), skips=LAST-PREV-len(slots))
    return dict(first_new=slots[0], penultimate=slots[-2], new=new,
                full={k: v + PRIOR[k] for k, v in new.items()}, strict=PRIOR,
                terminal_slot=LAST, terminal_blockhash=last['blockhash'], finalized=True,
                terminal_accounts_hash=NAMES[LAST].split('-')[2].split('.')[0])


def plan():
    return dict(schema='foundation-264-114163221-request-plan-v1',
                capture_dir=str(CAPTURE), deadline_seconds=DEADLINE_SECONDS,
                max_total_bytes=MAXIMUM_TOTAL_BYTES, max_file_bytes=MAXIMUM_FILE_BYTES,
                rpc=RPC, rpc_pages=pages(), header_slots=[PREV, 'slots[0]', 'slots[-2]', LAST],
                headers=[boundary(x) for x in [PREV, 'slots[0]', 'slots[-2]', LAST]],
                gcloud=[gcloud(k) for k in ('listing', 'bootstrap', 'seam', 'discovery')] +
                       [[a.replace('#1', '#{discovery.generation}') for a in gcloud('pinned_terminal', '1')]],
                payload_request_bytes=0, transfer_bytes=0, source_qualified=False,
                admission_issued=False, publication_authorized=False)
