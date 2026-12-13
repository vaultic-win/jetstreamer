"""Bounded operator scaffolding; imported modules perform no host operations."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
COMMON=Path('/var/lib/jetstreamer/horizon212-91635541-private-verification-v1/dispatch-v2.py')
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ref(p):return C['pin'](str(p),sha(p))
def bound(r):
    C['binding'](r);p=Path(r['path']);s=p.lstat()
    assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=16<<20
    assert s.st_uid==0 and not s.st_mode&0o222
    b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==r['sha256']
    assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==tuple(getattr(p.lstat(),k) for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'))
    return json.loads(b)
def module(p,digest):
    p=Path(p);s=p.lstat();assert p.resolve()==p and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1
    assert sha(p)==digest
    return runpy.run_path(str(p))
def helper():return module(COMMON,COMMON_SHA)
def put(p,data):
    p=Path(p);assert not os.path.lexists(p) and p.parent.resolve()==p.parent
    raw=data if isinstance(data,bytes) else (json.dumps(data,sort_keys=True,indent=2)+'\n').encode()
    with p.open('xb') as f:
        os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
    return ref(p)
def git(tree,*args):return subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',str(tree),*args])
def package():return {p.name:ref(p)['sha256'] for p in HERE.glob('*.py') if not p.name.startswith('test_')}
def publication(spec,online=False):
    tree=Path(spec['source_tree']);tip=git(tree,'rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[a-f0-9]{40}',spec['published_revision'])
    git(tree,'merge-base','--is-ancestor',spec['published_revision'],tip)
    git(tree,'merge-base','--is-ancestor',C['PUBLISHED_BASE'],tip)
    if online:
        remote=subprocess.check_output(['sudo','-n','-u','ubuntu','--preserve-env=SSH_AUTH_SOCK','git','-c','safe.directory='+str(tree),'-C',str(tree),'ls-remote','origin','refs/heads/account-updates'],text=True).split()[0]
        assert tip==remote,'Refresh and authenticate the shared branch before admission'
    git(tree,'merge-base','--is-ancestor',C['RESTORED227'],tip)
    git(tree,'merge-base','--is-ancestor',C['SOURCE_COMMIT'],spec['published_revision'])
    assert sha(tree/C['SOURCE'])==C['SOURCE_SHA']
    for revision in (spec['published_revision'],tip):
        assert hashlib.sha256(git(tree,'show',revision+':'+C['SOURCE'])).hexdigest()==C['SOURCE_SHA']
        for name,digest in spec['operator_hashes'].items():
            path=C['D']+'epoch212_91692166_corrected_qualification/'+name
            assert hashlib.sha256(git(tree,'show',revision+':'+path)).hexdigest()==digest
    for name,digest in spec['operator_hashes'].items():assert sha(HERE/name)==digest
    return dict(published_revision=tip,source_revision=spec['published_revision'],source_sha256=C['SOURCE_SHA'],operator_hashes=spec['operator_hashes'])
def gate(spec,live=False):
    proof=C['cohort'](spec,bound)
    release=proof['release']
    for name,digest in release['operator_hashes'].items():
        assert sha(C['LAUNCHER']/name)==digest
    current_release(proof,spec)
    if live:
        h=helper()
        if proof['registration'] is None:
            assert not (C['E231']/'cadence-registration.json').exists() and not (C['E231']/'admitted').exists()
            for unit in (C['UNIT231'],'horizon-231-99958116-retained-protective-dec12-v1.service','epoch231-99958116-retained-terminal-dec12-v1.service'):
                row=h['props'](unit,'LoadState,ActiveState,MainPID,ControlPID,ControlGroup,Job')
                assert row==dict(LoadState='not-found',ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
        else:
            reg=proof['registration']
            owner=h['props'](reg['unit'],'ActiveState,InvocationID,MainPID')
            assert owner==dict(ActiveState='active',InvocationID=reg['invocation_id'],MainPID=str(reg['main_pid']))
    return proof

def current_release(proof,spec):
    # Authenticate the already issued genuine producer release. Never call
    # operational controls or unused(): the installed 212/264/266 verifiers
    # may have advanced autonomously. The fresh native census owns live fit.
    old=proof['release'];reference=C['WIDTH_RELEASE'];producer=bound(reference)
    assert spec['dispatch_release']==producer['verification_release']==C['RELEASE']
    assert producer['producer_builds']==C['WIDTH_BUILDS']
    assert producer['operator_revision']==C['PUBLISHED_BASE']
    assert len(producer['operator_hashes'])==14
    assert producer['operator_hashes']['after_trigger.py']==C['AFTER_TRIGGER_SHA']
    assert producer['operator_hashes']['width_contract.py']==C['WIDTH_PARSER_SHA']
    for name,digest in producer['operator_hashes'].items():
        assert '/' not in name and name.endswith('.py')
        assert sha(C['WIDTH']/name)==digest
    parser=module(C['WIDTH']/'width_contract.py',C['WIDTH_PARSER_SHA'])
    accepted={role:bound(row) for role,row in producer['producer_builds'].items()}
    donors={role:bound(C['BUILDS'][role]) for role in ('native','fleet')}
    combined=parser['release'](reference,producer,old,accepted,donors)
    assert combined['producer_control_release']==reference
    for role,b in accepted.items():
        base=Path(producer['producer_builds'][role]['path']).parent
        assert len(b['additional_exact_tests'])==dict(native=208,fleet=69)[role]
        assert b['launch']['path']==str(base/'launch.json') and b['native_build']['path']==str(base/'output/build.json')
        launch=bound(b['launch']);built=bound(b['native_build']);admission=bound(launch['admission'])
        assert launch['admission']['path']==str(base/'admission.json')
        assert built['admission']==launch['admission'] and built['invocation_id']==b['invocation_id']==launch['owner']['InvocationID']
        assert admission['unit']=='qa-foundation-'+base.name.removeprefix('horizon')+'.service'
        assert admission['roster_release']==C['NATIVE_RELEASE'] and admission['publication_authorized'] is False
        drain=bound(ref(base/'verified-drain.json'))
        assert drain['launch']==b['launch'] and drain['build']==b['native_build']
        assert drain['invocation_id']==b['invocation_id'] and drain['pid1_success']==b['pid1_success']
        assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    nr=bound(producer['native_release'])
    assert nr['build']==producer['producer_builds']['native'] and nr['roster']==producer['roster']
    assert nr['source_revision']==producer['source_revision'] and nr['publication_authorized'] is nr['producer_admitted'] is False
    preserved=bound(producer['preserved_verification_scope']);installation=bound(producer['preserved_verification_installation'])
    assert preserved['roster_release']==C['RELEASE'] and installation['scope']==producer['preserved_verification_scope']
    if proof['registration'] is not None:
        assert proof['registration']['producer_control_release']==reference
    return reference
