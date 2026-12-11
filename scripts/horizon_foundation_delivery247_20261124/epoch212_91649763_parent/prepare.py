"""Seal controls from explicit future donor custody; no image, census or compiler access."""
import argparse,hashlib,json,os,runpy,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;OPERATOR_REPO=HERE.parents[2]
M=runpy.run_path(str(HERE/'common.py'))
ref,bound,read,run,save=(M[k] for k in ('ref','bound','read','run','save'))
MEMBERS={'common.py','custody.py','build.py','verify-drain.py','cargo_readback.py','source_watches.py','parent-link.py','fit.py','auxiliary.py','prepare-230.py','launch.py','recipe.json','parent-sources.json','epoch-hashes.txt','retained_protocol.py'}
def member(name):return dict(name=name,source=str(HERE/name),sha256=ref(HERE/name)['sha256'],mode=0o555 if name=='parent-link.py' else 0o444)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('native-release','report-completion','donor-drain','released-custody'):p.add_argument('--'+n,nargs=2,required=True)
    p.add_argument('--maximum-seconds',type=int,choices=[1200],required=True);args=p.parse_args()
    assert __debug__ and os.geteuid()==0
    def g(*cmd):return subprocess.check_output(['git','-c','safe.directory='+str(OPERATOR_REPO),'-C',str(OPERATOR_REPO),*cmd])
    assert not g('status','--porcelain');head=g('rev-parse','HEAD').decode().strip()
    remote=g('ls-remote','origin','refs/heads/account-updates').decode().split()[0]
    assert remote==g('rev-parse','origin/account-updates').decode().strip()
    for commit in (head,M['REV']):g('merge-base','--is-ancestor',commit,'origin/account-updates')
    refs={n:dict(path=getattr(args,n)[0],sha256=getattr(args,n)[1]) for n in ('native_release','report_completion','donor_drain','released_custody')}
    release=bound(refs['native_release']);build=bound(release['build']);nl=bound(build['launch'])
    assert release['schema']=='foundation-private-verification-roster-release-v1' and release['roster']==build['artifact']==ref(release['roster']['path'])
    assert build['tests_passed'] is True and build['publication_authorized'] is False and release['source_revision']==build['source_revision']
    g('merge-base','--is-ancestor',build['source_revision'],'origin/account-updates')
    for name,digest in build['source_hashes'].items():assert hashlib.sha256(g('show','origin/account-updates:'+name)).hexdigest()==digest,name
    assert nl['owner']['InvocationID']==build['invocation_id']
    M['success'](bound(nl['admission'])['unit'],build['invocation_id'],build['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    d=M['donor_binding'](refs['donor_drain']);c=bound(refs['released_custody']);M['released_fields'](c,refs['donor_drain'],d)
    assert c['capture_actor']['sha256']==ref(HERE/'custody.py')['sha256'] and c['capture_common']['sha256']==ref(HERE/'common.py')['sha256']
    completion=bound(refs['report_completion']);observer=bound(completion['observer']);deadline=observer['cadence']['next_routine_observation_not_before_utc']
    wb=M['worker_binding']();recipe=json.loads((HERE/'recipe.json').read_bytes());sources=json.loads((HERE/'parent-sources.json').read_bytes())
    assert recipe['commit']==sources['source_revision']==M['REV'] and recipe['resolved_features']==[]
    assert recipe['proposal']['wall_seconds']==M['MAXIMUM']==args.maximum_seconds
    assert run('git','-c','safe.directory='+str(M['REPO']),'-C',M['REPO'],'rev-parse','HEAD')==M['REV']
    assert not run('git','-c','safe.directory='+str(M['REPO']),'-C',M['REPO'],'status','--porcelain')
    for row in sources['parent_sources']:
        path=M['REPO']/row['file'];data=os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
        assert hashlib.sha256(data).hexdigest()==row['sha256'],path
    operator_sources={}
    for name in sorted(MEMBERS|{'prepare.py','test_preparation.py','test_source_watches.py','README.md'}):
        path=HERE/name;rel=str(path.relative_to(OPERATOR_REPO));data=path.read_bytes()
        assert g('show','origin/account-updates:'+rel)==data
        operator_sources[rel]=hashlib.sha256(data).hexdigest()
    kit,control=M['KIT'],M['CONTROL'];assert not kit.exists()
    kit.mkdir(mode=0o755);(kit/'output').mkdir(mode=0o700);stage=Path(tempfile.mkdtemp(prefix='metadata-',dir=kit))
    save(stage/'verified-worker-input.json',wb)
    binding=dict(schema='foundation-212-91649763-parent-compiler-binding-v1',parent_revision=M['REV'],operator_revision=head,
        remote_tip_verified=remote,operator_sources=operator_sources,release=refs['native_release'],report_completion=refs['report_completion'],
        donor_drain=refs['donor_drain'],released_custody=refs['released_custody'],worker_binding=wb,
        next_routine_not_before_utc=deadline,maximum_seconds=M['MAXIMUM'],postexit_allowance_seconds=M['CUSTODY_ALLOWANCE'],
        controls={n:dict(path=str(control/n),sha256=ref(HERE/n)['sha256']) for n in sorted(MEMBERS)},
        metadata_files={'verified-worker-input.json':{'path':str(control/'verified-worker-input.json'),'sha256':ref(stage/'verified-worker-input.json')['sha256']}},compiler_started=False)
    save(stage/'roster-binding.json',binding)
    members=[member(n) for n in sorted(MEMBERS)]
    members += [dict(name=n,source=str(stage/n),sha256=ref(stage/n)['sha256'],mode=0o444) for n in ('verified-worker-input.json','roster-binding.json')]
    plan=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members))
    sealer=M['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment';sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert ref(sealer)['sha256']==sha
    subprocess.run([str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha],check=True)
    subprocess.run(['/usr/bin/python3','-IB',str(control/'launch.py'),'check'],check=True)
    print(json.dumps(dict(binding=ref(control/'roster-binding.json'),seal=ref(control/'deployment-seal-receipt.json'),compiler_started=False,
        launch_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'launch.py'),'run'],finish_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'verify-drain.py')],image_accessed=False)))
if __name__=='__main__':main()
