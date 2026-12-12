"""Render the extra E212 root issuer plan without modifying either sealed original."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
STATE = Path('/var/lib/jetstreamer/horizon212-91685157-retained-disk-dec12-v1')
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
EXPECTED_METADATA = {'recorded-extent.json': '71088835e6dad4f7646f546531b0d9de628a443958206c77431161c25388b0b0', 'compiled-source.json': '478257fb01e818fbb4058968973e5533051829f504a2322f65b23bf7dc1e1e37', 'profile.json': '489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40', 'prospective-inputs.json': 'ab5e10a8cab7a047a79ab657ab2de69eb81b257afd168789b017b62e389bf714', 'preflight.json': '13de8a6e226fd44e356589c4880050cebc51ea7a0e12f04db371ad659edcb27d'}
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def ref(path): return dict(path=str(path),sha256=sha(path))
def put(path,body):
    data=(json.dumps(body,indent=2,sort_keys=True)+'\n').encode()
    with path.open('xb') as out:
        os.fchmod(out.fileno(),0o400);out.write(data);out.flush();os.fsync(out.fileno())
    return ref(path)
def git(*args):
    return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=30)
def source(path,revision):
    assert git('show',revision+':'+str(path.relative_to(TREE)))==path.read_bytes(),path
    return path


OPERATOR=STATE.parent/'horizon212-91685157-noexec-issuer-dec12-v2'
ORIGINAL_REVISION='ddefcbe91f9987f8fbe0a0a6ea7aa18786264712'
OPERATOR_SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_operator/'
ORIGINAL_SEALS=('7ad10901c37708813b6c6cdb60b147de44028ecd8937ab65e97f8bbaaa5baaa2',
                'deaf75ea443c475676d4b9de97b86319d409300e1ef3aefb7fd8dc2c147e3c90')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--operator-revision',required=True)
    p.add_argument('--stage',required=True,type=Path)
    args=p.parse_args()
    assert os.geteuid()==0 and __debug__ and args.stage.is_absolute()
    assert args.stage.resolve()==args.stage and not os.path.lexists(args.stage)
    assert not os.path.lexists(OPERATOR) and not os.path.lexists(STATE/'admission.json')
    rev=args.operator_revision
    tip=git('rev-parse','origin/account-updates').decode().strip()
    assert git('rev-parse','HEAD').decode().strip()==rev and not git('status','--porcelain')
    git('merge-base','--is-ancestor',ORIGINAL_REVISION,rev)
    git('merge-base','--is-ancestor',rev,tip)
    for name in ('launch.py','issue.py','seal_dispatch.py','finish_controls.py','prepare_operator.py'):
        for commit in (rev,tip):source(HERE/name,commit)
    seals=[]
    for d,want in zip((STATE,STATE/'assets'),ORIGINAL_SEALS,strict=True):
        receipt=d/'deployment-seal-receipt.json'
        assert sha(receipt)==want
        document=json.loads(receipt.read_bytes())
        assert document['destination']==str(d) and document['sealer_sha256']==SEALER_SHA
        for m in document['members']:assert sha(d/m['name'])==m['sha256']
        seals.append(ref(receipt))
    assert sha(SEALER)==SEALER_SHA
    paths=['launch.py','issue.py']
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(OPERATOR),
         members=[dict(name=name,source=str(HERE/name),sha256=sha(HERE/name),mode=0o444) for name in paths])
    args.stage.mkdir(mode=0o700)
    receipt=put(args.stage/'operator-plan.json',plan)
    result=dict(plan=receipt,original_seals=seals,operator_revision=rev,build_revision=ORIGINAL_REVISION,
          original_runtime_unchanged=True,original_assets_unchanged=True,publication_authorized=False,
          command=[str(SEALER),receipt['path'],'--plan-sha256',receipt['sha256'],'--self-sha256',SEALER_SHA])
    proof=put(args.stage/'prepared-operator.json',result)
    print(json.dumps(dict(prepared=proof,**result)))
if __name__=='__main__':main()
