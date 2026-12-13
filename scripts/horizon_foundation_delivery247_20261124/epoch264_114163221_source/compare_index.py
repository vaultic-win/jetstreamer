"""Optional operator phase. Compare only the named E264 raw index to a verified capture."""
from pathlib import Path
import json
import os
import runpy
import stat
import struct
import sys

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / 'prior.py'))
R = runpy.run_path(str(HERE / 'review_capture.py'))
C = P['C']
START = 264 * 432000
LENGTH = 432000 * 12
CAR_BYTES = 459422737957


def rows(raw, first, last):
    assert len(raw) == LENGTH and START <= first <= last < START + 432000
    end = None
    for slot in range(first, last+1):
        offset, length = struct.unpack_from('<QI', raw, (slot-START)*12)
        if not length:
            assert not offset, 'nonzero offset on skipped slot'
            continue
        assert offset and offset + length <= CAR_BYTES, 'bad extent'
        assert end in (None, offset), 'extent discontinuity'
        end = offset + length
        yield slot, offset, length


def check(raw, finalized):
    assert C['sha'](raw) == P['INDEX_DIGEST']
    C['boundaries'](finalized)
    whole = list(rows(raw, C['BOOT']+1, C['LAST']))
    old = [x for x in whole if x[0] <= C['PREV']]
    new = whole[len(old):]
    assert old[-1][0] == C['PREV']
    assert [row[0] for row in new] == finalized, 'finalized slot mismatch'

    def counts(interval, n):
        length = sum(x[2] for x in interval)
        assert interval[-1][1] + interval[-1][2] == interval[0][1] + length
        return dict(positions=n, blocks=len(interval), skips=n-len(interval), indexed_bytes=length)

    previous = counts(old, C['PREV']-C['BOOT'])
    assert previous == C['PRIOR']
    suffix = counts(new, C['LAST']-C['PREV'])
    full = counts(whole, C['LAST']-C['BOOT'])
    assert all(full[k] == previous[k]+suffix[k] for k in full)
    return dict(strict=previous, new=suffix, full=full, first_new=new[0][0],
                first_offset=whole[0][1], suffix_offset=new[0][1],
                end_exclusive=whole[-1][1]+whole[-1][2])


def original(row):
    path = Path(row['path'])
    assert row['sha256'] == P['INDEX_DIGEST'] and row['size'] == LENGTH
    assert path == Path('/var/lib/jetstreamer/horizon264-114058310-slot-ranges-v1/epoch-264-slot-ranges.raw')
    assert path.resolve() == path

    def unchanged(s):
        assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1
        expected = dict(device=s.st_dev, inode=s.st_ino, uid=s.st_uid, gid=s.st_gid,
                        mode=stat.S_IMODE(s.st_mode), size=s.st_size, mtime_ns=s.st_mtime_ns,
                        ctime_ns=s.st_ctime_ns)
        assert all(row[k] == x for k, x in expected.items())

    unchanged(path.lstat())
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        unchanged(os.fstat(fd))
        raw = f.read(LENGTH+1)
        unchanged(os.fstat(fd))
    assert len(raw) == LENGTH and C['sha'](raw) == P['INDEX_DIGEST']
    unchanged(path.lstat())
    return raw


def compare(digest):
    assert os.geteuid() == 0
    metadata = R['review'](digest)
    path = C['CAPTURE'] / 'retrieval.json'
    raw = R['read'](path)
    assert C['sha'](raw) == digest
    capture = C['decode'](raw)
    baseline = P['basis']()
    assert C['encode'](baseline) == (HERE / 'basis.json').read_bytes()
    index = baseline['proposed_readonly_bindings'][3]
    counts = check(original(index), capture['finalized_slots'])
    for k in ('strict', 'new', 'full'):
        assert all(counts[k][key] == n for key, n in metadata[k].items())
    assert counts['first_new'] == metadata['first_new']
    return dict(schema='foundation-264-114163221-original-index-review-v1',
                retrieval=dict(path=str(path), sha256=digest), index_sha256=index['sha256'],
                candidate=capture['objects']['pinned_terminal'], terminal_blockhash=metadata['terminal_blockhash'],
                matched_finalized_slots=True, payload_bytes_read=0, source_qualified=False,
                publication_authorized=False, admission_issued=False, **counts)


if __name__ == '__main__':
    assert len(sys.argv) == 2
    print(json.dumps(compare(sys.argv[1]), indent=2, sort_keys=True))
