"""Rebuild the capture from the exact request/response set with no network I/O."""
from pathlib import Path
import datetime
import json
import os
import re
import runpy
import stat
import sys

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / 'contract.py'))
ROOT = C['CAPTURE']


def reference(name, data):
    return dict(path=str(ROOT / name), sha256=C['sha'](data))


def assemble(fetch):
    """fetch must bind these exact request bytes and return the response bytes."""
    refs = {}
    encode = C['encode']
    plan = encode(C['plan']())
    assert plan == (HERE / 'request-plan.json').read_bytes()

    def get(name, request):
        body = encode(request)
        data = fetch(name, body)
        assert 0 < len(data) <= C['MAXIMUM_FILE_BYTES']
        refs[name] = dict(request=reference(name + '.request.json', body),
                          response=reference(name + '.response.json', data))
        return data

    rows = get('listing', C['gcloud']('listing')).decode('utf-8').splitlines()
    listing = C['listing'](rows)
    objects = {}
    for role in C['ROLES']:
        gen = objects['discovery']['generation'] if role == 'pinned_terminal' else None
        data = get(role, C['gcloud'](role, gen))
        objects[role] = C['identity'](role, C['decode'](data))
    assert C['same'](objects['discovery'], objects['pinned_terminal']), 'terminal changed'

    def rpc(query):
        raw = get(query['id'], query)
        return C['response'](query, C['decode'](raw))

    slots = [s for q in C['pages']() for s in rpc(q)]
    edges = {str(s): rpc(C['boundary'](s)) for s in C['boundaries'](slots)}
    summary = C['assess'](slots, edges)
    assert len(refs) == 35
    return dict(schema=C['SCHEMA'], plan_sha256=C['sha'](plan), rpc=C['RPC'], evidence=refs,
                listing=listing, objects=objects, finalized_slots=slots, boundaries=edges,
                summary=summary, **C['FLAGS'])


def validate(receipt, fetch):
    actual = assemble(fetch)
    times = [datetime.datetime.fromisoformat(receipt[k]) for k in ('started_at', 'captured_at')]
    assert all(x.utcoffset() == datetime.timedelta(0) for x in times)
    assert 0 <= (times[1]-times[0]).total_seconds() <= C['DEADLINE_SECONDS']
    assert C['same'](dict(actual, started_at=receipt['started_at'],
                          captured_at=receipt['captured_at']), receipt)
    return dict(actual['summary'], metadata_reviewed=True, **C['FLAGS'])


def check_directory():
    s = ROOT.lstat()
    assert ROOT.resolve() == ROOT and stat.S_ISDIR(s.st_mode)
    assert s.st_uid == 1000 and stat.S_IMODE(s.st_mode) == 0o700


def stamp(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns,
            st.st_uid, st.st_mode, st.st_nlink)


def read(path):
    assert path.parent == ROOT
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == 1000
    assert stat.S_IMODE(before.st_mode) == 0o400 and before.st_size <= C['MAXIMUM_FILE_BYTES']
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        assert stamp(before) == stamp(os.fstat(fd))
        data = f.read(C['MAXIMUM_FILE_BYTES'] + 1)
        assert len(data) == before.st_size and stamp(before) == stamp(os.fstat(fd))
    assert stamp(before) == stamp(path.lstat())
    return data


def review(digest):
    assert re.fullmatch('[0-9a-f]{64}', digest)
    check_directory()
    seen = {}

    def get(name):
        data = read(ROOT / name)
        seen[name] = len(data)
        assert sum(seen.values()) <= C['MAXIMUM_TOTAL_BYTES']
        return data

    def fetch(name, request):
        assert get(name + '.request.json') == request
        return get(name + '.response.json')

    raw = get('retrieval.json')
    assert C['sha'](raw) == digest
    verdict = validate(C['decode'](raw), fetch)
    assert {x.name for x in ROOT.iterdir()} == seen.keys()
    assert read(ROOT / 'retrieval.json') == raw
    return verdict


if __name__ == '__main__':
    assert len(sys.argv) == 2
    print(json.dumps(review(sys.argv[1]), indent=2, sort_keys=True))
