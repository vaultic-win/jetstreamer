"""Seal the worker-only kit after actual native acceptance and source publication."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MEMBERS = ('qualified_release.py','pair256.py','pair266.py','pair_cpu.py','source-lineage.json','artifact_custody.py','test_contract.py','build.py','source.py','worker-sources.json','fit.py','auxiliary.py','prepare-230.py','launch.py','finish.py')

def ref(p):
    p=Path(p)
    return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())

def bound(p, digest):
    p=Path(p);s=p.lstat()
    assert p.is_file() and not p.is_symlink() and s.st_uid==0 and s.st_mode & 0o222 == 0
    assert ref(p)['sha256']==digest
    return json.loads(p.read_bytes())

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--revision',required=True,help='Published actual revision with the exact approved worker source tree')
    cli.add_argument('--native-release',nargs=2,required=True,metavar=('PATH','SHA256'))
    cli.add_argument('--report-completion',nargs=2,required=True,metavar=('PATH','SHA256'))
    cli.add_argument('--stage',type=Path,required=True,help='Fresh metadata directory, bound only to actual report completion')
    cli.add_argument('--seal',action='store_true',help='Root-only Rust seal followed by metadata check; never compile')
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    m=runpy.run_path(str(HERE/'launch.py'))
    assert REPO==m['REPO']
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    def g(*a):return subprocess.check_output([*git,*a])
    assert not g('status','--porcelain')
    head=g('rev-parse','HEAD').decode().strip()
    remote=g('ls-remote','origin','refs/heads/account-updates').decode().split()[0]
    assert remote==g('rev-parse','origin/account-updates').decode().strip()
    g('merge-base','--is-ancestor',head,'origin/account-updates')
    revision=g('rev-parse',args.revision+'^{commit}').decode().strip()
    assert args.revision==revision
    g('merge-base','--is-ancestor',m['SOURCE_BASE'],revision)
    g('merge-base','--is-ancestor',revision,'origin/account-updates')
    contract=runpy.run_path(str(HERE/'test_contract.py'))
    recipe=json.loads((HERE/'recipe-template.json').read_bytes())
    contract['validate_recipe'](recipe,template=True)
    recipe.update(commit=revision,tree=g('rev-parse',revision+'^{tree}').decode().strip())
    contract['validate_recipe'](recipe)
    contract['validate_sources'](REPO,revision,HERE/'worker-sources.json',recipe)
    contract['validate_published'](REPO,'origin/account-updates',HERE/'worker-sources.json',recipe,HERE/'source-lineage.json')
    contract['source_acceptance'](m['bound'],m['success'],HERE/'source-lineage.json')
    for row in recipe['historical_donor'].values():
        assert ref(row['path'])==row
    release=m['Q']['native'](dict(zip(('path','sha256'),args.native_release)),m['bound'],m['ref'],m['success']);build=bound(release['build']['path'],release['build']['sha256'])
    assert release['schema']=='foundation-private-verification-roster-release-v1'
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    assert release['roster']==build['artifact']==ref(release['roster']['path'])
    assert release['source_revision']==build['source_revision']
    g('merge-base','--is-ancestor',build['source_revision'],'origin/account-updates')
    m['Q']['current_sources'](REPO,build)
    launch=bound(build['launch']['path'],build['launch']['sha256'])
    admission=bound(launch['admission']['path'],launch['admission']['sha256'])
    assert launch['owner']['InvocationID']==build['invocation_id']
    h=m['common']();h['drained'](admission['unit'])
    assert h['clean_success'](admission['unit'],build['invocation_id'],Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))==build['pid1_success']
    refs=lambda x:dict(zip(('path','sha256'),x))
    deadline=m['Q']['report'](refs(args.report_completion),refs(args.native_release),m['bound'],m['ref'],m['success'],lambda b:m['Q']['current_sources'](REPO,b))
    source_paths={name:HERE/name for name in MEMBERS}
    source_paths['qualified_release.py']=m['RELEASE_SOURCE']
    kit=m['KIT'];control=kit/'controls';assert not kit.exists() and not m['STATE'].exists()
    source_bindings={}
    for name in (*MEMBERS,'prepare.py','test_metadata.py','test_artifact_custody.py','recipe-template.json'):
        p=source_paths.get(name,HERE/name);relative=str(p.relative_to(REPO));data=p.read_bytes()
        assert g('show','origin/account-updates:'+relative)==data
        source_bindings[relative]=hashlib.sha256(data).hexdigest()
    fit=runpy.run_path(str(HERE/'fit.py'))
    assert fit['KIT']==control
    stage=args.stage
    assert stage.is_absolute() and not stage.exists()
    stage.mkdir(mode=0o700)
    binding=dict(schema='foundation-231-retained-worker-compiler-roster-binding-v1',worker_revision=revision,source_base_revision=m['SOURCE_BASE'],operator_revision=head,
        remote_tip_verified=remote,operator_sources=source_bindings,release=ref(args.native_release[0]),
        report_completion=ref(args.report_completion[0]),next_routine_not_before_utc=deadline,
        controls={name:dict(path=str(control/name),sha256=ref(source_paths[name])['sha256']) for name in MEMBERS},compiler_started=False)
    def save(p,body):
        with p.open('x') as f:
            os.fchmod(f.fileno(),0o400);json.dump(body,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    save(stage/'recipe.json',recipe)
    binding['controls']['recipe.json']=dict(path=str(control/'recipe.json'),sha256=ref(stage/'recipe.json')['sha256'])
    save(stage/'roster-binding.json',binding)
    members=[dict(name=n,source=str(source_paths[n]),sha256=ref(source_paths[n])['sha256'],mode=0o444) for n in MEMBERS]
    members.append(dict(name='recipe.json',source=str(stage/'recipe.json'),sha256=ref(stage/'recipe.json')['sha256'],mode=0o444))
    members.append(dict(name='roster-binding.json',source=str(stage/'roster-binding.json'),sha256=ref(stage/'roster-binding.json')['sha256'],mode=0o444))
    save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members))
    sealer=m['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
    sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853';assert ref(sealer)['sha256']==sha
    seal_command=[str(sealer),str(stage/'deployment-plan.json'),'--plan-sha256',ref(stage/'deployment-plan.json')['sha256'],'--self-sha256',sha]
    if args.seal:
        kit.mkdir(mode=0o755)
        subprocess.run(seal_command,check=True)
        subprocess.run(['/usr/bin/python3','-IB',str(control/'launch.py'),'check'],check=True)
    result=dict(deployment_plan=ref(stage/'deployment-plan.json'),sealed=args.seal,
        root_seal_command=['sudo','-n',*seal_command],
        root_launch_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'launch.py'),'run'],
        root_finish_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'finish.py'),'finish'],
        compiler_started=False,parent_started=False,replay_admitted=False)
    save(stage/'prepared.json',result)
    print(json.dumps(result))

if __name__=='__main__':main()
