"""Qualified V4 report/census admission with exact producer231 enrollment."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess,time
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'));Q=runpy.run_path(str(HERE/'capacity.py'))
def ref(path):
    p=Path(path)
    with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def bound(r):
    p=Path(r['path']);a=p.lstat();assert p.resolve()==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==0 and not a.st_mode&0o222 and a.st_size<=32<<20
    b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==r['sha256'] and p.lstat()==a
    return json.loads(b)
def helper():
    p=C['V']/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
    assert ref(p)['sha256']=='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
    return runpy.run_path(str(p))
def published(binding):
    tree=binding['namespace_worktree'];rev=binding['namespace_revision'];assert re.fullmatch('[a-f0-9]{40}',rev)
    git=['git','--no-replace-objects','-c','safe.directory='+tree,'-C',tree]
    tip=subprocess.check_output(git+['rev-parse','origin/account-updates'],text=True).strip()
    for ancestor in (rev,C['PUBLISHED_BASE']):subprocess.run(git+['merge-base','--is-ancestor',ancestor,tip],check=True)
    assert set(binding['operator_hashes'])==set(C['OPERATOR_FILES'])
    for name,digest in binding['operator_hashes'].items():
        assert ref(HERE/name)['sha256']==digest
        assert '/' not in name
        for revision in (rev,tip):assert hashlib.sha256(subprocess.check_output(git+['show',revision+':'+C['PACKAGE']+name])).hexdigest()==digest
    for revision in (rev,tip):assert hashlib.sha256(subprocess.check_output(git+['show',revision+':'+C['SOURCE']])).hexdigest()==C['SOURCE_SHA']
    return tip

def authenticate(binding):
    assert binding['controls']['release']==C['NATIVE']
    report=binding['controls']['report'];end=Q['report'](report,bound,90,time.time())
    if binding['controls']['registration231']:
        r=binding['controls']['registration231'];reg=bound(r)
        assert reg['producer_control_release']==C['PRODUCER231'];Q['width231'](reg,bound)
    return dict(release=C['NATIVE'],report=report,published=published(binding),next_routine_not_before_unix=end)

def quote(binding):
    authenticate(binding);release=bound(C['NATIVE']);assert release['build']==Q['ACCEPTED']['native']
    image=release['roster'];assert ref(image['path'])==image
    out=C['V']/('horizon262-foundation-roster-264-114156709-namespace-'+str(time.time_ns()))
    r=json.loads(helper()['run'](image['path'],str(out),'--active-census-ready-226'));bound(r)
    return r,C['NATIVE']

def fit(binding,reference,release,kit):
    assert release==C['NATIVE'];census=bound(reference);report=binding['controls']['report']
    # Complete current owners, guards, held RAM, 226 state and delivery charges remain.
    reg=binding['controls']['registration231'];explicit=None if reg is None else reg['sha256']
    value=Q['live'](census,kit,{28,34},3<<30,144<<20,report,bound,90,explicit,binding['controls'].get('completion253'))
    assert census['active_hourly_231_registration']==reg
    for startup in ('foundation231-99958116-retained-startup-dec13-v1.scope','foundation231-99958116-retained-startup-width-dec13-v1.scope','foundation231-99958116-retained-startup-width-dec13-v2.scope'):
        row=helper()['props'](startup,'ActiveState,Job,ControlGroup')
        assert row['ActiveState'] in ('inactive','failed') and not row['Job'] and not row['ControlGroup']
    return dict(census=reference,release=release,margins=value['margins'],held_ram_fit=value,minimum_free_bytes=census['capacity']['required_disk_bytes'],memory=3<<30,disk=144<<20)
