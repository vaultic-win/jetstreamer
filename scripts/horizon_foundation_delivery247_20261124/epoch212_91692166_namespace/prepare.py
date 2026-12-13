"""Render two inert dedicated fixture kits from actual parent evidence."""
import argparse,ast,json,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;TREE=HERE.parents[2];M=runpy.run_path(str(HERE/'common.py'))

V=M['V']
G=M['G']
MEMBERS=M['MEMBERS']
KEYS=G['Q']['KEYS']
B=runpy.run_path(str(HERE/'staged253.py'))


def render(phase,confirmation,drain,references,report,revision,tree,worker_identity,reader=M['bound']):
    assert phase in M['KITS'] and M['digest'](revision,40)
    assert Path(tree).is_absolute() and Path(tree).resolve()==Path(tree)
    accepted=M['parent'](confirmation,drain,reader)
    current=B['current'](references)
    release=reader(current['release'])
    completion=reader(report)
    assert release['source_revision']==(B['PRIVATE'] if 'staged' in references else G['Q']['PRIVATE'])
    assert release['build']==current['native']
    when=B['Q']['timestamp'](reader(completion['observer'])['recorded_at_utc'])
    B['report'](report,references,reader,when)
    assert int(Path(report['path']).parent.name.removeprefix('horizon-foundation-seven-lane-v'))>=1036
    layout=M['layout'](phase,accepted,worker_identity)
    M['layout_fields'](layout)
    hashes={n:M['sha']((HERE/n).read_bytes()) for n in MEMBERS}
    assert hashes['epoch-hashes.txt']==M['descriptor']()['checkpoints']['sha256']
    assert hashes['source_proof.py']=='63c95bcf2aa9078bad22f10736d9edb9716f52657b482849561b1e0271643fd3'
    assert hashes['account_controller.py']=='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'
    return dict(schema='foundation-212-91692166-namespace-request-v1',phase=phase,layout=layout,
        parent_confirmation=confirmation,parent_drain=drain,previous_namespace=G['DONOR'],
        report=report,controls=references,release=current['release'],revision=revision,
        source_tree=str(tree),operator_hashes=hashes,replay_admitted=False,publication_authorized=False)


def parser():
    c=argparse.ArgumentParser(description=__doc__)
    c.add_argument('--revision',required=True)
    c.add_argument('--phase',choices=tuple(M['KITS']),required=True)
    c.add_argument('--stage',type=Path,required=True)
    c.add_argument('--report',nargs=2,required=True)
    c.add_argument('--parent-confirmation',required=True)
    c.add_argument('--parent-drain',required=True)
    for key in KEYS:
        c.add_argument('--'+key.replace('_','-'),dest=key,required=True)
    c.add_argument('--staged253',nargs=6,metavar=B['NAMES'])
    c.add_argument('--claim253')
    c.add_argument('--completion253')
    return c


def main():
    a=parser().parse_args()
    assert __debug__ and M['os'].geteuid()==0 and M['digest'](a.revision,40)
    git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
    assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==a.revision
    assert not subprocess.check_output([*git,'status','--porcelain'],text=True).strip()
    for before,after in ((G['REV'],a.revision),(a.revision,'origin/account-updates')):
        subprocess.run([*git,'merge-base','--is-ancestor',before,after],check=True)
    references=runpy.run_path(str(HERE/'qualified_release.py'))['arguments'](*[getattr(a,k) for k in KEYS])
    references=B['arguments'](references,a.staged253,a.claim253,a.completion253)
    report=dict(zip(('path','sha256'),a.report))
    confirm=dict(path=str(G['PARENT']/'qualification.json'),sha256=a.parent_confirmation)
    drain=dict(path=str(G['PARENT']/'verified-drain.json'),sha256=a.parent_drain)
    req=render(a.phase,confirm,drain,references,report,a.revision,TREE,M['identity'](G['WORKER']['path']))
    M['controls'](references,report,TREE)
    d=req['layout']
    M['held'](d)
    kit=M['KITS'][a.phase]
    assert not kit.exists() and not M['ROOT'].exists()
    if a.phase=='worker-eof':
        # No positive-kit deployment before a genuine negative drain.
        path=M['KITS']['workerless']/'verified-drain.json'
        negative=runpy.run_path(str(HERE/'receipts.py'))['validate'](M['ref'](path))
        assert negative['parent_confirmation']==confirm and negative['phase']=='workerless'
        assert M['ref'](d['node']['path'])==d['node']
    stage=a.stage
    assert stage.is_absolute() and stage.resolve()==stage and not stage.exists() and not stage.is_relative_to(TREE)
    stage.mkdir(mode=0o700)
    members=[dict(name=name,source=str(HERE/name),sha256=req['operator_hashes'][name],mode=0o444) for name in MEMBERS]
    if a.phase=='workerless':
        node=d['parent']['node']
        members.append(dict(name='node',source=node['path'],sha256=node['sha256'],mode=0o555))
    rr=M['save'](stage/'request.json',req,0o444)
    members.append(dict(name='request.json',source=rr['path'],sha256=rr['sha256'],mode=0o444))
    plan=M['save'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(kit),members=members),0o444)
    summary=dict(schema='foundation-212-91692166-namespace-prepared-v1',phase=a.phase,kit=str(kit),deployment_plan=plan,
        request_sha256=rr['sha256'],cpu=M['CPU'],guard_cpu=M['GUARD_CPU'],excluded_siblings=sorted(M['SIBLINGS']),memory_bytes=M['MEMORY'],
        disk_bytes=M['DISK'],maximum_seconds=90,negative_required=a.phase=='worker-eof',serial=True,
        sealed=False,compiler_required=False,replay_admitted=False,publication_authorized=False)
    print(json.dumps(M['save'](stage/'prepared.json',summary,0o444)))


if __name__=='__main__':
    main()
