"""Source-map checks for a private E256 build and restored public control sources.

Only Git blobs and accepted build metadata are read. This does not run a binary,
describe command, compiler, census, network request or resource admission.
"""
import hashlib,json,re,subprocess
from pathlib import Path

MODULE='tools/singleton211-launch/src/native262/foundation_roster.rs'
ADDED='tools/singleton211-launch/src/native262/foundation_roster/publication256.rs'
COPY='tools/singleton211-launch/src/native262/foundation_roster_delivery256.rs'
BASE='1ce451386798a2a0ff1b24641c917298f978985f'
V=Path('/var/lib/jetstreamer')
STEM='horizon212-91677935-controls-retained-v998-dec12-v1'
ACCEPTED={'native':'b20f4ee2258afbd0db0e921892209a3f3399117a78b112a9e5e6b1c67a4ccd6f',
          'fleet':'0c653b674e8d7b8c2f54e1b8482087207cb264dee101092f3ea50f675cd25d0d'}
SUFFIXES=('exact_sync','exact_reader','committed_only','correct_sample','publisher_only',
          'missing_only','exact_capacity','matched_playback','whole_readback','current_build')
SELECTORS=tuple('native262::foundation_roster::publication256::tests::'+x for x in SUFFIXES)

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
def predicted(previous):
    names=set(previous)
    if MODULE in names:names.add(ADDED)
    return names
def compare_maps(role,prior,result,revision,expected):
    assert role in ACCEPTED and result['source_revision']==revision
    assert result['tests_passed'] is True and result['publication_authorized'] is False
    names=predicted(prior['source_hashes'])
    assert result['source_hashes']=={n:expected[n] for n in names}
    before=prior['per_depfile_source_hashes'];actual=result['per_depfile_source_hashes']
    assert set(before)==set(actual)
    for key,items in before.items():assert actual[key]=={n:expected[n] for n in predicted(items)},key
    return len(names)
def compare_compiled(tree,role,prior,result,revision):
    names=predicted(prior['source_hashes'])
    return compare_maps(role,prior,result,revision,blobs(tree,revision,names,checkout=True))
def compare_source_maps(prior,build,published):
    assert MODULE in prior and ADDED not in prior and COPY not in prior
    assert set(build)==set(prior)|{ADDED}
    assert set(published)==set(prior)|{ADDED,COPY}
    assert {n for n,h in prior.items() if build[n]!=h}=={MODULE}
    assert all(published[n]==h for n,h in prior.items())
    assert published[COPY]==build[MODULE] and published[ADDED]==build[ADDED]
    assert build[MODULE]!=prior[MODULE]
def selectors_source(body):
    found=[]
    for name in SUFFIXES:
        match=re.search(r'((?:\s*#\[[^\]]+\]\s*)+)fn\s+'+name+r'\s*\(',body)
        assert match and '#[test]' in match[1] and '#[ignore' not in match[1],name
        found.append('native262::foundation_roster::publication256::tests::'+name)
    actual=re.findall(r'#\[test\]\s*(?:#\[[^\]]+\]\s*)*fn\s+(\w+)\s*\(',body)
    assert set(actual)==set(SUFFIXES) and len(actual)==10,actual
    return found
def review(tree,build_revision,published_revision,check_tracking=False):
    tree=Path(tree);assert tree.resolve()==tree
    assert git(tree,'rev-parse','HEAD').decode().strip()==build_revision
    assert not git(tree,'status','--porcelain')
    git(tree,'merge-base','--is-ancestor',BASE,build_revision)
    git(tree,'merge-base','--is-ancestor',build_revision,published_revision)
    current=published_revision
    if check_tracking:
        current=git(tree,'rev-parse','origin/account-updates').decode().strip()
        git(tree,'merge-base','--is-ancestor',published_revision,current)
    # The build changes exactly one pre-existing source; the public tip restores
    # it. This also preserves pre-existing reader inputs outside the 77-map.
    assert set(git(tree,'diff','--name-only','--diff-filter=MDRT',BASE,build_revision).decode().splitlines())=={MODULE}
    assert not git(tree,'diff','--name-only','--diff-filter=MDRT',BASE,current)
    old={}
    for role in ACCEPTED:
        accepted=donor(role)
        assert accepted['tests_passed'] and accepted['pid1_success'] and not accepted['publication_authorized']
        for name,digest in accepted['source_hashes'].items():assert old.setdefault(name,digest)==digest,name
    build=blobs(tree,build_revision,set(old)|{ADDED},checkout=True)
    published=blobs(tree,current,set(old)|{ADDED,COPY})
    compare_source_maps(old,build,published)
    body=(tree/ADDED).read_text();selectors_source(body)
    # Preserve the exact three compile vectors: the opt-in file may not add hidden
    # transitive source inputs. The actual depfiles remain the final authority.
    assert not re.search(r'\binclude_(?:str|bytes)!|\binclude!|\bmod\s+(?!tests\b)\w+\s*;',body)
    reader=json.loads(pinned(V/'horizon296-current-reader-build-v1/output/build.json','54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff'))['compiled_sources']
    assert blobs(tree,build_revision,reader,checkout=True)==reader
    assert blobs(tree,current,reader)==reader
    resolution=['Cargo.toml','Cargo.lock','.cargo/config.toml','rust-toolchain.toml','jetstreamer-r2/Cargo.toml','jetstreamer-horizon/Cargo.toml','tools/singleton211-launch/Cargo.toml']
    expected=blobs(tree,BASE,resolution)
    assert blobs(tree,build_revision,resolution,checkout=True)==expected==blobs(tree,current,resolution)
    return dict(build_revision=build_revision,published_revision=current,restored_revision=published_revision,
        compiled_control_paths=len(old),reader_paths=len(reader),canonical_tip_restored=True,
        published_copy_matches_compiled_module=True,source_hashes=build,
        changed_existing_compiled_paths=[MODULE],added_compiled_paths=[ADDED],
        predicted_compiled_counts={role:len(predicted(donor(role)['source_hashes'])) for role in ACCEPTED},
        publication_authorized=False,compiler_started=False)

def configure(tree,build_revision,published_revision):
    result=review(tree,build_revision,published_revision,check_tracking=True)
    return dict(result=result,compare_compiled=lambda kind,prior,actual,revision:compare_compiled(tree,kind,prior,actual,revision))
