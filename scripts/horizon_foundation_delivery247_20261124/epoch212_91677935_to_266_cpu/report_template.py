"""Prepare the five updated verifier custody modules in memory only.

The source is pinned to the retained v1005 generation. The caller owns all
generation names, other phase changes, sampling and publication.
"""
import ast
import hashlib
from pathlib import Path
import re

ROOT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
OLD='v1005-custody-root-v4.py'
OP=ROOT/'unused-verifier-to-controls266-cpu-v1005-dec12-v1/operator/transition.py'
OP_SHA='f74081184bbf905eff0f2b8b448270010cf2181a4ebf1b7e9c0e135e8f0521a4'
PREVIOUS=ROOT/'unused-verifier-to-controls266-v1004-dec12-v1/operator/transition.py'
PREVIOUS_SHA='3edf561503f998c9ebad9fbbe5be959c07649e3bb243914b4104623a8671ef65'
PREVIOUS_RECEIPT='e10cadfdec1648d172b8c0e666afc5ed72ed22856ba54c10cfc68129b327d7bd'
INPUTS={
    OLD:'7fdf18d4746489bd460711eb08e121e07215b306ef15ec02be3b90eda2d42be8',
    'run-v1005-current-phases-v18.py':'ccd4f9ef80ae0d2cf805123894e2f651d17fac722cc4324239bf1431828237b3',
    'reporting-config-v1005-v3.py':'05f0f969dc982e0b1e52133fb9e2f109107061d698f2bd248fbc5d9cae005e5a',
    'accept-native-v1005-v11.py':'4544aa1ece96e3a4ef1c85a787e6000c6ab10018277f10097eca923aeac29cb7',
    'v1005-review-v15.py':'b9a4b73c580df983bbdfa45c6a18d2ff64701dd4136cf676efbdef191683d5d4',
}


def fixture(version=1005):
    assert version==1005
    sources=[]
    for name,digest in INPUTS.items():
        p=ROOT/name
        data=p.read_bytes()
        assert p.resolve(strict=True)==p and hashlib.sha256(data).hexdigest()==digest
        sources.append(data.decode())
    return tuple(sources)


def render(custody,phases,config,accept,review,*,installed_sha,old_name=OLD,new_name):
    assert __debug__ and old_name==OLD
    assert re.fullmatch('[0-9a-f]{64}',installed_sha) and int(installed_sha,16)
    assert installed_sha!=PREVIOUS_RECEIPT and new_name!=OLD
    assert re.fullmatch('[a-zA-Z0-9_-]+[.]py',new_name)
    for s,digest in zip((custody,phases,config,accept,review),INPUTS.values(),strict=True):
        assert hashlib.sha256(s.encode()).hexdigest()==digest
    # The old watcher and original control handoff still refer to the very
    # first E212 generation. The new resolver keeps those positions 2 and 3.
    assert "extra_refs['230'][2]" in phases and "extra_refs['212'][3]" in phases
    assert "e!='212'" in custody and '5c9300fa84e8' in custody
    for old,new in [(str(PREVIOUS),str(OP)),(PREVIOUS_SHA,OP_SHA),(PREVIOUS_RECEIPT,installed_sha)]:
        assert custody.count(old)==1
        custody=custody.replace(old,new)
    result=[custody]
    for s,count in ((phases,2),(config,1),(accept,1),(review,1)):
        assert s.count(OLD)==count and new_name not in s
        result.append(s.replace(OLD,new_name))
    for s in result:
        ast.parse(s)
    return tuple(result)
