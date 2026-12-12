"""Prepare the two no-clobber metadata deployments. Does not admit any actor."""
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
KIT = V/'horizon229-98994104-namespace-build-dec12-v1'
NAMES = V/'horizon229-98994104-checkpoint-names-dec12-v1'
UNIT = 'qa-foundation-229-98994104-namespace-build-dec12-v1.service'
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
    parser.add_argument('--report-completion',required=True,nargs=2)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0
    g=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
    git=lambda *a: subprocess.check_output([*g,*a])
    assert not git('status','--porcelain')
    head=git('rev-parse','HEAD').decode().strip()
    remote=git('ls-remote','origin','refs/heads/account-updates').decode().split()[0]
    assert git('rev-parse','origin/account-updates').decode().strip()==remote
    git('merge-base','--is-ancestor',head,remote)
    packet=bound(dict(path=str(SOURCE),sha256=SOURCE_SHA))
    assert snapshot_names(packet)==(NAMESPACE/'epoch-hashes.txt').read_bytes()
    recipe=json.loads((HERE/'native-build-recipe.json').read_bytes())
    controls=[HERE/n for n in ['admit.py','build.py','native-build-recipe.json','finish.py']]
    files=[*(Path(name) for name in recipe['sources']),*controls,HERE/'prepare.py']
    hashes={str(p.relative_to(TREE)):digest(p) for p in files}
    for name,sha in hashes.items():
        assert hashlib.sha256(git('show',remote+':'+name)).hexdigest()==sha,name
    for name,sha in recipe['sources'].items(): assert digest(Path(name))==sha,name
    completion=dict(path=args.report_completion[0],sha256=args.report_completion[1])
    observer=bound(bound(completion)['observer'])
    deadline=observer['cadence']['next_routine_observation_not_before_utc']
    stage=args.stage
    assert stage.is_absolute() and stage.parent.resolve(strict=True)==stage.parent
    assert not KIT.exists() and not NAMES.exists()
    stage.mkdir(mode=0o700)
    write(stage/'sources.json',dict(schema='foundation-229-98994104-namespace-build-sources-v1',
        kit=str(KIT),unit=UNIT,source_checkout=str(TREE),source_hashes=hashes,required_commits=[head],
        retained_source=ref(SOURCE),report_completion=completion,next_routine_not_before_utc=deadline,compiler_started=False))
    plans=[plan(stage,KIT,[*controls,stage/'sources.json']),plan(stage,NAMES,[NAMESPACE/'epoch-hashes.txt'])]
    assert digest(SEALER)==SEALER_SHA
    if args.seal:
        for r in plans:
            subprocess.run([SEALER,r['path'],'--plan-sha256',r['sha256'],'--self-sha256',SEALER_SHA],check=True)
        (KIT/'output').mkdir(mode=0o700)
    print(json.dumps(dict(plans=plans,sealed=args.seal,compiler_started=False)))

if __name__=='__main__':
    main()
