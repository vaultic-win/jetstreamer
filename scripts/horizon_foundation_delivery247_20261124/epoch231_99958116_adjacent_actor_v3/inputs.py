"""Join the sealed V2 evidence to the exact retained parent without replacing any file."""
from pathlib import Path
import json
import os
import re
import runpy
import stat
import subprocess

if not __debug__:
    raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
PACKAGE='epoch231_99958116_adjacent_actor_v3'
REL=Path('scripts/horizon_foundation_delivery247_20261124')/PACKAGE
CHECKOUT=HERE.name==PACKAGE
BASE='d9b55bb1db87a5d3e3d2441a2265e89a103b38d3'
C=runpy.run_path(str(HERE/'contract.py'))
N=runpy.run_path(str(HERE/'namespace.py'))
VIEW,REHEARSAL=C['PHASES']
OLD=HERE.with_name('epoch231_99958116_exec_rehearsal_retry_v2') if CHECKOUT else C['ORIGINAL_REHEARSAL']


def immutable(path,digest):
    before=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(before.st_mode)
    assert before.st_uid==0 and before.st_nlink==1 and not before.st_mode&0o222 and 0<before.st_size<=4<<20
    raw=path.read_bytes()
    assert path.lstat()==before and C['sha'](raw)==digest
    return raw


if not CHECKOUT:
    assert os.geteuid()==0 and HERE==C['REHEARSAL']
    prior=C['ORIGINAL_REQUEST']
    files=json.loads(immutable(Path(prior['path']),prior['sha256']))['operator_hashes']
    for name,digest in files.items():
        assert Path(name).name==name
        immutable(OLD/name,digest)
E2=runpy.run_path(str(OLD/'evidence.py'))
P2=E2['P']
X2=E2['X']
Q,A,M,G,H,V,I,R,S=(X2[k] for k in ('Q','A','M','G','H','V','I','R','S'))
PREREQUISITES=X2['PREREQUISITES']
assert C['PROFILE']==E2['C']['PROFILE'] and C['NODE']==E2['C']['NODE']
assert C['UNIT']==E2['C']['UNIT'] and C['ROOT']==E2['C']['ROOT']
assert C['REHEARSAL']!=E2['C']['REHEARSAL']==C['ORIGINAL_REHEARSAL']
assert C['ACTORS']!=E2['C']['ACTORS'] and C['STATE']==E2['C']['STATE']
assert C['budget'](REHEARSAL)==E2['C']['budget'](REHEARSAL)
FILES=('contract.py','inputs.py','namespace.py','prepare.py','startup.py','qualify.py','lifecycle.py','evidence.py','admission_v3.py','production_fields.py')
ADJACENT='jetstreamer-node/src/checkpoint_continuation231/adjacent'
PARENT_SOURCES={ADJACENT+'.rs':'f55d082af369e97e89bc75bb54c40d74bb30fd1c39f3db99fea6c7b5317e41b0',
    ADJACENT+'/retained_99958116.rs':'479e0928ee7711adba5e0a84c472a78984ccf1ad049954ad906a35f62ca45349'}


def git(tree,*args):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree),*args],
                                   env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'})


def compiler_route(tree,p,read=M['bound']):
    C['profile'](p)
    source=S['from_git'](tree,C['CONFIRMED'])
    C['rejection'](source,p)
    assert source==read(C['PARSER'])
    drain=read(C['DRAIN'])
    build=read(C['BUILD'])
    assert drain['build']==C['BUILD'] and build['parent']==drain['parent']==p['node_copy_source']
    assert build['source']==drain['source_revision']==C['PARENT_REVISION']
    assert build['invocation_id']==drain['invocation']==C['IID']
    assert drain['features']==source['features'] and 'epoch231-adjacent-99849803-diagnostic' in drain['features']
    assert build['cargo_argv'][-4:]==['--no-default-features','--features',S['FEATURE'],'--message-format=json-render-diagnostics']
    assert 'checkpoint_continuation231::adjacent::route::tests::retained_successor_plan_requires_build_bound_worker_and_source_pins' in drain['passed_native_tests']
    path='jetstreamer-node/src/checkpoint_continuation231.rs'
    files={path:S['FILES'][path],**PARENT_SOURCES}
    raw={k:git(tree,'show',C['PARENT_REVISION']+':'+k) for k in files}
    for name,digest in files.items():
        assert drain['native_registered_checkout_inputs'][name]==digest==C['sha'](raw[name])
    parent,adjacent,route=(blob.decode() for blob in raw.values())
    assert 'return adjacent::run(args, shutdown, cursor, tracker).await;' in parent
    assert '#[cfg(feature = "'+S['FEATURE']+'")]\n#[path = "adjacent/retained_99958116.rs"]' in adjacent
    assert adjacent.count('validate_admission(&plan)?;')==2
    assert 'record["schema"] == "'+C['ADJACENT']+'"' in adjacent
    assert 'plan.schema == "'+C['PLAN']+'"' in adjacent and 'seconds <= 900' in adjacent
    assert 'const HOURLY_SCRATCH_BYTES: u64 = 96 << 30;' in parent
    fields=adjacent.split('#[serde(deny_unknown_fields)]\nstruct AdjacentPlan {',1)[1].split('}',1)[0]
    assert set(re.findall(r'^    (\w+): ',fields,re.M))==C['FIELDS']
    inputs=p['node_plan_inputs']
    for name in ('predecessor_terminal','predecessor_verification','hourly_source'):
        assert all(v in route for v in inputs[name].values())
    assert all(v in route for v in (str(C['ROOT']),C['UNIT'],inputs['snapshot']['sha256'],Path(inputs['snapshot']['path']).name))
    assert all(inputs[k]['sha256'] in parent for k in ('genesis','index_projection'))
    return dict(parent=C['NODE'],compiled_files=files,feature=S['FEATURE'],admission_schema=C['ADJACENT'],
                plan_schema=C['PLAN'],fields=sorted(C['FIELDS']),maximum_age_seconds=900,
                plan_opened=False,execution_authorized=False)


