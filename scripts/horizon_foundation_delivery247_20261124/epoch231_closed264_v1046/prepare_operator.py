"""Prepare only the separate admission controller. No cache access or service start."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OP = runpy.run_path(str(HERE/'parent_operator.py'))
DEST = OP['OPERATOR']
CONTROL = OP['CONTROL']


def commands(transition_sha):
    prefix = ['sudo','-n','--preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND']
    actor = ['/usr/bin/python3','-IB',str(DEST/'parent_operator.py')]
    scope = ['systemd-run','--scope','--quiet','--unit='+OP['SCOPE'],'--property=MemoryMax=1G',
             '--property=MemorySwapMax=0','--property=RuntimeMaxSec=180s','--']
    report = ['ACTUAL_CURRENT_COMPLETION_PATH','ACTUAL_CURRENT_COMPLETION_SHA']
    return dict(check=prefix+actor+['check',transition_sha],
                run=prefix+actor+['run',transition_sha]+report,
                readback=prefix+scope+actor+['readback',transition_sha]+report,
                confirm=prefix+actor+['confirm',transition_sha,'ACTUAL_VERIFIED_DRAIN_SHA'])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--stage',type=Path,required=True)
    cli.add_argument('--seal',action='store_true')
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0 and ROOT/OP['SOURCE']==HERE
    assert not os.path.lexists(DEST)
    stage = args.stage
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert stage.parent.resolve(strict=True)==stage.parent
    git=OP['git']
    assert not git(ROOT,'status','--porcelain')
    revision=git(ROOT,'rev-parse','HEAD').decode().strip()
    src=OP['published'](ROOT,revision)
    for name,sha in src.items():
        path=HERE/name
        assert path.resolve(strict=True)==path and hashlib.sha256(path.read_bytes()).hexdigest()==sha
    b,launch=OP['donor']()
    assert launch['check']()[0]==b
    M,Q=launch['M'],launch['Q']
    assert not (M['KIT']/'admission.json').exists() and not list((M['KIT']/'output').iterdir())
    J=runpy.run_path(str(HERE/'current266.py'))
    tr=OP['transition'](b,Q['FILES'],src,revision,J)
    assert tr['verified264']==J['verification264'](M['bound'])
    assert tr['release']==J['RELEASE']
    # Recheck the 21 immutable V2 helper sources and the shared closed E264 helper.
    src_map=Q['checked_sources']()
    sources={name:(HERE/name if name in ('current266.py','parent_operator.py') else src_map[name])
             for name in tr['controls']}
    assert len(sources)==23
    assert all(M['ref'](path)['sha256']==tr['controls'][name] for name,path in sources.items())
    stage.mkdir(mode=0o700)
    staged=M['save'](stage/'transition.json',tr)
    sources['transition.json']=Path(staged['path'])
    members=[dict(name=name,source=str(path),sha256=M['ref'](path)['sha256'],mode=0o444)
             for name,path in sorted(sources.items())]
    plan=M['save'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
                                                     destination=str(DEST),members=members))
    sealer=OP['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
    assert M['ref'](sealer)['sha256']==OP['SEALER']
    invocation=[str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',OP['SEALER']]
    command=commands(staged['sha256'])
    prepared=dict(operator_revision=revision,deployment_plan=plan,transition=staged,
                  original_binding=OP['BINDING'],original_seal=OP['SEAL'],clone=OP['CUSTODY'],
                  seal=['sudo','-n',*invocation],commands=command,
                  admission_issued=False,compiler_started=False,publication_authorized=False)
    prepared_ref=M['save'](stage/'prepared.json',prepared)
    print(json.dumps(dict(prepared=prepared_ref,**prepared)),flush=True)
    if args.seal:
        subprocess.run(invocation,check=True)
        check=command['check'][3:]
        assert check[:2]==['/usr/bin/python3','-IB']
        subprocess.run(check,check=True)
        seal=M['ref'](DEST/'deployment-seal-receipt.json')
        assert M['ref'](DEST/'transition.json')['sha256']==staged['sha256']
        result=M['save'](stage/'sealed.json',dict(prepared=prepared_ref,seal=seal,
                        transition=M['ref'](DEST/'transition.json'),commands=command,
                        original_unchanged=True,compiler_started=False,admission_issued=False))
        print(json.dumps(result))


if __name__=='__main__':
    main()
