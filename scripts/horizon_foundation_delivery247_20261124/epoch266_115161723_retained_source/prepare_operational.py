"""Render inert compiler members and an independent namespace plan; no launch/seal/fit."""
import argparse,ast,copy,hashlib,json,os,subprocess
from pathlib import Path
from types import SimpleNamespace
import runpy
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
D=Path('/home/ubuntu/.jetstreamer-private/266-successor-v998-evidence-dec12')
DONORS=D/'operational-source'
KIT=Path('/var/lib/jetstreamer/horizon266-115161723-retained-source-build-dec12-v1')
SOURCE='tools/horizon257-source-profile/src/bin/epoch266_115161723_retained_source.rs'
BASE_ACTOR_SHA='8c8e9a5839c55e5e8e83200190cbbdd6b912f41773e08ee493816e4bd38d4ef6'
N=SimpleNamespace(**runpy.run_path(str(HERE/'namespace_plan.py')))
def encoded(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(Path(p).read_bytes()))
def get(p):return json.loads(Path(p).read_bytes())
def assign(source,values):
    lines=source.splitlines(keepends=True);matches=[]
    for node in ast.parse(source).body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in values:matches.append(node)
    assert len(matches)==len(values)
    for node in reversed(matches):
        name=node.targets[0].id;lines[node.lineno-1:node.end_lineno]=[name+'='+values[name]+'\n']
    return ''.join(lines)
def render_build(revision):
    old=(DONORS/'source_build.py').read_text();assert sha(old.encode())==BASE_ACTOR_SHA
    values=dict(KIT='Path('+repr(str(KIT))+')',TREE='Path('+repr(str(TREE))+')',REV=repr(revision),UNIT=repr('qa-foundation-266-115161723-retained-source-build-dec12-v1.service'),SOURCE=repr(SOURCE),SOURCE_SHA=repr(ref(TREE/SOURCE)['sha256']),PACKET='Path('+repr(str(D/'source-prospect.json'))+')',PACKET_SHA=repr(ref(D/'source-prospect.json')['sha256']),CLOSURE='Path('+repr(str(D/'closure-binding-draft.json'))+')',CLOSURE_SHA=repr(ref(D/'closure-binding-draft.json')['sha256']))
    result=assign(old,values).replace('foundation-266-115155416','foundation-266-115161723').replace('==(21683,17200,16747)','==(27990,22400,21683)')
    assert result.count('os.sched_getaffinity(0)=={56,57}')==1
    ast.parse(result);return result

