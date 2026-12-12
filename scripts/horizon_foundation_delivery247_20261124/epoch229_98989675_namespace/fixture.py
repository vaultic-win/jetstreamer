"""Prepare or run one phase of the private sixth-parent worker-denial fixture."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import runpy
import re
import stat
import subprocess

V=Path('/var/lib/jetstreamer')
PRIVATE=Path('/home/ubuntu/.jetstreamer-private')
BASENAME='horizon229-98994104-bank98989675'
COMPILER=V/(BASENAME+'-namespace-build-dec12-v1')
KIT=V/(BASENAME+'-namespace-dec12-v1')
REC=V/(BASENAME+'-fixture-receipts-dec12-v1')
ACCEPT=COMPILER/'accepted-build.json'
SEALER=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(reference):
    path=Path(reference['path'])
    st=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(st.st_mode)
    assert st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222 and st.st_size<=1<<20
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==reference['sha256']
    return json.loads(raw)


def verify_build(accept,selected):
    assert accept['schema']=='foundation-229-98994104-bank98989675-namespace-helper-accepted-v1'
    assert accept['tests_passed']==14 and accept['fixture_admitted'] is False
    assert accept['replay_admitted'] is accept['publication_authorized'] is False
    assert accept['parent_drain']==selected['parent_drain'] and accept['parent_confirmation']==selected['confirmation']
    assert accept['physical_drain']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert re.fullmatch('[a-f0-9]{32}',accept['invocation_id']) and int(accept['invocation_id'],16)
    assert accept['pid1_success']['INVOCATION_ID']==accept['invocation_id']
    assert accept['pid1_success']['__CURSOR'] and re.fullmatch('[a-f0-9]{32}',accept['pid1_success']['_BOOT_ID'])
    assert accept['artifact']['path']==str(COMPILER/'output/epoch229-namespace')
    assert accept['compile_receipt']['path']==str(COMPILER/'output/compile-receipt.json')
    assert accept['pid1_success']['UNIT']==accept['unit']=='qa-foundation-229-98994104-bank98989675-namespace-build-dec12-v1.service'
    assert accept['pid1_success']['_PID']=='1' and accept['pid1_success']['_UID']=='0'
    assert accept['pid1_success']['MESSAGE']==accept['unit']+': Deactivated successfully.'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('phase',choices=('prepare','qualify','finalize'))
    ap.add_argument('--stage',type=Path,required=True)
    ap.add_argument('--accepted-sha',required=True)
    ap.add_argument('--selection',nargs=2)
    ap.add_argument('--prepared-sha')
    ap.add_argument('--drain-sha')
    ap.add_argument('--final-stage',type=Path)
    args=ap.parse_args()
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==COMPILER/'fixture.py'
    stage=args.stage
    assert stage.is_absolute() and stage.is_relative_to(PRIVATE) and stage.parent.resolve(strict=True)==stage.parent
    assert (args.selection is None)==(args.phase=='finalize')
    assert (args.prepared_sha is None)==(args.phase=='prepare')
    assert (args.drain_sha is not None)==(args.final_stage is not None)==(args.phase=='finalize')
    selector=runpy.run_path(str(COMPILER/'selection.py'))
    a=selector['adapter']()
    a['Q']['sealed'](COMPILER)
    accept=load(dict(path=str(ACCEPT),sha256=args.accepted_sha))
    compiled=load(accept['compile_receipt'])
    assert compiled['invocation_id']==accept['invocation_id'] and compiled['artifact']==accept['artifact']
    assert compiled['control_selection']==accept['control_selection']
    # Finalization authenticates the historical admission without requiring a
    # second launch window. It cannot admit a service.
    if args.phase=='finalize':
        selected=load(accept['control_selection'])
    else:
        sr=selector['pin'](*args.selection)
        selected=selector['checked_selection'](sr)
    verify_build(accept,selected)
    helper=COMPILER/'output/epoch229-namespace'
    digest=sha(helper)
    assert accept['artifact']==dict(path=str(helper),sha256=digest)
    if args.phase=='prepare':
        release=selected['release']
        assert selected['worker_drain']==a['DRAIN']
        subprocess.run([helper,'prepare',digest,selected['parent_drain']['sha256'],
                        release['path'],release['sha256'],stage,a['DRAIN']['sha256'],*args.selection],check=True)
    prepared=selector['pin'](stage/'prepared.json',args.prepared_sha or sha(stage/'prepared.json'))
    summary=load(prepared)
    assert summary['helper']==accept['artifact']
    assert summary['parent_verified_drain']==selected['parent_drain']
    assert summary['parent_confirmation']==selected['confirmation']
    assert summary['worker_verified_drain']==a['DRAIN'] and summary['native_release']==selected['release']
    deployment=summary['deployment_plan']
    data=load(deployment)
    assert data['destination']==str(KIT) and len(data['members'])==8
    if args.phase=='prepare':
        assert sha(SEALER)==SEALER_SHA
        subprocess.run([SEALER,deployment['path'],'--plan-sha256',deployment['sha256'],'--self-sha256',SEALER_SHA],check=True)
        print(json.dumps(dict(prepared=prepared,deployment_seal=a['Q']['sealed'](KIT,deployment,data))))
        return
    a['Q']['sealed'](KIT,deployment,data)
    plan_sha=summary['fixture_plan']['sha256']
    assert sha(KIT/'epoch229-namespace')==digest and sha(KIT/'fixture-plan.json')==plan_sha
    if args.phase=='qualify':
        # The Rust controller repeats selection, census and fit under the shared lock.
        subprocess.run([KIT/'epoch229-namespace','qualify',plan_sha,*args.selection],check=True)
    else:
        assert sha(REC/'verified-drain.json')==args.drain_sha
        subprocess.run([KIT/'epoch229-namespace','finalize',digest,plan_sha,args.drain_sha,stage,
                        args.prepared_sha,args.final_stage],check=True)


if __name__=='__main__':
    main()
