"""Shared operator helpers. Importing this module never requests a census or runs a command."""
from pathlib import Path
import hashlib
import json
import os
import re
import runpy
import stat
import subprocess

if not __debug__:
    raise RuntimeError('Assertions required')
HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/'compare.py'))
DONOR = '999422288a529f8b22b7680fb9545eefede0de5f'
PRICING = ('epoch230_99695961_matrix_v1059/pricing.py', 'c16e4869dbb9b80fe3d685ad82bca2e04717b7804df80b773683d3a818b10e62')
SHARED = {
    'capture.py': ('epoch212_three_compact_v1060/capture.py',C['CAPTURE_SHA']),
    'prior_compare.py': ('epoch212_after91692166_compare/compare.py',C['PRIOR_SHA']),
    'peer229.py': ('epoch229_99001853_postincident_enrollment_v5/peer229.py',
                   'c8f1317f728c9de3fa8900d21ae6d2095b2febeb2d6007dfb0a75ea86652d994'),
    'operator_io.py': ('epoch231_99958116_launcher_v4/operator_io.py',
                       '471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61'),
}
MEMBERS = ('alternate_headers.py','compare.py', 'runtime.py', 'prepare.py', 'contract.py', 'fit.py', 'actor.py', 'qualify.py', *SHARED)
PACKAGE = C['PACKAGE'].with_name('epoch212_alternate_finality_v1062')
PRIOR = '8f52a13c34258197d2012d53ea99ae11d848bcc8'
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'


def source_path(name):
    assert name in MEMBERS
    return PACKAGE.parent/SHARED[name][0] if name in SHARED else PACKAGE/name


def member(name):
    assert name in MEMBERS
    if HERE in C['KITS'].values():
        return HERE/name
    return HERE.parents[2]/source_path(name)


def pricing_source(body):
    old = b"x['epoch']==230"
    new = b"x['epoch']==212"
    assert C['digest'](body)==PRICING[1] and body.count(old)==1
    return body.replace(old,new)


