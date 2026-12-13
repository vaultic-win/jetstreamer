"""Resolve the E227 V7 source union, retaining both E256 dispatch generations."""
from pathlib import Path
import json,runpy
HERE=Path(__file__).resolve().parent
S=HERE.parent
PEER=S/'epoch227_98265248_after256_peers_v1'
R=runpy.run_path(str(S/'epoch227_98265248_combined_source_v1/render.py'))
K=R['K']
H=runpy.run_path(str(PEER/'prepare.py'))


def generated():
    data=json.loads((PEER/'predecessors.json').read_bytes())
    result={int(e):H['render'](int(e),row) for e,row in data.items()}
    for e,item in result.items():
        assert item['actor']==(PEER/f'dispatch{e}.py').read_bytes()
    return result


def composed():
    values,policy=R['with_peers'](generated())
    assert policy['expected_counts']=={'native':[380,319],'collector':[174,414],'fleet':[749,85]}
    assert policy['expected_unique_compiled']==936
    assert all(R['sha'](v.encode())==policy['paths'][k]['compiled_sha256'] for k,v in values.items())
    return values,policy
