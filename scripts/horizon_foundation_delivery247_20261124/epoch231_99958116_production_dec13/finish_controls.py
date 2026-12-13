"""Prepare/install the private verifier and validate the startup without admitting replay."""
from pathlib import Path
import argparse
import json
import os
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operator.py'))
C,I,VERIFY,STATE=(O[k] for k in ('C','I','VERIFY','STATE'))


def command(*argv):
    return json.loads(subprocess.check_output(['/usr/bin/python3','-IB',*map(str,argv)],timeout=360))


def startup(release):
    C['exact'](release,STATE/('dispatch-release-'+release['sha256']+'.json'))
    return ['sudo','-n','systemd-run','--scope','--quiet','--unit='+O['STARTUP_SCOPE'],'--property=MemoryMax=512M',
        '--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(O['OPERATOR']/'launch.py'),'launch',release['sha256']]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--qualified',nargs=2,required=True,metavar=('PATH','SHA256'))
    parser.add_argument('--verification-stage',type=Path,required=True)
    args=parser.parse_args()
    assert __debug__ and not os.geteuid() and HERE==O['OPERATOR']
    assert args.verification_stage.is_absolute() and not os.path.lexists(args.verification_stage)
    assert args.verification_stage.resolve()==args.verification_stage
    release=command(HERE/'seal_release.py','--revision',args.revision,'--qualified',*args.qualified)
    body=I['read'](release)
    cmd=startup(release)
    assert body['qualified_controls']==C['ref'](*args.qualified)
    prepare=HERE/'prepare_verification.py'
    setup=command(prepare,release['sha256'],args.revision,'--stage',args.verification_stage)
    assert setup['units_installed'] is setup['canonical_state_created'] is False and not os.path.lexists(VERIFY)
    plan=setup['plan']
    assert I['read'](plan)['destination']==str(VERIFY)
    sel=O['SEALER']
    assert I['ref'](sel['path'])==sel
    subprocess.run([sel['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sel['sha256']],
                   stdout=subprocess.PIPE,check=True,timeout=120)
    installed=command(prepare,release['sha256'],args.revision,'--install')
    assert installed['scope']==setup['scope']
    result=command(HERE/'launch.py','check',release['sha256'])
    assert result['static_scope_verified'] is True and result['admission_issued'] is result['worker_started'] is False
    handoff=I['save'](STATE/'qualified-controls-handoff.json',dict(release=release,installation=installed['installation'],
        scope=installed['scope'],verification_seal=I['ref'](VERIFY/'deployment-seal-receipt.json'),check=result,
        native_builds=body['native_builds'],source_revision=body['source_revision'],operator_revision=args.revision,
        qualified_controls=body['qualified_controls'],transition227=body['transition227'],
        command=cmd,producer_admitted=False,publication_authorized=False),0o400,0)
    print(json.dumps(dict(handoff=handoff,release=release,installation=installed['installation'],command=cmd)))


if __name__=='__main__':main()
