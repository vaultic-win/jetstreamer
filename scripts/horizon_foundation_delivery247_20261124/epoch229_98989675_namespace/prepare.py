"""Prepare the no-clobber compiler kit using the existing sealed checkpoint names. Does not admit any actor."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
NAMESPACE = HERE.parent/'epoch229_98994104_namespace'
V = Path('/var/lib/jetstreamer')
KIT = V/'horizon229-98994104-bank98989675-namespace-build-dec12-v1'
NAMES = V/'horizon229-98994104-checkpoint-names-dec12-v1'
UNIT = 'qa-foundation-229-98994104-bank98989675-namespace-build-dec12-v1.service'
SOURCE = V/'horizon229-98994104-retained-source-build-dec11-v1/output/source-candidate.json'
SOURCE_SHA = '8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b'
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'

def digest(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def ref(p):
    return dict(path=str(p),sha256=digest(p))

def bound(r):
    p=Path(r['path'])
    m=p.lstat()
    assert p.resolve(strict=True)==p and p.is_file() and m.st_uid==0 and not m.st_mode&0o222
    assert ref(p)==r
    return json.loads(p.read_bytes())

def write(p, value):
    with p.open('x') as f:
        os.fchmod(f.fileno(),0o400)
        json.dump(value,f,sort_keys=True,indent=2)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())
    return ref(p)

def plan(stage,destination,files):
    return write(stage/(destination.name+'.json'),dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(destination),members=[dict(name=p.name,source=str(p),sha256=digest(p),mode=0o444) for p in files]))

def snapshot_names(packet):
    meta=packet['snapshot_metadata']
    assert meta['fresh_terminal_metadata_authenticated'] is False
    keys=['bootstrap','direct_alternative','terminal']
    rows=[Path(meta[k]['name']).name for k in keys]
    assert [int(s.split('-')[1]) for s in rows]==[98978468,98986209,98994104]
    return ('\n'.join(rows)+'\n').encode()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection',required=True,nargs=2)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    g=['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE)]
    git=lambda *a: subprocess.check_output([*g,*a])
    assert not git('status','--porcelain')
    head=git('rev-parse','HEAD').decode().strip()
    remote=subprocess.check_output(['runuser','-u','ubuntu','--','git','--no-replace-objects','-C','/home/ubuntu/workspace/jetstreamer','ls-remote','origin','refs/heads/account-updates']).decode().split()[0]
    assert git('rev-parse','origin/account-updates').decode().strip()==remote
    git('merge-base','--is-ancestor',head,remote)
    packet=bound(dict(path=str(SOURCE),sha256=SOURCE_SHA))
    assert snapshot_names(packet)==(NAMESPACE/'epoch-hashes.txt').read_bytes()
    recipe=json.loads((HERE/'native-build-recipe.json').read_bytes())
    controls=[HERE/n for n in ['admit.py','build.py','native-build-recipe.json','finish.py','selection.py','fixture.py','fixture_eof.py','guard_proof.py','worker_exec_probe.py','mount_namespace.py','qualification.py']]
    files=[*(Path(name) for name in recipe['sources']),*controls,HERE/'prepare.py']
    hashes={str(p.relative_to(TREE)):digest(p) for p in files}
    for name,sha in hashes.items():
        assert hashlib.sha256(git('show',remote+':'+name)).hexdigest()==sha,name
    for name,sha in recipe['sources'].items(): assert digest(Path(name))==sha,name
    assert recipe['required_passes']==14 and len(recipe['commands'])==16
    # Signed wires are worker inputs. The parent binds the corresponding worker
    # image and registers its own copy routine in its native dependency file.
    for name,expected in {
        'historical-runtime/fixtures/epoch229-98989675-tx469.bin':'a3026794c9625e90ddf3b7c38291481e19b7c64278c76a9e1e762e6698a07d87',
        'historical-runtime/fixtures/epoch229-98989676-tx0.bin':'25bb7e51c9792631e58dd7d3d0603749e737fcbcc7fcc21db31d7d6f1f269697',
        'historical-runtime/v1_6_20/worker/src/main.rs':'6c73f14d712e7e82cad2e9c78417a31ddc87286e99af5d8f639f42d23320dcd4',
        'jetstreamer-node/src/historical.rs':'b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
    }.items():
        assert hashlib.sha256(git('show','2c41352a89e42f26d0ee0a344e36763aa760de70:'+name)).hexdigest()==expected
        assert hashes[name]==expected
    sr=dict(path=args.selection[0],sha256=args.selection[1])
    subprocess.run(['/usr/bin/python3','-IB',HERE/'selection.py','check',sr['path'],sr['sha256']],check=True)
    assert digest(NAMES/'epoch-hashes.txt')=='c1141c63faf91ce590a3cbe5ba79251e041d4ed66914cdb33e71a661715f036d'
    assert (NAMES/'epoch-hashes.txt').read_bytes()==snapshot_names(packet)
    stage=args.stage
    assert stage.is_absolute() and stage.parent.resolve(strict=True)==stage.parent
    assert not KIT.exists()
    stage.mkdir(mode=0o700)
    write(stage/'sources.json',dict(schema='foundation-229-98994104-bank98989675-namespace-build-sources-v1',
        kit=str(KIT),unit=UNIT,source_checkout=str(TREE),source_hashes=hashes,required_commits=[head],
        retained_source=ref(SOURCE),control_selection=sr,compiler_started=False))
    plans=[plan(stage,KIT,[*controls,stage/'sources.json'])]
    assert digest(SEALER)==SEALER_SHA
    if args.seal:
        for r in plans:
            subprocess.run([SEALER,r['path'],'--plan-sha256',r['sha256'],'--self-sha256',SEALER_SHA],check=True)
        (KIT/'output').mkdir(mode=0o700)
    print(json.dumps(dict(plans=plans,sealed=args.seal,compiler_started=False)))

if __name__=='__main__':
    main()