def render(revision,published=False):
    assert len(revision)==40 and all(c in '0123456789abcdef' for c in revision)
    operator_paths={str(p.relative_to(TREE)):ref(p)['sha256'] for p in HERE.iterdir() if p.is_file() and p.suffix in ('.py','.json','.txt','.md')}
    source_hashes={SOURCE:ref(TREE/SOURCE)['sha256']}
    if published:
        git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
        assert subprocess.check_output(git+['rev-parse','HEAD'],text=True).strip()==revision and not subprocess.check_output(git+['status','--porcelain'])
        subprocess.run(git+['merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
        for name,digest in {**operator_paths,**source_hashes}.items():assert sha(subprocess.check_output(git+['show','origin/account-updates:'+name]))==digest
    recipe=get(D/'source-build-recipe-final.json');recipe.update(schema='foundation-266-115161723-retained-source-qualification-recipe-v1',revision=revision,source_published=published,worktree=str(TREE),source=ref(TREE/SOURCE))
    publication=dict(schema='foundation-266-retained-source-publication-v1',build_checkout_revision=revision,published_revision=revision,remote_branch='refs/heads/account-updates',source_bytes_published=published,source_hashes=source_hashes,operator_source_hashes=operator_paths)
    files={'build.py':render_build(revision).encode(),'admit.py':(HERE/'admit_source.py').read_bytes(),'finish.py':(HERE/'finish_source.py').read_bytes(),'control_pair.py':(HERE/'control_pair.py').read_bytes(),'control-contract.json':(HERE/'control-contract.json').read_bytes(),'recipe.json':encoded(recipe),'published-source.json':encoded(publication)}
    for name,b in files.items():
        if name.endswith('.py'):ast.parse(b)
    manifest=dict(schema='foundation-266-115161723-retained-source-build-inputs-v1',revision=revision,worktree=str(TREE),source_hashes=source_hashes,operator_source_hashes=operator_paths,rustc=recipe['rustc'],dependencies=recipe['dependencies'],input_packet=recipe['prospect'],closure_binding=recipe['closure_binding'],recipe=dict(path=str(KIT/'recipe.json'),sha256=sha(files['recipe.json'])),original_recipe=ref(D/'source-build-recipe-final.json'),commands=recipe['commands'],members={n:sha(b) for n,b in files.items()},publication_authorized=False)
    files['sources.json']=encoded(manifest)
    return files

def namespace():
    p=get(D/'source-prospect.json');prior=get(D/'profile.json');scope=get(DONORS/'namespace_scope.json');refs=get(HERE/'contract.json')
    names=dict(prospect=ref(D/'source-prospect.json'),closure=ref(D/'closure-binding-draft.json'),terminal=refs['terminal'],drain=refs['drain'],namespace_drain=refs['namespace_drain'],old_scope=get(DONORS/'references.json')['namespace_scope.json'])
    plan=N.build_plan(p,prior,scope,names)
    source_route=plan['worker_execution_route'];source_route['source_probe_helper']=source_route.pop('probe_helper');source_route['probe_directory']=N.ROOT+'/scratch/worker-execution-proof';source_route['proposed_probe_helper']=N.KIT+'/worker_exec_probe.py'
    plan['mount_helper_provenance']=get(DONORS/'references.json')['mount_namespace.py']
    plan['mount_helper_adaptation_required']='Use independent new scope schema; preserve root-private remount, exact six bindings, noexec masks, credentials drop and proof validation.'
    return plan

def write(stage,revision,published=False):
    assert stage.is_absolute() and not stage.exists() and stage.parent.resolve()==stage.parent
    files=render(revision,published);plan=namespace()
    stage.mkdir(mode=0o700)
    for name,data in files.items():
        with (stage/name).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=[dict(name=n,source=str(stage/n),sha256=sha(b),mode=0o444) for n,b in files.items()])
    for name,obj in [('deployment-plan.json',deployment),('namespace-plan.json',plan)]:
        with (stage/name).open('xb') as f:f.write(encoded(obj));f.flush();os.fsync(f.fileno())
    summary=dict(schema='foundation-266-115161723-operational-source-kit-draft-v1',stage=str(stage),source_revision=revision,published_source_checked=published,member_hashes={n:sha(b) for n,b in files.items()},deployment_plan=ref(stage/'deployment-plan.json'),namespace_plan=ref(stage/'namespace-plan.json'),compiler=dict(cpus=[56,57],excluded_siblings=[120,121],ram_bytes=1<<30,swap_bytes=0,tmpfs_bytes_charged_inside_ram=1<<30,output_bytes=128<<20,maximum_seconds=120,reporting_headroom_seconds=60),future_admission_argv=['sudo','-n','/usr/bin/python3','-IB',str(KIT/'admit.py'),'current|future','EXACT_NATIVE_RELEASE_PATH','EXACT_NATIVE_RELEASE_SHA256','EXACT_FLEET_ACCEPTANCE_PATH','EXACT_FLEET_ACCEPTANCE_SHA256','ACTUAL_COMPLETED_OBSERVATION_PATH','ACTUAL_COMPLETION_SHA256',str(stage/'deployment-plan.json'),ref(stage/'deployment-plan.json')['sha256']],source_inputs_sealed=False,compiler_started=False,namespace_qualified=False,resource_fit_performed=False,service_started=False,publication_authorized=False)
    (stage/'prepared-kit.json').write_bytes(encoded(summary));print(json.dumps(ref(stage/'prepared-kit.json')))
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--stage',type=Path,required=True);cli.add_argument('--revision',required=True);cli.add_argument('--published',action='store_true');a=cli.parse_args();assert __debug__;write(a.stage,a.revision,a.published)
