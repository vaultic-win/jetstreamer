"""Seal parent controls only after a genuine E227 worker acceptance and independent clone."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
H=runpy.run_path(str(HERE.parent/'history.py'))
Q=H['Q']
C=M['C']
ref,bound,save=(M[k] for k in ('ref','bound','save'))
REPO,REV,KIT,CONTROL=(M[k] for k in ('REPO','REV','KIT','CONTROL'))
DYNAMIC={'runtime-settings.json','recipe.json','parent-sources.json','protocol-cache-binding.json'}


def source_manifest(old):
    assert old['source_revision']=='d06ef4e717097a04cbe5f5d5d07ae8510510b52a'
    rows=sorted(old['parent_sources'],key=lambda r:r['file'])
    names={r['file'] for r in rows}
    assert len(rows)==len(names)==3539
    assert C['git_rows'](REPO,old['source_revision'],names)==rows
    group=C['source_group'](REPO,REV,names)
    C['group_fields'](group,REV)
    assert names<={r['file'] for r in group['parent_sources']}
    return group


def recipe_body(wb):
    recipe=json.loads((HERE/'recipe-template.json').read_bytes())
    C['recipe_fields'](recipe,template=True)
    recipe['worker']=wb['worker']
    recipe['worker_acceptance']=wb['worker_acceptance']
    recipe['environment']['JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256']=wb['worker']['sha256']
    recipe.update(commit=REV,tree=H['git']('rev-parse',REV+'^{tree}').decode().strip(),cwd=str(REPO))
    recipe['cargo_lock']['path']=str(REPO/'Cargo.lock')
    assert ref(REPO/'Cargo.lock')['sha256']==recipe['cargo_lock']['sha256']
    C['recipe_fields'](recipe)
    C['feature_closure']((REPO/'jetstreamer-node/Cargo.toml').read_text())
    return recipe


def prepare(revision,stage,worker,clone,report,seal):
    assert __debug__ and os.geteuid()==0
    assert HERE==M['FOLDER']/'parent' and M['OP']==H['OP'] and REPO==H['TREE'] and REV==H['REV']
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not any(stage.is_relative_to(t) for t in (H['OP'],REPO,KIT))
    assert not os.path.lexists(KIT)
    assert clone['path']==str(M['IMAGE'].parent/'custody.json') and worker['path']==C['TEMPLATE']['worker_acceptance']['path']
    assert M['NATIVE_RELEASE']==Q['RELEASE'] and M['CACHE_DONOR']==H['PARENT']
    donor=M['donor_binding'](M['CACHE_DONOR'])
    custody=bound(clone)
    M['released_fields'](custody,M['CACHE_DONOR'],donor)
    scope_cursor=M['copy_exit'](custody)
    assert custody['operator_revision']==revision and custody['source_revision']==REV
    assert custody['qualified_controls']['accepted']==Q['ACCEPTED']
    group=source_manifest(bound(donor['source_manifest']))
    checks,_=H['qualification'](Q['origin'](),revision,group['parent_sources'])
    assert custody['prefix']==checks['prefix']
    wb=M['worker_binding'](worker)
    recipe=recipe_body(wb)
    protocol=runpy.run_path(str(HERE/'retained_protocol.py'))['binding_from_receipts'](M['CACHE_DONOR'])
    deadline=Q['report'](report,Q['ACCEPTED'],time.time())
    settings=dict(checkout=str(REPO),revision=REV,source_packet=M['SOURCE'],worker=wb['worker'],worker_acceptance=wb['worker_acceptance'])
    stage.mkdir(mode=0o700)
    save(stage/'recipe.json',recipe)
    save(stage/'parent-sources.json',group)
    save(stage/'runtime-settings.json',settings)
    save(stage/'verified-worker-input.json',wb)
    save(stage/'protocol-cache-binding.json',protocol)
    paths=H['stage_files']('parent',stage,CONTROL,checks['operator_sources'])
    paths.update({n:stage/n for n in DYNAMIC})
    binding=dict(schema='foundation-227-98265248-parent-compiler-binding-v1',parent_revision=REV,
        operator_revision=revision,remote_tip_verified=checks['qualified_controls']['published_tip'],
        operator_sources=checks['operator_sources'],prefix=checks['prefix'],qualified_controls=checks['qualified_controls'],
        release=Q['RELEASE'],report_completion=report,donor_drain=M['CACHE_DONOR'],released_custody=clone,
        copy_pid1_success_cursor=scope_cursor,worker_binding=wb,source_packet=M['SOURCE'],next_routine_not_before_utc=deadline,
        maximum_seconds=M['MAXIMUM'],postexit_allowance_seconds=M['CUSTODY_ALLOWANCE'],
        controls={n:Q['pin'](CONTROL/n,ref(src)['sha256']) for n,src in sorted(paths.items())},
        metadata_files={'verified-worker-input.json':Q['pin'](CONTROL/'verified-worker-input.json',ref(stage/'verified-worker-input.json')['sha256'])},
        compiler_started=False,publication_authorized=False,replay_admitted=False)
    save(stage/'roster-binding.json',binding)
    paths.update({n:stage/n for n in ('verified-worker-input.json','roster-binding.json')})
    members=[dict(name=n,source=str(src),sha256=ref(src)['sha256'],mode=0o555 if n=='parent-link.py' else 0o444)
             for n,src in sorted(paths.items())]
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(CONTROL),members=members)
    save(stage/'deployment-plan.json',plan)
    result=H['deploy'](plan,stage,seal)
    if seal:
        subprocess.run(['/usr/bin/python3','-IB',str(CONTROL/'launch.py'),'check'],check=True)
    return dict(deployment_plan=result,sealed=seal,compiler_started=False,worker=wb['worker'],report=report,
        source_manifest=binding['controls']['parent-sources.json'],private_source=REV,operator_revision=revision)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision')
    parser.add_argument('stage',type=Path)
    for name in ('worker','clone','report'):
        parser.add_argument('--'+name,nargs=2,metavar=('PATH','SHA256'),required=True)
    parser.add_argument('--seal',action='store_true')
    args=vars(parser.parse_args())
    for name in ('worker','clone','report'):
        args[name]=dict(zip(('path','sha256'),args[name]))
    print(json.dumps(prepare(**args)))
