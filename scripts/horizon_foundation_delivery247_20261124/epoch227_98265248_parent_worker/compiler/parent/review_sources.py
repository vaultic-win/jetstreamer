"""Compare the historical source list and every new input to local, unprivileged Git objects."""
import json
import os
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
H=P['H']


def review(tip):
    assert __debug__ and os.geteuid()!=0
    previous=json.load(sys.stdin)
    group=P['source_manifest'](previous)
    revision=H['git']('rev-parse','HEAD').decode().strip()
    ops=H['verify_sources'](tip,revision,group['parent_sources'])
    assert len(H['stage_files']('parent',None,None,ops))==21
    worker=runpy.run_path(str(HERE.parent/'worker/prepare.py'))['rows']()
    assert H['verify_sources'](tip,revision,worker,ops)==ops
    req=runpy.run_path(str(HERE/'source_watches.py'))['REQUIRED_REGULAR']
    assert req<={r['file'] for r in group['parent_sources']}
    assert all(H['ref'](H['OP']/v)['sha256']==ops[str(v)] for v in H['files']('parent').values())
    return dict(revision=revision,tip=tip,worker_sources=len(worker),parent_sources=len(group['parent_sources']),
          parent_manifest_digest=H['sha'](json.dumps(group['parent_sources'],sort_keys=True,separators=(',',':')).encode()),
          operator_files=len(ops),operator_sha256=H['sha'](json.dumps(ops,sort_keys=True,separators=(',',':')).encode()),
          private_source=H['REV'],private_source_aliases=7,publication_checked=False)


if __name__=='__main__':
    assert len(sys.argv)==2
    print(json.dumps(review(sys.argv[1]),sort_keys=True))
