"""Tie every deployed module to published sources, including the E212 staged-control bridge."""
from pathlib import Path
import ast
import hashlib
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
KIT=Path('/var/lib/jetstreamer/horizon227-98265248-retained-workerless-dec13-v2')
S=Path('scripts/horizon_foundation_delivery247_20261124')
NEW=S/'epoch227_98265248_namespace_after253'
OLD=S/'epoch227_98265248_namespace'
GUARD=S/'epoch227_98265248_guard_after253'
BASE='5f6e51effb96345feb473d5c5ae1fbbac8c0416f'
RETRY=('publication.py','capacity.py','contract.py','selection.py','alias.py','lineage.py',
       'fixture.py','fixture_eof.py','handoff.py','worker_exec_probe.py','mount_namespace.py',
       'parent_compatibility.py','epoch212_presence.rs.blob')
REUSE=('previous-scope.json','recipe-template.json','source-preparation.json','guard_proof.py')
BRIDGE=('bridge.py','history.py')
B=runpy.run_path(str((HERE if HERE==KIT else HERE.parents[2]/GUARD)/'bridge.py'))
PLACEMENT={38,39,40,41}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def sources():
    return {folder/name for folder,names in ((NEW,RETRY),(OLD,REUSE),(GUARD,BRIDGE),(B['SOURCE'],B['ORIGINAL']))
            for name in names}


def render(blobs):
    assert set(blobs)==sources()
    bridge={k.name:v for k,v in blobs.items() if k.parent==B['SOURCE']}
    files={k.name:v for k,v in blobs.items() if k.parent!=B['SOURCE']}
    files.update(B['render'](bridge,PLACEMENT))
    assert len(files)==len(blobs)
    for name,raw in files.items():
        assert Path(name).name==name and raw
        if name.endswith('.py'):
            ast.parse(raw,name)
    return files


def published(revision,tip,q,directory):
    assert directory in (KIT,HERE)
    git=q['git']
    for prev,latest in ((B['REVISION'],BASE),(BASE,revision),(revision,tip)):
        git('merge-base','--is-ancestor',prev,latest)
    raw={k:git('show',revision+':'+str(k)) for k in sources()}
    original={str(k):digest(v) for k,v in raw.items() if k.parent!=NEW}
    q['blobs'](BASE,original)
    manifest={str(k):digest(v) for k,v in raw.items()}
    q['blobs'](tip,manifest)
    generated=render(raw)
    if directory==KIT:
        assert all((KIT/k).read_bytes()==v for k,v in generated.items())
        q['sealed'](KIT)
    else:
        assert all((directory.parents[2]/k).read_bytes()==v for k,v in raw.items())
    return dict(original=manifest,deployed={k:digest(v) for k,v in generated.items()})
