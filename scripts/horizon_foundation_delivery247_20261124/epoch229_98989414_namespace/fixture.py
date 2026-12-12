"""Drive one fifth-generation namespace operation from the accepted compiler and receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

V = Path('/var/lib/jetstreamer')
PRIVATE = Path('/home/ubuntu/.jetstreamer-private')
BASENAME = 'horizon229-98994104-bank98989414'
COMPILER = V / (BASENAME+'-namespace-build-dec12-v1')
KIT = V / (BASENAME+'-namespace-dec12-v1')
REC = V / (BASENAME+'-fixture-receipts-dec12-v1')
PARENT_SHA = 'ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07'
WORKER_SHA = 'adb59d9ec659c63407038b630a6ae7af1729763f887c53761ca8070ad1a7583f'
SEALER = V / 'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(ref):
    path = Path(ref['path'])
    assert path.resolve(strict=True) == path and path.is_file()
    st = path.stat()
    assert st.st_uid == 0 and st.st_nlink == 1 and st.st_mode & 0o222 == 0
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == ref['sha256']
    return json.loads(raw)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_subparsers(dest='phase', required=True)
    for phase in ('prepare', 'qualify', 'finalize'):
        parser = modes.add_parser(phase)
        parser.add_argument('--stage', type=Path, required=True)
        if phase != 'finalize':
            parser.add_argument('--selection', nargs=2, required=True)
        else:
            parser.add_argument('--final-stage', type=Path, required=True)
    args = ap.parse_args()
    assert __debug__ and os.geteuid() == 0
    stage = args.stage
    assert stage.is_absolute() and stage.is_relative_to(PRIVATE)
    accept = load(dict(path=str(COMPILER/'accepted-build.json'),sha256=sha(COMPILER/'accepted-build.json')))
    helper = COMPILER/'output/epoch229-namespace'
    digest = sha(helper)
    assert accept['artifact'] == dict(path=str(helper), sha256=digest)
    assert accept['tests_passed'] == 11
    if args.phase == 'prepare':
        subprocess.run([sys.executable, '-IB', COMPILER/'selection.py', 'check', *args.selection],check=True)
        selected = load(dict(zip(('path','sha256'), args.selection)))
        release = selected['release']
        subprocess.run([helper,'prepare',digest,PARENT_SHA,release['path'],release['sha256'],stage,WORKER_SHA,*args.selection],check=True)
    summary = load(dict(path=str(stage/'prepared.json'),sha256=sha(stage/'prepared.json')))
    assert summary['helper'] == accept['artifact']
    if args.phase == 'prepare':
        deployment = summary['deployment_plan']
        assert load(deployment)['destination'] == str(KIT) and sha(SEALER) == SEALER_SHA
        subprocess.run([SEALER,deployment['path'],'--plan-sha256',deployment['sha256'],'--self-sha256',SEALER_SHA],check=True)
        return
    plan_sha = summary['fixture_plan']['sha256']
    assert sha(KIT/'epoch229-namespace') == digest and sha(KIT/'fixture-plan.json') == plan_sha
    if args.phase == 'qualify':
        subprocess.run([KIT/'epoch229-namespace','qualify',plan_sha,*args.selection],check=True)
    else:
        subprocess.run([KIT/'epoch229-namespace','finalize',digest,plan_sha,sha(REC/'verified-drain.json'),stage,
                        sha(stage/'prepared.json'),args.final_stage],check=True)


if __name__ == '__main__':
    main()
