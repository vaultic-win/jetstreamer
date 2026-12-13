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
    'alternate_headers.py': ('epoch264266_alternate_finality/alternate_headers.py', 'fc0ba3df38857752e28c6e304cd73d42b4d13247f73192ed9e2da07744e4f5db'),
    'peer229.py': ('epoch229_99001853_postincident_enrollment_v5/peer229.py',
                   'c8f1317f728c9de3fa8900d21ae6d2095b2febeb2d6007dfb0a75ea86652d994'),
    'operator_io.py': ('epoch231_99958116_launcher_v4/operator_io.py',
                       '471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61'),
}
MEMBERS = ('role229.py','native-basis.json','capture.py', 'history-review.json', 'evidence.json', 'compiler-inputs.json', 'compare.py', 'runtime.py', 'prepare.py', 'contract.py', 'fit.py', 'actor.py', 'qualify.py', *SHARED)
PACKAGE = C['PACKAGE'].with_name('epoch264266_alternate_native_v2')
PRIOR = 'caec93d1b170bef4998a6971bce6e9aadd3bdd2d'
WRAPPER = 'd5db19fa6543104f69984954be9d2829f75104da'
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
    new = b"x['epoch']==C['EPOCH']"
    assert C['digest'](body)==PRICING[1] and body.count(old)==1
    assert C['digest'](member('role229.py').read_bytes())=='d0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60'
    return runpy.run_path(str(member('role229.py')))['derivative'](body.replace(old,new))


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
    for parent in (PRIOR,DONOR,WRAPPER):
        git(tree,'merge-base','--is-ancestor',parent,spec['revision'])
    git(tree,'merge-base','--is-ancestor',spec['revision'],tip)
    if online:
        remote = subprocess.check_output(['sudo','-n','-u','ubuntu','--preserve-env=SSH_AUTH_SOCK',
                 'git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree),'ls-remote','origin','refs/heads/account-updates'],timeout=45).decode().split()
        assert remote == [tip,'refs/heads/account-updates']
    assert set(spec['members']) == set(MEMBERS)
    hashes = {str(source_path(name)):sha for name,sha in spec['members'].items()}
    for name,(_,digest) in SHARED.items():
        assert spec['members'][name] == digest
    pricing = str(PACKAGE.parent/PRICING[0])
    hashes[pricing] = PRICING[1]
    assert C['digest'](pricing_source(git(tree,'show',DONOR+':'+pricing))) == spec['members']['fit.py']
    hashes.update({str(C['PACKAGE']/name):sha for name,sha in C['POLICY'].items()})
    hashes[C['RUST']] = C['SOURCE_SHA']
    hashes.update(C['RECOVERY'])
    hashes[str(C['OPERATOR']/'native-basis.json')] = C['BASIS_SHA']
    hashes['scripts/horizon_foundation_delivery247_20261124/epoch264266_compact_diagnosis/evidence.json'] = C['DIAG_SHA']
    for name,sha in hashes.items():
        assert reference(tree/name)['sha256'] == sha
        for rev in {spec['revision'],tip}:
            assert C['digest'](git(tree,'show',rev+':'+name)) == sha
    for name,sha in spec['members'].items():
        assert reference(member(name))['sha256'] == sha
    assert encoded(C['recipes'](tree)) == encoded(spec['recipes'])
    assert C['rpc_review'](tree)[1] == spec['capture']
    C['validate_plans'](tree,spec['finality_plans'])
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
    assert spec['schema']=='foundation-264266-alternate-compare-spec-v2'
    assert set(spec['finality_plans'])==(set() if spec['mode']=='build' else {spec['mode']})
    assert all(spec['members'][name]==row[1] for name,row in SHARED.items())
    assert folder == C['KITS'][spec['mode']]
    assert spec['unit'] == C['UNITS'][spec['mode']]
    assert spec['source_qualified'] is spec['replay_admitted'] is spec['publication_authorized'] is False
    assert spec['cpus'] == ([60,61] if spec['mode']=='266' else [30,31])
    assert spec['seconds'] == 120 and spec['disk'] == 128<<20 and spec['tmpfs'] == 128<<20
    assert spec['ram'] == 1<<30
    return spec


def prior(spec, physical=False):
    if spec['mode']=='build':
        assert spec['compiler_acceptance'] is None
        return None
    assert spec['mode'] in ('264','266')
    build = C['BUILD']
    ref = spec['compiler_acceptance']
    assert ref['path'] == str(build/'accepted-build.json')
    accepted = bound(ref)
    C['accepted_build'](accepted,spec)
    proof = bound(accepted['verified_drain'])
    actual = bound(accepted['build'])
    launch = bound(accepted['launch'])
    assert accepted['build']['path'] == str(build/'output/build.json')
    assert accepted['verified_drain']['path'] == str(build/'verified-drain.json')
    assert accepted['launch']['path'] == str(build/'launch.json')
    assert proof['launch'] == accepted['launch'] == accepted['permit'] and proof['build'] == accepted['build']
    assert accepted['source'] == reference(build/'sources.json') and accepted['admission']==reference(build/'admission.json')
    admission=bound(accepted['admission'])
    assert admission['actor']==reference(build/'actor.py') and admission['source']==accepted['source']
    assert admission['unit']==accepted['unit'] and admission['report']==accepted['report']
    assert admission['seal']==reference(build/'deployment-seal-receipt.json')
    compiled=sealed(build,admission['deployment_plan_sha'])
    assert compiled['mode']=='build' and compiled['revision']==accepted['source_revision']
    assert compiled['recipes']==spec['recipes'] and compiled['members']==spec['members']
    assert compiled['finality_plans']=={}
    assert compiled['tree']==spec['tree'] and compiled['capture']==spec['capture']
    assert compiled['report']==accepted['report'] and compiled['revision']==spec['revision']
    assert proof['exit']==reference(build/'exit.json')
    exit_record=bound(proof['exit'])
    assert exit_record['exit']==0 and exit_record['launch']==accepted['launch']
    assert exit_record['admission']==accepted['admission'] and exit_record['unit']==accepted['unit']
    assert proof['namespace_drained']==dict(matching_mounts=[],consumers=[],namespace_pids=[],namespace_handles=[])
    assert proof['physically_drained'] and proof['pid1_success'] == accepted['pid1_success']
    assert accepted == dict(actual, build=accepted['build'],launch=accepted['launch'],
                            verified_drain=accepted['verified_drain'],pid1_success=proof['pid1_success'],physically_drained=True)
    assert proof['unit'] == accepted['unit'] and launch['admission'] == accepted['admission']
    assert proof['invocation_id'] == launch['owner']['InvocationID'] == accepted['invocation_id']
    assert accepted['artifact'] == reference(build/'output/compare')
    for name,ref in accepted['depfiles'].items():
        assert ref == reference(build/'output'/name)
    if physical:
        helper = module(member('operator_io.py'),SHARED['operator_io.py'][1])
        assert helper['closed'](accepted['unit'])
        boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        assert proof['pid1_success'] == helper['success'](proof['unit'],proof['invocation_id'],boot)['__CURSOR']
    return accepted
