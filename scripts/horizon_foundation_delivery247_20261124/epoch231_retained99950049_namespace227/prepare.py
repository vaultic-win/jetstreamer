"""Render immutable namespace inputs from the actual future parent; never seal or admit."""
import argparse,copy,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'epoch231_retained99950049_runtime'
PRICING=HERE.parent/'epoch212_91671049_parent'
M=runpy.run_path(str(BASE/'common.py'))
R=HERE.parents[2]
MEMBERS={name:BASE/name for name in ('common.py','fixture.py','finalize.py','auxiliary.py','prepare-230.py')}
MEMBERS['qualify.py']=HERE/'qualify.py'
for name in ('fit.py','controller227_next.py'):
    MEMBERS[name]=PRICING/name
HELPER=M['V']/'horizon231-99950049-namespace-helper-build-dec12-v2'
RELEASE=dict(path=str(M['V']/'horizon227-98257605-replay-build-dec12-v1-native/native-roster-release.json'),
             sha256='912595fc171332446bed01e703bb46c00e11d802c8c410d15639f7a1e603209f')

def main():
    c=argparse.ArgumentParser(description=__doc__)
    for n in ['parent-drain','helper','helper-acceptance','native-release','report-completion']:c.add_argument('--'+n,nargs=2,required=True,metavar=('PATH','SHA256'))
    c.add_argument('--revision',required=True);c.add_argument('--stage',required=True,type=Path)
    a=c.parse_args();assert os.geteuid()==0 and __debug__
    git=['git','-c','safe.directory='+str(R),'-C',str(R)]
    def g(*args):return subprocess.check_output([*git,*args]).decode().strip()
    assert g('rev-parse','HEAD')==a.revision and not g('status','--porcelain')
    g('merge-base','--is-ancestor',a.revision,'origin/account-updates')
    refs={n:dict(zip(('path','sha256'),getattr(a,n))) for n in ['parent_drain','helper','helper_acceptance','native_release','report_completion']}
    parent=M['load_parent'](refs['parent_drain'])
    source=M['bound'](M['SOURCE']);worker_drain=M['bound'](M['WORKER_DRAIN']);M['bound'](M['WORKER_RECIPE']);M['artifact'](M['WORKER'])
    assert worker_drain['worker']==M['WORKER'] and worker_drain['producer_cgroup_drained'] and worker_drain['retained_output_tmpfs_drained']
    assert refs['native_release']==RELEASE
    assert refs['helper_acceptance']['path']==str(HELPER/'accepted-build.json')
    assert refs['helper']['path']==str(HELPER/'output/epoch231-runtime-helper')
    helper=M['bound'](refs['helper_acceptance']);M['artifact'](refs['helper'])
    assert helper['artifact']==refs['helper'] and helper['source']['sha256']==M['sha']((R/'tools/horizon257-source-profile/src/bin/epoch231_99950049_runtime.rs').read_bytes())
    assert helper['normal_tests_passed']==10 and helper['cgroup_drained'] is True and helper['pid1_success'].startswith('s=')
    helper_launch=M['bound'](helper['launch']);helper_admission=M['bound'](helper_launch['admission'])
    assert helper['invocation_id']==helper_launch['owner']['InvocationID']
    M['closed'](helper_admission['unit'],helper['invocation_id'],helper['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    seal=M['bound'](dict(path=str(HELPER/'deployment-seal-receipt.json'),sha256='1c8fc3660c0f8caea81bbf80a59cbe7fe53195d6e5ff344a544f28faad0d3ab3'))
    assert seal['destination']==str(HELPER)
    assert helper['launch']==M['reference'](HELPER/'launch.json')
    assert helper['build']==M['reference'](HELPER/'output/build.json')
    assert helper['admission']==helper_launch['admission']==M['reference'](HELPER/'admission.json')
    assert helper_admission['source']==M['reference'](HELPER/'sources.json')
    assert helper['sealed_source']==M['reference'](HELPER/'runtime.rs')
    assert M['bound'](helper['build'])=={k:v for k,v in helper.items() if k not in {'build','launch','pid1_success','cgroup_drained'}}
    q=runpy.run_path(str(PRICING/'qualified_release.py')); ref=lambda p:M['reference'](Path(p),512<<20); release=q['native'](refs['native_release'],M['bound'],ref,M['closed']);q['current_sources'](R,M['bound'](release['build']));build=M['bound'](release['build']);assert release['roster']==build['artifact'] and build['tests_passed'] is True
    M['artifact'](release['roster'])  # q.native verifies accepted build, separate drain, and exact PID 1 cursor.
    deadline=q['report'](refs['report_completion'],refs['native_release'],M['bound'],ref,M['closed'],lambda b:q['current_sources'](R,b))
    donor=M['bound'](M['DONOR_LAYOUT']);layout=M['make_layout'](donor,source,parent,refs['parent_drain'])
    for row in layout['indices']:M['held'](row)
    M['held'](layout['snapshot']['identity'])
    metadata={}
    for row in layout['metadata_aliases']:
        value=M['immutable'](row['original']['path']);assert M['sha'](value)==row['original']['sha256']
        metadata[Path(row['copy']['path']).name]=value
    operators={n:M['sha'](MEMBERS[n].read_bytes()) for n in MEMBERS}
    for n,h in operators.items():assert M['sha'](subprocess.check_output([*git,'show','origin/account-updates:'+str(MEMBERS[n].relative_to(R))]))==h,n
    request=dict(schema='foundation-231-99950049-runtime-request-v1',source=M['SOURCE'],worker=M['WORKER'],worker_drain=M['WORKER_DRAIN'],worker_recipe=M['WORKER_RECIPE'],**refs,
        layout=layout,runtime_proposal=M['PROPOSAL'],source_revision=a.revision,operator_hashes=operators,
        next_routine_not_before_utc=deadline,namespace_verified=False,replay_admitted=False,publication_authorized=False)
    M['request_fields'](request)
    stage=a.stage;assert stage.is_absolute() and not stage.exists();stage.mkdir(mode=0o700)
    table=M['write'](stage/'epoch-hashes.txt',M['CHECKPOINT_BYTES']);layout_ref=M['write'](stage/'layout.json',layout);request_ref=M['write'](stage/'request.json',request)
    checked=json.loads(M['run'](refs['helper']['path'],'check',request_ref['path'],request_ref['sha256']))
    assert checked['verified'] is True and checked['replay_admitted'] is False
    members=[dict(name=n,source=str(MEMBERS[n]),sha256=h,mode=0o444) for n,h in operators.items()]
    members += [dict(name=n,source=str(stage/n),sha256=r['sha256'],mode=0o444) for n,r in [('epoch-hashes.txt',table),('layout.json',layout_ref),('request.json',request_ref)]]
    for name,value in metadata.items():
        rr=M['write'](stage/name,value);members.append(dict(name=name,source=rr['path'],sha256=rr['sha256'],mode=0o444))
    members += [dict(name='runtime-check',source=refs['helper']['path'],sha256=refs['helper']['sha256'],mode=0o555)]
    plan=M['write'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(M['KIT']),members=members))
    out=dict(schema='foundation-231-99950049-runtime-source-preparation-v1',deployment_plan=plan,request=dict(path=str(M['KIT']/'request.json'),sha256=request_ref['sha256']),parent_drain=refs['parent_drain'],helper=refs['helper'],checked=checked,
        sealed=False,namespace_started=False,replay_admitted=False,publication_authorized=False,
        root_fixture_command=['sudo','-n','systemd-run','--scope','--quiet','--unit=foundation231-99950049-namespace-controller-dec12-v1.scope','--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(M['KIT']/'qualify.py'),'run',request_ref['sha256']],
        finalizer_requires_actual_completion=True)
    M['write'](stage/'prepared.json',out);print(json.dumps(out))
if __name__=='__main__':main()
