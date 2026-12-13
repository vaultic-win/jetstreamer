"""Explicit root operations only. Import has no live effects."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
E=runpy.run_path(str(HERE/'compiler_policy.py'))
F=runpy.run_path(str(HERE/'format.py'))
PACKAGE=Path('scripts/horizon_foundation_delivery247_20261124/epoch229_98997265_diagnostic_operator_v2')
SHARED={'peer229.py':('epoch229_99001853_postincident_enrollment_v5/peer229.py','c8f1317f728c9de3fa8900d21ae6d2095b2febeb2d6007dfb0a75ea86652d994'),
        'operator_io.py':('epoch231_99958116_launcher_v4/operator_io.py','471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61')}
MEMBERS=('contract.py','fit.py','role229.py','format.py','runtime.py','prepare.py','qualify.py','chain.py','ledger.py','compiler_policy.py','compiler-members.json','prior_failure.py',*SHARED)
PRIOR='87e1387e3197d4e63f0ded6b1f7bb8d18ca6fdac'
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'


def source_path(n):
    assert n in MEMBERS
    return PACKAGE.parent/SHARED[n][0] if n in SHARED else PACKAGE/n


def member(n):
    return HERE/n if HERE==C['CONTROL'] else HERE.parents[2]/source_path(n)


def encoded(doc):return (json.dumps(doc,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def identity(p):
    p=Path(p);s=p.lstat()
    assert p.is_absolute() and p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return [s.st_dev,s.st_ino,s.st_size,s.st_uid,s.st_gid,s.st_mode,s.st_nlink,s.st_mtime_ns//10**9,s.st_mtime_ns%10**9,s.st_ctime_ns//10**9,s.st_ctime_ns%10**9]


def ref(p):
    p=Path(p);before=identity(p)
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    assert identity(p)==before
    return dict(path=str(p),sha256=h)


def raw(r,limit=32<<20):
    p=Path(r['path']);s=identity(p)
    assert s[3:5]==[0,0] and not s[5]&0o222 and s[2]<=limit
    data=p.read_bytes()
    assert len(data)==s[2] and E['digest'](data)==r['sha256'] and identity(p)==s
    return data


def read(r):return json.loads(raw(r))


def put(p,data):
    p=Path(p);assert p.parent.resolve(strict=True)==p.parent
    with p.open('xb') as f:
        os.fchmod(f.fileno(),0o400);f.write(data if isinstance(data,bytes) else encoded(data));f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
    return ref(p)


def git(tree,*args):
    return subprocess.check_output(['git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree),*args],timeout=45)


def publication(spec,online=False):
    tree=Path(spec['tree']);assert tree.resolve(strict=True)==tree
    assert re.fullmatch('[0-9a-f]{40}',spec['revision'])
    tip=git(tree,'rev-parse','origin/account-updates').decode().strip()
    git(tree,'merge-base','--is-ancestor',PRIOR,spec['revision'])
    git(tree,'merge-base','--is-ancestor',spec['revision'],tip)
    if online:
        remote=subprocess.check_output(['sudo','-n','-u','ubuntu','--preserve-env=SSH_AUTH_SOCK','git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree),'ls-remote','origin','refs/heads/account-updates'],timeout=45).decode().split()
        assert remote==[tip,'refs/heads/account-updates']
    assert set(spec['members'])==set(MEMBERS)
    hashes={str(source_path(n)):sha for n,sha in spec['members'].items()}
    for n,(_,sha) in SHARED.items():assert spec['members'][n]==sha
    assert spec['members']['fit.py']==F['FIT_SHA'] and spec['members']['role229.py']==F['ROLE_SHA']
    hashes.update(E['POLICY']);hashes[E['RUST']]=E['SOURCE_SHA']
    compiler_pins=json.loads(member('compiler-members.json').read_bytes())
    for n,sha in compiler_pins.items():
        source=PACKAGE.parent/SHARED[n][0] if n in SHARED else E['PACKAGE']/n
        hashes[str(source)]=sha
    hashes[str(PACKAGE.parent/'epoch229_98997265_diagnostic_ab/prepare.py')]=spec['original_formatter_sha256']
    for name,sha in hashes.items():
        assert ref(tree/name)['sha256']==sha
        for rev in {spec['revision'],tip}:assert E['digest'](git(tree,'show',rev+':'+name))==sha
    for n,sha in spec['members'].items():assert ref(member(n))['sha256']==sha
    return tip


def sealed(plan_sha):
    assert HERE==C['CONTROL']
    receipt=read(ref(HERE/'deployment-seal-receipt.json'))
    assert receipt['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert receipt['destination']==str(HERE) and receipt['sealer_sha256']==SEALER_SHA and receipt['plan_sha256']==plan_sha
    for k in ('remote_mutations','r2_mutations','publication_authorized','replay_launch_authorized'):assert receipt[k] is False
    rows={x['name']:x for x in receipt['members']}
    assert len(rows)==len(receipt['members']) and set(rows)==set(MEMBERS)|{'sources.json','diagnostic-ab'}
    for n,x in rows.items():
        mode=0o555 if n=='diagnostic-ab' else 0o444
        s=identity(HERE/n);assert s[3:5]==[0,0] and stat.S_IMODE(s[5])==mode
        assert x['mode']==format(mode,'04o') and x['bytes']==s[2] and ref(HERE/n)['sha256']==x['sha256']
    spec=read(ref(HERE/'sources.json'))
    assert spec['schema']=='foundation-229-98997265-ab-operator-spec-v1'
    assert spec['members']=={n:rows[n]['sha256'] for n in MEMBERS}
    qualified=spec['compiler_binding']
    assert qualified['source_sha256']==E['SOURCE_SHA'] and qualified['compiler_members']==json.loads((HERE/'compiler-members.json').read_bytes())
    assert qualified['physically_drained'] is True
    assert spec['compiler_acceptance']==qualified['acceptance'] and spec['artifact']==qualified['artifact']
    assert spec['compiled_source_revision']==qualified['source_revision']
    assert spec['artifact']['sha256']==rows['diagnostic-ab']['sha256']
    assert spec['unit']==C['unit']('capture') and spec['phase']=='A+B'
    assert spec['source_qualified'] is spec['replay_authorized'] is spec['publication_authorized'] is False
    return spec


def fingerprint(paths):
    return {str(p):identity(p) for p in paths}


def unchanged(before):
    assert all(identity(p)==s for p,s in before.items())


def output_identity():
    p=HERE/'output';s=p.lstat()
    assert p.resolve(strict=True)==p and stat.S_ISDIR(s.st_mode) and (s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(0,0,0o700)
    return dict(device=s.st_dev,inode=s.st_ino)
