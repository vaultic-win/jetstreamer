"""Bind qualified builds, Rust-seal and install idle verification, then check replay."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
STATE=Path('/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1')
VERIFY=Path('/var/lib/jetstreamer/horizon212-91685157-retained-private-verification-v1')
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


OPERATOR=STATE.parent/'horizon212-91685157-noexec-issuer-dec12-v2'
ORIGINAL_REVISION='ddefcbe91f9987f8fbe0a0a6ea7aa18786264712'
OPERATOR_SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_operator/'
ORIGINAL_SEALS=('7ad10901c37708813b6c6cdb60b147de44028ecd8937ab65e97f8bbaaa5baaa2',
                'deaf75ea443c475676d4b9de97b86319d409300e1ef3aefb7fd8dc2c147e3c90')


def cmd(*args):
    return json.loads(subprocess.check_output(['/usr/bin/python3','-IB',*map(str,args)],timeout=240))
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for kind in ('roster','collector','fleet'):cli.add_argument('--'+kind,required=True,type=Path)
    cli.add_argument('--revision',required=True)
    cli.add_argument('--operator-revision',required=True)
    cli.add_argument('--verification-stage',required=True,type=Path)
    args=cli.parse_args()
    assert os.geteuid()==0 and __debug__
    assert args.revision==ORIGINAL_REVISION
    v=runpy.run_path(str(OPERATOR/'launch.py'));h=v['common']()
    for directory in (STATE,STATE/'assets'):
        h['bound'](h['reference'](directory/'deployment-seal-receipt.json'))
    # seal_dispatch checks actual PID 1 success, drain and all current source maps.
    release=cmd(HERE/'seal_dispatch.py','--roster',args.roster,'--collector',args.collector,'--fleet',args.fleet,'--revision',args.revision,'--operator-revision',args.operator_revision)
    prepared=cmd(STATE/'prepare_verification.py',release['sha256'],args.revision,'--stage',args.verification_stage)
    assert prepared['canonical_state_created'] is False and not prepared['units_installed']
    assert not VERIFY.exists() and hashlib.sha256(SEALER.read_bytes()).hexdigest()==SEALER_SHA
    plan=prepared['plan'];h['bound'](plan)
    subprocess.run([str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],check=True,timeout=120)
    seal=h['reference'](VERIFY/'deployment-seal-receipt.json')
    hook=cmd(STATE/'prepare_verification.py',release['sha256'],args.revision,'--install')
    check=cmd(OPERATOR/'launch.py','check',release['sha256'])
    assert check['startup_scope_verified'] and not check['admission_issued'] and not check['worker_started']
    command=['sudo','-n','systemd-run','--scope','--quiet','--unit=foundation212-91685157-retained-disk-startup-v1.scope','--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(OPERATOR/'launch.py'),'launch',release['sha256']]
    builds={kind:h['reference'](getattr(args,kind)) for kind in ('roster','collector','fleet')}
    proof=h['publish'](STATE/'qualified-controls-handoff.json',dict(release=release,root_issuer=h['bound'](release)['root_issuer'],installation=hook['installation'],scope=hook['scope'],verification_seal=seal,check=check,native_builds=builds,source_revision=args.revision,command=command,producer_admitted=False,publication_authorized=False))
    print(json.dumps(dict(handoff=proof,release=release,installation=hook['installation'],command=command)),flush=True)
if __name__=='__main__':main()
