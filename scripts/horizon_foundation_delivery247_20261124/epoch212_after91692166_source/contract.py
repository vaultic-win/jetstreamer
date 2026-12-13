"""Closed E212 request set. Import only reads the adjacent checked-in basis."""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
BASIS_SHA = "605d8a3975f1f83706715467498eeec2dc9c7b0e7644b7ace32e5273269a7e25"
if not __debug__:
    raise RuntimeError("Assertions must remain enabled")
raw = (HERE / 'basis.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == BASIS_SHA
BASIS = json.loads(raw)
PREV = 91692166
FIRST = 91635542
ENDS = (91699179, 91720454)
CHECKPOINTS = (91699179, 91706305, 91713367, 91720454)
assert list(CHECKPOINTS) == BASIS['checkpoint_candidates']
RPC = 'https://api.mainnet-beta.solana.com'
HEADER = dict(commitment='finalized', transactionDetails='none', rewards=False,
              maxSupportedTransactionVersion=0)
OBJECTS = BASIS['gcs_metadata_candidates']
DEADLINE_SECONDS = 900
MAXIMUM_FILE_BYTES = 1 << 20
MAXIMUM_TOTAL_BYTES = 32 << 20
RPC_SCHEMA = 'foundation-212-after91692166-finalized-pages-v1'
SCHEMA = 'foundation-212-after91692166-finalized-capture-v1'


def checkpoints(end):
    assert type(end) is int and end in ENDS
    return tuple(s for s in CHECKPOINTS if s <= end)


def roles(end):
    return ('bootstrap', 'seam', *(f'checkpoint-{s}' for s in checkpoints(end)))


def destination(end):
    assert end in ENDS
    return Path(f'/home/ubuntu/.jetstreamer-private/epoch212-after91692166-to-{end}-headers-dec13-v1')


def uri(role):
    row = OBJECTS[role]
    return f"gs://{row['bucket']}/{row['name']}#{row['generation']}"


def describe(role):
    return ['gcloud', 'storage', 'objects', 'describe', uri(role), '--format=json', '--quiet']


def request(name, method, params):
    return dict(jsonrpc='2.0', id=name, method=method, params=params)


def pages(end):
    assert end in ENDS
    return [request(f'blocks-{a}-{b}', 'getBlocks', [a, b, {'commitment': 'finalized'}])
            for a in range(PREV + 1, end + 1, 500) for b in (min(a + 499, end),)]


def boundary(slot):
    return request(f'block-{slot}', 'getBlock', [slot, HEADER.copy()])


def edges(end, slots):
    assert len(slots) >= 2 and slots[-1] == end and PREV < slots[0] < CHECKPOINTS[0]
    return (PREV, slots[0], *checkpoints(end))


def plan(end):
    return dict(schema='foundation-212-after91692166-request-v1', through=end,
                capture=str(destination(end)), source=RPC, basis_sha256=BASIS_SHA,
                objects=[describe(role) for role in roles(end)], pages=pages(end),
                headers=[boundary(s) for s in (PREV, '$FIRST_FINALIZED', *checkpoints(end))],
                first_finalized_rule='First result in concatenated validated finalized pages',
                new_positions=end - PREV, full_positions=end - FIRST + 1,
                max_file_bytes=MAXIMUM_FILE_BYTES, max_total_bytes=MAXIMUM_TOTAL_BYTES,
                max_seconds=DEADLINE_SECONDS, new_snapshot_bytes=0,
                publication_authorized=False, admission_issued=False)


def object_identity(role, row):
    expected = OBJECTS[role]
    bucket, name = expected['bucket'], expected['name']
    assert row['bucket'] == bucket and row['name'] == name
    for key in ('generation', 'size'):
        val = row[key]
        assert type(val) is int or (type(val) is str and val.isascii() and val.isdecimal())
        assert int(val) == int(expected[key])
    aliases = {'storage_url': uri(role), 'id': f"{bucket}/{name}/{expected['generation']}"}
    assert aliases.keys() & row.keys()
    for key, value in aliases.items():
        if key in row:
            assert row[key] == value, 'conflicting object identity'
    for keys, field in [(('crc32c_hash', 'crc32c'), 'crc32c'), (('md5_hash', 'md5Hash'), 'md5')]:
        assert set(keys) & row.keys()
        for key in keys:
            if key in row:
                assert row[key] == expected[field], 'conflicting object hash'
    return dict(expected, etag=row.get('etag'))


def finalized_page(query, response):
    assert response['jsonrpc'] == '2.0' and response['id'] == query['id'] and 'error' not in response
    a, b, _ = query['params']
    value = response['result']
    assert type(value) is list and len(value) <= b - a + 1
    assert all(type(slot) is int and a <= slot <= b for slot in value)
    assert value == sorted(set(value))
    return value


def assess(end, slots, headers):
    assert all(type(s) is int and PREV < s <= end for s in slots)
    assert slots == sorted(set(slots))
    assert set(headers) == {str(s) for s in edges(end, slots)}
    seam = headers[str(PREV)]
    assert seam == BASIS['prefix']['terminal_header'], 'predecessor header changed'
    for h in headers.values():
        assert all(type(h[k]) is int for k in ('blockHeight', 'parentSlot'))
        assert all(type(h[k]) is str and h[k] for k in ('blockhash', 'previousBlockhash'))
        assert not h.get('transactions') and not h.get('rewards')
    first = headers[str(slots[0])]
    assert first['parentSlot'] == PREV and first['previousBlockhash'] == seam['blockhash']
    assert first['blockHeight'] == seam['blockHeight'] + 1
    counts = {}
    for slot in checkpoints(end):
        at = slots.index(slot)
        assert at > 0
        header = headers[str(slot)]
        assert header['parentSlot'] == slots[at - 1]
        assert header['blockHeight'] == seam['blockHeight'] + at + 1
        if str(slots[at - 1]) in headers:
            assert header['previousBlockhash'] == headers[str(slots[at - 1])]['blockhash']
        counts[str(slot)] = at + 1
    return dict(first_new=slots[0], new_positions=end - PREV, new_blocks=len(slots),
                new_skips=end - PREV - len(slots), full_positions=end - FIRST + 1,
                full_blocks=49400 + len(slots), full_skips=7225 + end - PREV - len(slots),
                checkpoint_block_counts=counts, terminal_blockhash=headers[str(end)]['blockhash'],
                finalized=True, index_comparison_pending=True)
