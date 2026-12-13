"""Metadata only. Run in a separately admitted, user-context capture service."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import time
from urllib.request import Request, urlopen

R = runpy.run_path(str(Path(__file__).resolve().with_name('review_capture.py')))
C = R['C']


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def remaining(deadline, limit):
    left = deadline - time.monotonic()
    assert left > 0, 'metadata capture deadline expired'
    return min(left, limit)


def safe_file(path):
    info = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(info.st_mode)
    assert info.st_nlink == 1 and info.st_uid == 1000 and stat.S_IMODE(info.st_mode) == 0o400
    assert info.st_size <= C['MAXIMUM_FILE_BYTES']
    return info


class Capture:
    def __init__(self, end):
        self.end = end
        self.root = C['destination'](end)
        self.deadline = time.monotonic() + C['DEADLINE_SECONDS']
        self.retained_bytes = 0

    def store(self, path, data):
        assert path.parent == self.root and len(data) <= C['MAXIMUM_FILE_BYTES']
        self.retained_bytes += len(data)
        assert self.retained_bytes <= C['MAXIMUM_TOTAL_BYTES']
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        assert safe_file(path).st_size == len(data)
        return dict(path=str(path), sha256=hashlib.sha256(data).hexdigest())

    def call(self, query):
        name = query['id']
        data = encode(query)
        qref = self.store(self.root / (name + '.request.json'), data)
        for attempt in range(2):
            try:
                wire = Request(C['RPC'], data, headers={'Content-Type': 'application/json'})
                with urlopen(wire, timeout=remaining(self.deadline, 20)) as f:
                    assert f.geturl() == C['RPC'] or f.geturl() == C['RPC'] + '/'
                    raw = f.read(C['MAXIMUM_FILE_BYTES'] + 1)
                assert len(raw) <= C['MAXIMUM_FILE_BYTES']
                reply = json.loads(raw)
                assert reply.get('result') is not None and 'error' not in reply
                break
            except (OSError, ValueError, AssertionError):
                if attempt == 1:
                    raise
                time.sleep(remaining(self.deadline, 1))
        assert reply['id'] == name and reply['jsonrpc'] == '2.0'
        result = dict(request=qref, response=self.store(self.root / (name + '.response.json'), raw))
        time.sleep(remaining(self.deadline, 1))
        return result, reply

    def authenticate(self, role):
        # Use the existing account through the versioned metadata-only CLI.
        result = subprocess.run(C['describe'](role), capture_output=True,
                                timeout=remaining(self.deadline, 45))
        assert result.returncode == 0 and len(result.stdout) <= 65536, 'metadata lookup failed'
        identity = C['object_identity'](role, json.loads(result.stdout))
        return result.stdout, identity, datetime.datetime.now(datetime.timezone.utc).isoformat()

    def metadata(self, rpc_ref):
        # A failed metadata lookup cannot invalidate a previously saved RPC capture.
        assert re.fullmatch('[a-f0-9]{64}', rpc_ref)
        assert not os.path.lexists(self.root / 'retrieval.json')
        rpc = R['review'](self.end, rpc_ref, pages_only=True)
        self.retained_bytes = sum(safe_file(entry).st_size for entry in self.root.iterdir())
        rows = {role: self.authenticate(role) for role in C['roles'](self.end)}
        objects = {}
        for role, (body, identity, captured) in rows.items():
            ref = self.store(self.root / (role + '.gcs-metadata.json'), body)
            objects[role] = dict(target=C['uri'](role), metadata=ref, identity=identity,
                                 authenticated=True, payload_bytes_read=0, captured_at=captured)
        assert R['review'](self.end, rpc_ref, pages_only=True) == rpc
        receipt = dict(rpc, schema=C['SCHEMA'], objects=objects,
                       rpc=dict(path=str(self.root / 'rpc.json'), sha256=rpc_ref),
                       authenticated_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
        remaining(self.deadline, 1)
        return self.store(self.root / 'retrieval.json', encode(receipt))

    def capture(self, phase, rpc_ref):
        assert __debug__ and os.geteuid() == 1000
        plan = C['HERE'] / f'request-{self.end}.json'
        assert plan.read_bytes() == encode(C['plan'](self.end))
        assert phase in ('rpc', 'gcs', 'all')
        assert (phase == 'gcs') == bool(rpc_ref), 'gcs needs the actual completed rpc.json SHA'
        if phase == 'gcs':
            return self.metadata(rpc_ref)
        started = datetime.datetime.now(datetime.timezone.utc).isoformat()
        assert self.root.parent.resolve() == self.root.parent
        self.root.mkdir(mode=0o700, exist_ok=False)
        assert self.root.resolve() == self.root and self.root.stat().st_uid == 1000
        assert stat.S_IMODE(self.root.stat().st_mode) == 0o700
        pages, slots = [], []
        for query in C['pages'](self.end):
            pair, response = self.call(query)
            slots.extend(C['finalized_page'](query, response))
            pages.append(pair)
        headers, boundaries = {}, {}
        for slot in C['edges'](self.end, slots):
            pair, response = self.call(C['boundary'](slot))
            headers[str(slot)] = response['result']
            boundaries[str(slot)] = dict(pair, result=response['result'])
        summary = C['assess'](self.end, slots, headers)
        receipt = dict(schema=C['RPC_SCHEMA'], source=C['RPC'], through=self.end,
                       basis_sha256=C['BASIS_SHA'], started_at=started,
                       captured_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       pages=pages, boundaries=boundaries, finalized_slots=slots,
                       summary=summary, network_metadata_only=True, payload_read=False,
                       source_qualified=False, admission_issued=False, publication_authorized=False)
        remaining(self.deadline, 1)
        rpc = self.store(self.root / 'rpc.json', encode(receipt))
        if phase == 'rpc':
            return rpc
        print(json.dumps(dict(finalized_pages=rpc), sort_keys=True), flush=True)
        return self.metadata(rpc['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--through', type=int, choices=C['ENDS'], required=True)
    parser.add_argument('--phase', required=True, choices=('rpc', 'gcs', 'all'))
    parser.add_argument('--rpc-sha')
    args = parser.parse_args()
    print(json.dumps(Capture(args.through).capture(args.phase, args.rpc_sha), sort_keys=True))
