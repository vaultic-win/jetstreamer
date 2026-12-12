"""Compare the exact retained native/fleet/collector union and restored public paths."""
import hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
V=Path('/var/lib/jetstreamer')
BASE='c00f4e7e9705cbda678fd9ec2130ee17ff33c16f'
MAP=json.loads((HERE/'source-relocations.json').read_bytes())
DONOR={
 'native':('horizon256-delivery-controls-v1002-dec12-v1-native','c23e57028e8d4d24a57baf703de121d5c36d0ae17a9067fdacc95ef8bb7e9acf'),
 'fleet':('horizon256-delivery-controls-v1002-dec12-v1-fleet','08df3cb85bd248481b386fe61b623dc0ffca91cb7fda0bc054ad28cfe044554a'),
 'collector':('horizon212-91677935-controls-retained-v998-dec12-v1-collector','c81ebca59a25c94c5865e98e3cd6c28eccd5fed114627279306c97101c93c6b1'),
}
H='tools/horizon266-overlap-compare/src'
N='tools/singleton211-launch/src/native262/foundation_roster'
DIR=str(HERE.relative_to(ROOT))
ENTRIES={H+'/'+k+'_retained212.rs':H+'/'+k+'_retained266_next.rs' for k in ('main','terminal','terminal/hourly')}
COMMON={DIR+'/contract.rs',DIR+'/production-contract.json'}
READER=dict(path=str(V/'horizon296-current-reader-build-v1/output/build.json'),sha256='54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff')
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
def ref(p):return dict(path=str(p),sha256=sha(Path(p).read_bytes()))
def bound(r):
 b=Path(r['path']).read_bytes();assert sha(b)==r['sha256'],r['path'];return json.loads(b)
def donor(kind):
 stem,digest=DONOR[kind];return bound(dict(path=str(V/stem/'accepted-build.json'),sha256=digest))
def git(*args,stdin=None):return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(ROOT),'-C',str(ROOT),*args],input=stdin,timeout=120)
def blobs(revision,names,checkout=False):
 names=sorted(names);data=git('cat-file','--batch',stdin=''.join(revision+':'+p+'\n' for p in names).encode());out={};offset=0
 for p in names:
  e=data.index(b'\n',offset);_,kind,n=data[offset:e].split();end=e+1+int(n);assert kind==b'blob' and data[end:end+1]==b'\n';b=data[e+1:end]
  if checkout:assert (ROOT/p).read_bytes()==b,p
  out[p]=sha(b);offset=end+1
 assert offset==len(data);return out

def projected(paths):
 result={ENTRIES.get(p,p) for p in paths}
 if N+'.rs' in result:result|={N+'/retained266_115161723.rs',DIR+'/verify_private.py'}|COMMON
 if H+'/main_retained266_next.rs' in result:result|={H+'/terminal/hourly266_115161723.rs',DIR+'/epoch-hashes.txt'}|COMMON
 return result

def review(revision,published=None):
 assert git('rev-parse','HEAD').decode().strip()==revision
 git('merge-base','--is-ancestor',BASE,revision)
 old={k:donor(k)['source_hashes'] for k in DONOR};reader=bound(READER)['compiled_sources'];assert len(reader)==77
 expected=set().union(*(projected(paths) for paths in old.values()),reader)
 actual=blobs(revision,expected,True)
 for role,m in old.items():
  for name,digest in m.items():
   if name in MAP or name in ENTRIES:continue
   assert actual[name]==digest,(role,name)
 assert {p:actual[p] for p in reader}==reader
 originals=set(git('ls-tree','-r','--name-only',BASE).decode().splitlines())
 modified=set(git('diff','--name-only','--diff-filter=M',BASE,revision).decode().splitlines())
 assert modified==set(MAP),(modified,set(MAP))
 for original,copy in MAP.items():
  assert git('show',revision+':'+original)==git('show',revision+':'+copy)
 if published:
  git('merge-base','--is-ancestor',revision,published)
  for p,digest in actual.items():assert blobs(published,[MAP.get(p,p)])[MAP.get(p,p)]==digest,p
  assert blobs(published,MAP)==blobs(BASE,MAP)
  assert not git('diff','--name-only',BASE,published,'--','Cargo.toml','Cargo.lock','jetstreamer-horizon/src')
 return dict(build_revision=revision,published_revision=published,predicted={k:len(projected(v)) for k,v in old.items()},reader_paths=77,
  canonical_changes=sorted(MAP),source_map_sha256=sha(encode(actual)),publication_authorized=False)

def compare_compiled(kind,previous,result,revision):
 actual=result['source_hashes'];predicted=projected(previous['source_hashes']);assert set(actual)==predicted,(kind,sorted(set(actual)^predicted))
 assert actual==blobs(revision,predicted)
 key='compiled_depfiles' if kind=='collector' else 'per_depfile_source_hashes';assert result[key].keys()==previous[key].keys()
 for name,rows in previous[key].items():assert result[key][name]=={p:actual[p] for p in projected(rows)},name
 return len(actual)

def configure(tree,revision,published):
 global ROOT
 ROOT=Path(tree)
 return dict(result=review(revision,published),expected_files=lambda role,paths:projected(paths),compare_compiled=compare_compiled)
