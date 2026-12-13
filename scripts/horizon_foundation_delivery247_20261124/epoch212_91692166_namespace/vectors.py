"""Render one E212 namespace operator command. No service, host or receipt access."""
import argparse
import json
from pathlib import Path
import runpy
import shlex

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
M,G,B=P['M'],P['G'],P['B']
Q=B['Q']
PYTHON=['/usr/bin/python3','-IB']
SUDO=['sudo','-n']
SEALER=M['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'


def absolute(name):
    p=Path(name)
    assert p.is_absolute() and '..' not in p.parts and str(p)==name
    return p


def command(argv):
    ap=argparse.ArgumentParser(description=__doc__)
    subs=ap.add_subparsers(dest='step',required=True)
    prepare=subs.add_parser('prepare')
    seal=subs.add_parser('seal')
    run=subs.add_parser('qualify')
    finish=subs.add_parser('finish')
    prepare.add_argument('--phase',choices=tuple(M['KITS']),required=True)
    prepare.add_argument('--stage',required=True)
    prepare.add_argument('--revision',required=True)
    prepare.add_argument('--report',nargs=2,required=True)
    prepare.add_argument('--staged253',nargs=6,metavar=B['NAMES'])
    prepare.add_argument('--claim253')
    prepare.add_argument('--completion253')
    seal.add_argument('--stage',required=True)
    seal.add_argument('--plan-sha',required=True)
    run.add_argument('--phase',choices=tuple(M['KITS']),required=True)
    run.add_argument('--request-sha',required=True)
    run.add_argument('--negative-drain')
    finish.add_argument('--negative-drain',required=True)
    finish.add_argument('--positive-drain',required=True)
    finish.add_argument('--stage',required=True)
    args=ap.parse_args(argv)
    if args.step=='prepare':
        assert M['digest'](args.revision,40)
        path=absolute(args.report[0])
        assert path.parent.parent==Q['OBSERVATIONS'] and path.name=='completion.json'
        assert M['digest'](args.report[1])
        absolute(args.stage)
        B['arguments'](B['ORIGINAL'],args.staged253,args.claim253,args.completion253)
        v=[*SUDO,*PYTHON,str(HERE/'prepare.py'),'--revision',args.revision,'--phase',args.phase,
           '--stage',args.stage,'--report',*args.report,'--parent-confirmation',G['CONFIRM']['sha256'],
           '--parent-drain',G['DRAIN']['sha256']]
        for key,digest in zip(Q['KEYS'],Q['CONTROLS'],strict=True):
            v+=['--'+key.replace('_','-'),digest]
        if args.staged253:
            v+=['--staged253',*args.staged253]
        if args.claim253:
            v+=['--claim253',args.claim253]
        if args.completion253:
            v+=['--completion253',args.completion253]
        return v
    if args.step=='seal':
        assert M['digest'](args.plan_sha)
        return [*SUDO,str(SEALER),str(absolute(args.stage)/'deployment-plan.json'),
            '--plan-sha256',args.plan_sha,'--self-sha256',Q['SEALER']]
    if args.step=='qualify':
        assert M['digest'](args.request_sha)
        assert (args.phase=='worker-eof')==(args.negative_drain is not None)
        unit='foundation212-91692166-'+args.phase+'-controller-joint-dec13-v1.scope'
        cmd=[*SUDO,'systemd-run','--scope','--quiet','--unit='+unit,'--property=MemoryMax=512M',
             '--property=MemorySwapMax=0','--',*PYTHON,str(M['KITS'][args.phase]/'qualify.py'),args.request_sha]
        if args.negative_drain:
            assert M['digest'](args.negative_drain) and args.negative_drain!=args.request_sha
            cmd.append(args.negative_drain)
        return cmd
    assert args.step=='finish'
    assert M['digest'](args.negative_drain) and M['digest'](args.positive_drain)
    assert args.positive_drain!=args.negative_drain
    assert absolute(args.stage).parent==Path('/home/ubuntu/.jetstreamer-private')
    return [*SUDO,*PYTHON,str(HERE/'finish.py'),'--negative-drain',args.negative_drain,
        '--positive-drain',args.positive_drain,'--stage',args.stage]


if __name__=='__main__':
    import sys
    assert __debug__
    cmd=command(sys.argv[1:])
    print(json.dumps(dict(argv=cmd,command=shlex.join(cmd),executed=False)))
