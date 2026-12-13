"""Seal clone-only controls from the published source; never copy or start a unit."""
import argparse,hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
NAMES=['clone.py','common.py','custody.py','donor.py','qualification.py']
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--stage',type=Path,required=True);a.add_argument('--seal',action='store_true');args=a.parse_args()
    assert __debug__ and os.geteuid()==0
    M=runpy.run_path(str(HERE/'common.py'));Q=runpy.run_path(str(HERE/'qualification.py'));ref=M['ref']
    git=['git','--no-replace-objects','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    g=lambda *a:subprocess.check_output([*git,*a])
    assert not g('status','--porcelain','--untracked-files=all');head=g('rev-parse','HEAD').decode().strip()
    remote=g('ls-remote','origin','refs/heads/account-updates').decode().split()[0];assert remote==g('rev-parse','origin/account-updates').decode().strip();g('merge-base','--is-ancestor',head,'origin/account-updates')
    for name in NAMES+['prepare_clone.py']:assert g('show','origin/account-updates:'+str((HERE/name).relative_to(REPO)))==(HERE/name).read_bytes()
    paths={name:HERE/name for name in NAMES}|Q['public_sources'](REPO,'origin/account-updates')
    kit=M['CLONE'];control=kit/'controls';assert not kit.exists()
    stage=args.stage;assert stage.is_absolute() and not stage.exists();stage.mkdir(mode=0o700)
    binding=dict(schema='foundation-231-99958116-clone-binding-v1',operator_checkout=str(REPO),operator_revision=head,native_release=Q['RELEASE'],members={n:dict(path=str(control/n),sha256=ref(path)['sha256']) for n,path in paths.items()})
    M['save'](stage/'clone-binding.json',binding)
    members=[dict(name=n,source=str(path),sha256=ref(path)['sha256'],mode=0o444) for n,path in paths.items()]+[dict(name='clone-binding.json',source=str(stage/'clone-binding.json'),sha256=ref(stage/'clone-binding.json')['sha256'],mode=0o444)]
    plan=M['save'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members))
    sealer=M['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment';sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853';assert ref(sealer)['sha256']==sha
    command=[str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha]
    if args.seal:kit.mkdir(mode=0o700);subprocess.run(command,check=True)
    print(json.dumps(M['save'](stage/'prepared.json',dict(plan=plan,root_seal_command=['sudo','-n',*command],sealed=args.seal,copy_started=False))))
if __name__=='__main__':main()
