"""Offline comparison for the private E256 launcher. Read local Git objects only."""
import hashlib,json,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='7bf98ddd9a94565b1984548363c472847bb3de4d'
BUILD='236aa4f287185563a5aa6edabde2c2b2ae2070d1'
CHILD='22de1d72b319f739a7660539d090002633a7570d'
STEM='horizon266-115161723-controls-production-v1003-dec12-v1'
V=Path('/var/lib/jetstreamer')
ACCEPTED={'native':'44687f430f26ad402393cfde8f470d89a29fbf0ed332bb9b5c2f859c53b83c63','fleet':'cbfc65550b283fad14902bfe4f9eac53c4e71f9fb7f88637d608f18ffe89e99c'}
PREFIX='tools/singleton211-launch/src/native262/foundation_roster/'
SOURCE=PREFIX+'publication256.rs'
COPY=PREFIX+'publication256_git_dispatch.rs'
LOCATION='scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/'
EXTRA={LOCATION+x for x in ('main.rs','paths.rs')}
SELECTORS=json.loads((HERE/'selectors.json').read_bytes())
MAP=json.loads((HERE.parent/'epoch266_115161723_retained/source-relocations.json').read_bytes())
NATIVE={k:v for k,v in MAP.items() if k.startswith('tools/')}|{SOURCE:COPY}
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(Path(p).read_bytes()))
def pinned(p,d):
    p=Path(p);b=p.read_bytes();assert sha(b)==d,p;return b
def donor(role):return json.loads(pinned(V/(STEM+'-'+role)/'accepted-build.json',ACCEPTED[role]))
def git(tree,*args,stdin=None):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree),*args],input=stdin,timeout=90)
def blobs(tree,revision,names,checkout=False):
    assert re.fullmatch('[0-9a-f]{40}',revision)
    names=sorted(set(names));out={};data=git(tree,'cat-file','--batch',stdin=''.join(revision+':'+n+'\n' for n in names).encode());i=0
    for name in names:
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        e=data.index(b'\n',i);head=data[i:e].split();assert len(head)==3 and head[1]==b'blob',(name,head)
        size=int(head[2]);b=data[e+1:e+1+size];assert data[e+1+size:e+2+size]==b'\n';i=e+2+size
        if checkout:assert (Path(tree)/name).read_bytes()==b,name
        out[name]=sha(b)
    assert i==len(data)
    return out

def predicted(before):
    return set(before)|(EXTRA if SOURCE in before else set())
def compare_compiled(tree,role,previous,result,revision):
    assert role=='native' and revision==BUILD and result['source_revision']==BUILD
    assert previous==donor('native')
    hashes=blobs(tree,BUILD,predicted(previous['source_hashes']),True)
    assert result['source_hashes']==hashes and result['tests_passed'] and result['publication_authorized'] is False
    assert {k for k,v in previous['source_hashes'].items() if hashes[k]!=v}=={SOURCE}
    before=previous['per_depfile_source_hashes'];after=result['per_depfile_source_hashes']
    assert before.keys()==after.keys()
    for k,rows in before.items():assert after[k]=={n:hashes[n] for n in predicted(rows)}
    return len(hashes)

def review(tree,revision,tip,remote=False):
    tree=Path(tree)
    assert revision==BUILD and git(tree,'rev-parse','HEAD').decode().strip()==revision
    assert not git(tree,'status','--porcelain')
    if remote:
        git(tree,'merge-base','--is-ancestor',tip,'origin/account-updates')
        tip=git(tree,'rev-parse','origin/account-updates').decode().strip()
    for a,b in [(BASE,BUILD),(BUILD,CHILD),(CHILD,tip)]:git(tree,'merge-base','--is-ancestor',a,b)
    assert set(git(tree,'diff','--diff-filter=M','--name-only',BASE,BUILD).decode().splitlines())==set(NATIVE)
    assert not git(tree,'diff','--name-only','--diff-filter=MD',BASE,CHILD)
    old=donor('native');actual=blobs(tree,BUILD,predicted(old['source_hashes']),True)
    assert len(actual)==313 and len(old['source_hashes'])==311
    assert {n for n,h in old['source_hashes'].items() if actual[n]!=h}=={SOURCE}
    assert blobs(tree,BUILD,NATIVE.values(),True)=={v:actual[k] for k,v in NATIVE.items()}
    assert blobs(tree,tip,NATIVE)==blobs(tree,BASE,NATIVE)
    remapped={NATIVE.get(n,n):h for n,h in actual.items()}
    assert blobs(tree,tip,remapped)==remapped
    fleet=donor('fleet')
    public={MAP.get(n,n):h for n,h in fleet['source_hashes'].items()}
    assert blobs(tree,tip,public)==public
    # Both original consumer maps and all sealed reader inputs must stay valid.
    for role,digest in (('native','c23e57028e8d4d24a57baf703de121d5c36d0ae17a9067fdacc95ef8bb7e9acf'),('fleet','08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a')):
        m=json.loads(pinned(V/('horizon256-delivery-controls-v1002-dec12-v1-'+role)/'accepted-build.json',digest))['source_hashes']
        mapped={n.replace('/foundation_roster.rs','/foundation_roster_delivery256.rs'):h for n,h in m.items()}
        assert blobs(tree,tip,mapped)==mapped
    r=json.loads(pinned(V/'horizon296-current-reader-build-v1/output/build.json','54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff'))['compiled_sources']
    assert len(r)==77 and blobs(tree,tip,r)==r
    assert len(SELECTORS)==7 and set(SELECTORS).isdisjoint(old['additional_exact_tests'])
    assert len(old['additional_exact_tests'])==136
    for n in SELECTORS:assert '#[test]\n    fn '+n.split('::')[-1]+'()' in (tree/(LOCATION+'main.rs')).read_text()
    return dict(build_revision=BUILD,published_revision=tip,original=BASE,restored=CHILD,
        exact_relocations=NATIVE,compiled_paths=len(actual),reader_paths=len(r),fleet_paths=len(public),publication_authorized=False)
def configure(tree,revision,published):
    return dict(result=review(tree,revision,published,True),compare_compiled=lambda *a:compare_compiled(tree,*a))