def historical(tree,read=M['bound']):
    p,layout=X2['prerequisites'](C['CONFIRMED'],C['NEGATIVE_DRAIN'],C['EOF_DRAIN'],read)
    assert C['profile'](p)==read(C['PROFILE'])
    original=read(C['ORIGINAL_REQUEST'])
    actor=read(C['ORIGINAL_ACCEPTED'])
    node=N['node_view'](p,actor['node_exec_binding'])
    view=E2['check'](C['VIEW_VERIFIED'],VIEW,original,p,node,read)
    assert E2['check'](C['ORIGINAL_ACCEPTED'],REHEARSAL,original,p,node,read)==actor
    assert actor['request']==C['ORIGINAL_REQUEST'] and actor['parent_view']==C['VIEW_VERIFIED']
    assert actor['image_seal']==view['image_seal'] and actor['runtime_seals']==view['runtime_seals']
    assert actor['rejection_source']==view['rejection_source']==C['PARSER']
    assert actor['production_sources']==view['production_sources']==original['production_sources']
    assert actor['invocation_id']!=view['invocation_id']
    assert actor['profile']==view['profile']==C['PROFILE']
    return p,layout,node,original,view,actor,compiler_route(tree,p,read)


def closed(view,actor,original,p,node):
    # Actual admission checks only. The historical reader never calls this.
    for phase,result in ((VIEW,view),(REHEARSAL,actor)):
        for unit,iid,cursor in [(result['unit'],result['invocation_id'],result['producer_pid1']['__CURSOR']),
                                (result['guard_unit'],result['guard_invocation'],result['initial_guard_pid1']['__CURSOR'])]:
            M['closed'](unit,iid,cursor,C['BOOT'])
        scope=P2['controller'](phase)
        timer=result['guard_unit'].removesuffix('.service')+'.timer'
        for unit in (scope,timer):
            assert M['props'](unit,['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
            if unit==scope:
                assert M['props'](unit,['ControlGroup'])==dict(ControlGroup='')
            assert not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/unit)
        root=result['retained_root']
        Q['empty'](Path(root['path']),[root['device'],root['inode']])
    assert P2['runtime'](original,p,M['bound'](C['PARSER']))==actor['runtime_seals']
    assert P2['check_node'](original,p)==(node,actor['image_seal'])
    for phase,result in ((VIEW,view),(REHEARSAL,actor)):
        request=M['bound'](result['request'])
        members=request['operator_hashes']|request['helpers']|{'request.json':result['request']['sha256']}
        assert P2['seals'](E2['C']['KITS'][phase],members)==result['controller_seal']


def paths(tree):
    prior=X2['paths'](tree)
    return {name:tree/REL/name for name in FILES}|{k:prior[k] for k in ('mount_namespace.py','actor_views.py','operator_io.py')}


def provenance(tree,revision):
    hashes,tip=X2['provenance'](tree,revision)
    assert hashes==M['bound'](C['ORIGINAL_REQUEST'])['operator_hashes']
    git(tree,'merge-base','--is-ancestor',BASE,revision)
    out={}
    for name,path in paths(tree).items():
        assert path.resolve(strict=True)==path
        rel=str(path.relative_to(tree))
        raw=path.read_bytes()
        assert raw==git(tree,'show',revision+':'+rel)==git(tree,'show',tip+':'+rel),name
        out[name]=C['sha'](raw)
    for file in ('namespace.py','lifecycle.py','mount_namespace.py','actor_views.py','operator_io.py'):
        assert hashes[file]==out[file]
    assert hashes['startup.py']!=out['startup.py'] and hashes['contract.py']!=out['contract.py']
    return out,tip
