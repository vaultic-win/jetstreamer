"""Analyze fixed Git source and pure retry retargeting. No source module is imported."""
import ast
import copy
import hashlib
import json
import runpy
import subprocess
from types import SimpleNamespace
from pathlib import Path

lineage=SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name('lineage.py'))))

TREE=Path(__file__).resolve().parents[3]
RETRY='aa84cced9c8dd0eda418059db9373fed68c250ea'
REFERENCE='6efe1247fab629189aaf59c9b7a77f8a62f4bd50'
RETRY_DIR='scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_retained_retry/'
REFERENCE_DIR='tools/epoch230-failed-scratch/review/'

def source(revision,name):
    assert revision in (RETRY,REFERENCE)
    assert name.startswith(RETRY_DIR) or name.startswith(REFERENCE_DIR)
    data=subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),'show',revision+':'+name],timeout=15)
    assert len(data)<1<<20
    return data.decode(),dict(commit=revision,path=name,sha256=hashlib.sha256(data).hexdigest())

def retry_preview(original,failure):
    text,ref=source(RETRY,RETRY_DIR+'prepare_namespace.py')
    tree=ast.parse(text)
    function=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='retarget')
    # Execute only this fixed pure transformation, never the module-level preparer or renderer.
    forbidden={'open','read','write','ref','read_bytes','run','check_output','stage_plan','operator_source'}
    for node in ast.walk(function):
        if isinstance(node,ast.Call):
            name=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else ''
            assert name not in forbidden,name
    old=lineage.V/'horizon264-114149276-retained-workerless-dec12-v1'
    kit=lineage.V/'horizon264-114149276-retained-workerless-dec12-v2'
    root=lineage.RUN.with_name('qualification-264-114149276-retained-v2')
    env=dict(copy=copy,OLDROOT=lineage.RUN,ROOT=root,OLD=old,KIT=kit,
             PROJECTION={'source_only':True},FIT={'source_only':True},ORIGINAL={'source_only':True})
    exec(compile(ast.Module(body=[function],type_ignores=[]),ref['path'],'exec'),env)
    manifest=dict(path=str(kit/'production-slot-ranges.json'),sha256='pending-namespace-qualification')
    names=dict(path=str(kit/'epoch-hashes.txt'),sha256='e84a1e1032bd8b887bfa3dbbb250340e56d89ccffe750e9e82cb2be50210fd4b')
    moved=env['retarget'](original,manifest,names,failure)
    assert moved['source']==original['source'] and moved['bootstrap_custody']==original['bootstrap_custody']
    assert moved['placement_basis']['replay_tree_bytes']==576<<30
    assert len(moved['read_only_source_bindings'])==7
    for oldrow,row in zip(original['read_only_source_bindings'],moved['read_only_source_bindings'],strict=True):
        assert {k:v for k,v in oldrow.items() if k!='destination'}=={k:v for k,v in row.items() if k!='destination'}
        assert not Path(row['path']).is_relative_to(lineage.RUN)
        assert Path(row['destination']).is_relative_to(root)
        assert not Path(row['destination']).is_relative_to(root/'scratch')
    assert all(str(lineage.RUN) not in x for x in moved['argv'])
    assert all(str(lineage.RUN) not in x for x in moved['environment'].values())
    assert '--replay-scratch='+str(root/'scratch') in moved['argv']
    return dict(source=ref,planned_root=str(root),seven_inputs_unchanged=True,
                declared_old_scratch_consumer=False,old_failure_metadata=failure,
                generated_runtime_profile=False,new_namespace_qualified=False)

def review():
    reader=lineage.Reader()
    original=reader.bound('prior_namespace_plan',lineage.pin(lineage.V/'horizon264-114149276-retained-workerless-dec12-v1/prospective-inputs.json','4e8982368cd21139a485ba946fd41376d334f86dceeeed6576a1a35b0e43b0b8'))
    failure={
        'terminal':lineage.pin(lineage.S/'terminal.json','47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26'),
        'intent':lineage.pin(lineage.S/'guard-receipts/stop-intent.json','7dac35ae51f6e74e06de23bb14217cc15de2c5add3dc785918e2b5cc9c58cc21'),
        'drain':lineage.pin(lineage.S/'guard-receipts/stop-completion.json','bd8c51037cd34c9d309e5767fae987789f2968b6ae12be3900d9e2001bfd7cb8'),
        'pid1_exit':lineage.pin(lineage.S/'exit/pid1-exit.json','d46d8e8fe3a970a4e74c21676348f92babcb8d629fb8d0b16ff01646c1ebb8e4'),
    }
    retry=retry_preview(original,failure)
    references={}
    for name in ('driver.rs','scan.rs','kernel_view.rs','inputs.py','render.py','prepare.py'):
        body,ref=source(REFERENCE,REFERENCE_DIR+name);references[name]=ref
        if name=='driver.rs':
            assert 'evidence::retained()?' in body and '20859659246' in body and 'stamps.len() == 4' in body
        elif name=='kernel_view.rs':
            assert 'PF_KTHREAD' in body and 'devtmpfs' in body and 'campaign' in body
    return dict(schema='foundation-264-reference-review-source-analysis-v1',retry=retry,
        e230_reference=dict(commit=REFERENCE,sources=references,qualification_asserted=False),
        original_metadata=reader.documents,staging_attestation_created=False,
        blockers=[
          'Current route/queue authority evidence has not been collected by this metadata-only helper.',
          'E230 dry reviewer pins E230 paths, units, classifier tests, result schema and four-input reproduction; it cannot accept E264 as-is.',
          'E264 classifier has no retained-payload verification or consumer reviewer; an E264 dry-proof adapter needs separate qualification.',
          'Seven held inputs total 26961723602 bytes; their prior hashes are recorded, current payload contents were not read.',
          'The unpacked scope additionally needs a complete authenticated bootstrap-member comparison.',
        ],bytes_retired=0,retirement_authorized=False,publication_authorized=False)

if __name__=='__main__':print(json.dumps(review(),indent=2,sort_keys=True))