def encoded(doc):
    return (json.dumps(doc, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def reference(path):
    path = Path(path)
    st = path.lstat()
    assert path.is_absolute() and path.resolve(strict=True) == path and stat.S_ISREG(st.st_mode)
    with path.open('rb') as source:
        sha = hashlib.file_digest(source, 'sha256').hexdigest()
    assert C['identity'](st) == C['identity'](path.lstat())
    return dict(path=str(path), sha256=sha)


def bound(ref):
    p = Path(ref['path'])
    assert not p.lstat().st_mode & 0o222
    data = C['stable'](p,32 << 20,uid=0)
    assert ref == dict(path=str(p),sha256=C['digest'](data))
    return json.loads(data)


def module(path, digest):
    path = Path(path)
    data = C['stable'](path,8 << 20,uid=0)
    assert not path.lstat().st_mode & 0o222 and C['digest'](data) == digest
    return runpy.run_path(str(path))


def put(path, data):
    path = Path(path)
    assert path.parent.resolve(strict=True) == path.parent
    with path.open('xb') as out:
        os.fchmod(out.fileno(),0o400)
        out.write(data if isinstance(data,bytes) else encoded(data))
        out.flush()
        os.fsync(out.fileno())
    fd = os.open(path.parent,os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return reference(path)


def git(tree,*args):
    return subprocess.check_output(['git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree),*args],timeout=45)


def publication(spec, online=False):
    tree = Path(spec['tree'])
    assert tree.is_absolute() and tree.resolve(strict=True) == tree
    tip = git(tree,'rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',spec['revision'])
    for parent in (PRIOR,DONOR):
        git(tree,'merge-base','--is-ancestor',parent,spec['revision'])
    git(tree,'merge-base','--is-ancestor',spec['revision'],tip)
    if online:
        remote = subprocess.check_output(['sudo','-n','-u','ubuntu','--preserve-env=SSH_AUTH_SOCK',
                 'git','-c','safe.directory='+str(tree),'-C',str(tree),'ls-remote','origin','refs/heads/account-updates'],timeout=45).decode().split()
        assert remote == [tip,'refs/heads/account-updates']
    assert set(spec['members']) == set(MEMBERS)
    hashes = {str(source_path(name)):sha for name,sha in spec['members'].items()}
    for name,(_,digest) in SHARED.items():
        assert spec['members'][name] == digest
    pricing = str(PACKAGE.parent/PRICING[0])
    hashes[pricing] = PRICING[1]
    assert C['digest'](pricing_source(git(tree,'show',DONOR+':'+pricing))) == spec['members']['fit.py']
    hashes.update({str(C['PACKAGE']/name):sha for name,sha in C['POLICY'].items()})
    hashes[C['PRIOR']['RUST']]=C['PRIOR']['SOURCE_SHA']
    assert spec['members']['capture.py']==C['CAPTURE_SHA']
    hashes[str(Path(C['RUST']).with_name('epoch212_three_compact_v1060.rs'))]=C['DIAGNOSTIC_SHA']
    assert spec['members']['alternate_headers.py']==C['ALT_SHA']
    hashes[C['RUST']] = C['SOURCE_SHA']
    for name,sha in hashes.items():
        assert reference(tree/name)['sha256'] == sha
        for rev in {spec['revision'],tip}:
            assert C['digest'](git(tree,'show',rev+':'+name)) == sha
    for name,sha in spec['members'].items():
        assert reference(member(name))['sha256'] == sha
    assert encoded(C['recipes'](tree,spec['alternate'])) == encoded(spec['recipes'])
    assert C['rpc_review'](tree)[1] == spec['capture']
    return tip


def sealed(folder, plan):
    receipt = bound(reference(folder/'deployment-seal-receipt.json'))
    assert receipt['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert receipt['remote_mutations'] is receipt['r2_mutations'] is False
    assert receipt['destination'] == str(folder) and receipt['sealer_sha256'] == SEALER_SHA
    assert receipt['plan_sha256'] == plan and receipt['publication_authorized'] is False
    assert receipt['replay_launch_authorized'] is False
    members = {r['name']:r for r in receipt['members']}
    assert len(members)==len(receipt['members'])
    assert set(members) == set(MEMBERS) | {'sources.json'}
    for name,row in members.items():
        data = C['stable'](folder/name,1<<20,uid=0,mode=0o444)
        assert row['mode']=='0444' and row['bytes']==len(data) and (folder/name).lstat().st_gid==0
        assert row['sha256'] == C['digest'](data)
    spec = bound(reference(folder/'sources.json'))
    assert spec['members'] == {k:members[k]['sha256'] for k in MEMBERS}
    assert spec['schema']=='foundation-e212-alternate-finality-spec-v1'
    assert all(spec['members'][name]==row[1] for name,row in SHARED.items())
    assert folder == C['KITS'][spec['mode']]
    assert spec['unit'] == C['UNITS'][spec['mode']]
    assert spec['source_qualified'] is spec['replay_admitted'] is spec['publication_authorized'] is False
    assert spec['cpus'] == [20,21] and spec['seconds'] == 120 and spec['disk'] == 128<<20
    assert spec['ram']==1<<30 and spec['mode']=='verify' and spec['original_failure']==C['FAILURES']
    return spec


def prior(spec,physical=False):
    assert spec['mode']=='verify' and spec['original_failure']==C['FAILURES']
    docs={name:bound(r) for name,r in C['FAILURES'].items()}
    C['refusal'](docs)
    rpc,checked=C['rpc_review'](Path(spec['tree']))
    assert checked==spec['capture']
    evidence,_=C['header_review'](spec['headers'],rpc)
    assert evidence['summary']==spec['header_observations']
    assert spec['prior_diagnostic']==C['DIAGNOSTIC'] and spec['headers']==C['DIAGNOSTIC']['headers']
    C['diagnostic_review'](Path(spec['tree']))
    alt=spec['alternate']
    assert C['alternate_review'](alt['retrieval'],alt['drain'])==alt
    if physical:
        helper=module(member('operator_io.py'),SHARED['operator_io.py'][1])
        assert helper['closed'](C['UNIT']) and helper['closed'](docs['accepted_build']['unit'])
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        assert boot==C['BOOT']==docs['drain']['boot']
        a=docs['accepted_build']
        assert a['pid1_success']==helper['success'](a['unit'],a['invocation_id'],boot)['__CURSOR']
        diagnostic=bound(C['DIAGNOSTIC']['accepted'])
        assert helper['closed'](diagnostic['unit'])
        assert diagnostic['pid1_success']==helper['success'](diagnostic['unit'],diagnostic['invocation_id'],boot)['__CURSOR']
