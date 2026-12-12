"""Bind qualified builds, Rust-seal and install idle verification, then check replay."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
STATE=Path('/var/lib/jetstreamer/horizon266-115161723-retained-disk-dec12-v1')
VERIFY=Path('/var/lib/jetstreamer/horizon266-115161723-retained-private-verification-v1')
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'

PUBLISHED_SOURCE_MAP = {'tools/singleton211-launch/src/native262/foundation_roster.rs': 'tools/singleton211-launch/src/native262/foundation_roster_production266_115161723.rs', 'tools/singleton211-launch/src/native262/foundation_roster/focused.rs': 'tools/singleton211-launch/src/native262/foundation_roster/focused_production266_115161723.rs', 'tools/singleton211-launch/src/native262/foundation_roster/disk230.rs': 'tools/singleton211-launch/src/native262/foundation_roster/disk230_production266_115161723.rs', 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs': 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_production266_115161723.rs', 'jetstreamer-r2/src/fleet/focused_foundation.rs': 'jetstreamer-r2/src/fleet/focused_foundation_production266_115161723.rs'}
PRESERVED_PUBLIC_REVISION = 'c00f4e7e9705cbda678fd9ec2130ee17ff33c16f'
def compare_published_sources(git, build, tip):
    revision=build['source_revision']
    for source,digest in build['source_hashes'].items():
        current=PUBLISHED_SOURCE_MAP.get(source,source)
        compiled=git('show',f'{revision}:{source}')
        assert hashlib.sha256(compiled).hexdigest()==digest
        assert git('show',f'{tip}:{current}')==compiled,(source,current)
        if current!=source:
            assert git('show',f'{revision}:{current}')==compiled
            assert git('show',f'{tip}:{source}')==git('show',f'{PRESERVED_PUBLIC_REVISION}:{source}')
    return True


def cmd(*args):
    return json.loads(subprocess.check_output(['/usr/bin/python3','-IB',*map(str,args)],timeout=240))
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for kind in ('roster','collector','fleet'):cli.add_argument('--'+kind,required=True,type=Path)
    cli.add_argument('--revision',required=True)
    cli.add_argument('--verification-stage',required=True,type=Path)
    args=cli.parse_args()
    assert os.geteuid()==0 and __debug__
    v=runpy.run_path(str(STATE/'launch.py'));h=v['common']()
    for directory in (STATE,STATE/'assets'):
        h['bound'](h['reference'](directory/'deployment-seal-receipt.json'))
    # seal_dispatch checks actual PID 1 success, drain and all current source maps.
    release=cmd(HERE/'seal_dispatch.py','--roster',args.roster,'--collector',args.collector,'--fleet',args.fleet,'--revision',args.revision)
    prepared=cmd(STATE/'prepare_verification.py',release['sha256'],args.revision,'--stage',args.verification_stage)
    assert prepared['canonical_state_created'] is False and not prepared['units_installed']
    assert not VERIFY.exists() and hashlib.sha256(SEALER.read_bytes()).hexdigest()==SEALER_SHA
    plan=prepared['plan'];h['bound'](plan)
    subprocess.run([str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER_SHA],check=True,timeout=120)
    seal=h['reference'](VERIFY/'deployment-seal-receipt.json')
    hook=cmd(STATE/'prepare_verification.py',release['sha256'],args.revision,'--install')
    check=cmd(STATE/'launch.py','check',release['sha256'])
    assert check['startup_scope_verified'] and not check['admission_issued'] and not check['worker_started']
    command=['sudo','-n','systemd-run','--scope','--quiet','--unit=foundation266-115161723-retained-disk-startup-v1.scope','--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(STATE/'launch.py'),'launch',release['sha256']]
    builds={kind:h['reference'](getattr(args,kind)) for kind in ('roster','collector','fleet')}
    proof=h['publish'](STATE/'qualified-controls-handoff.json',dict(release=release,installation=hook['installation'],scope=hook['scope'],verification_seal=seal,check=check,native_builds=builds,source_revision=args.revision,command=command,producer_admitted=False,publication_authorized=False))
    print(json.dumps(dict(handoff=proof,release=release,installation=hook['installation'],command=command)),flush=True)
if __name__=='__main__':main()
