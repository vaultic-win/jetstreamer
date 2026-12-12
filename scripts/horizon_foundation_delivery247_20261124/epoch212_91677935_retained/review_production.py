"""Offline comparison against both previous collectors, the E231 controls and the reader."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
V=Path('/var/lib/jetstreamer')
BASE='591d8b0bd761b7b3876ab10d6ce9ade409a10173'
CORE='ba2991ae65c68062dc68f3cf0e2b3d8e223b35fd'
DONOR={
    'native':('horizon231-99950049-controls-strict-v997-dec12-v1-native','f238e976bd4acd9c4334f6317905ef55622ecde8eaeca0f7e2c8b3f7494edc6d'),
    'fleet':('horizon231-99950049-controls-strict-v997-dec12-v1-fleet','7c273964244c3fb610e23b912a0897708972848d245276b52d6991504fafa7e3'),
    'collector':('horizon229-98989414-controls-fifth-v995-dec12-v2-collector','42a8ebfcded4b384e41d9458b25f6e62c41039f52b036a35e167b1179aafd26e'),
    'prior':('horizon266-115155416-controls-union-v989-dec12-v1-collector','b7826911e58a4057c4d56c98d5cc3e60d4802e31837f0558d3c5034a0a4d903f'),
}
DIR=str(HERE.relative_to(ROOT))
N='tools/singleton211-launch/src/native262/foundation_roster'
H='tools/horizon266-overlap-compare/src'
J='jetstreamer-r2/src/fleet/focused_foundation.rs'
CHANGES={N+'.rs',N+'/focused.rs',N+'/verification_handoff.rs'}
ALLOWED={'native':CHANGES,'fleet':CHANGES|{J},'collector':set(),'prior':set(),'reader':set()}
ENTRIES={H+'/'+k+'_fifth229.rs':H+'/'+k+'_retained212.rs' for k in ('main','terminal','terminal/hourly')}
ACTOR=DIR+'/verify_private.py'
PREFIX=DIR+'/verified_prefix.rs'
SAMPLE=DIR+'/verified-prefix-example.json'
PACKET=DIR.removesuffix('_retained')+'_source/source-prospect.json'
PINS=runpy.run_path(str(HERE/'capacity.py'))
bound=PINS['bound']
sha=PINS['sha']


def git(*args,stdin=None):
    return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(ROOT),
        '-C',str(ROOT),*args],input=stdin,timeout=90)


def historical(kind):
    folder,expected=DONOR[kind]
    return bound(dict(path=str(V/folder/'accepted-build.json'),sha256=expected))


def sources(revision,paths):
    names=sorted(paths)
    data=git('cat-file','--batch',stdin=''.join(revision+':'+name+'\n' for name in names).encode())
    out={};offset=0
    for name in names:
        line=data.index(b'\n',offset)
        _,kind,size=data[offset:line].split()
        end=line+1+int(size)
        assert kind==b'blob' and data[end:end+1]==b'\n'
        block=data[line+1:end]
        assert block==(ROOT/name).read_bytes(),name
        out[name]=sha(block)
        offset=end+1
    assert offset==len(data)
    return out


def projected(paths):
    result={ENTRIES.get(path,path) for path in paths}
    if N+'.rs' in result:
        result.update({N+'/retained212_91677935.rs',PREFIX,ACTOR,PACKET})
        if 'scripts/horizon_foundation_delivery247_20261124/epoch212_91671049_retained/verified-prefix-example.json' in paths:
            result.add(SAMPLE)
    if J in result:
        result.update({PREFIX,PACKET})
    if ENTRIES[H+'/main_fifth229.rs'] in result:
        result.update({PREFIX,PACKET,H+'/terminal/hourly212_91677935.rs'})
    if any(p.endswith('epoch212_91671049_retained/verified-prefix-example.json') for p in paths):
        result.add(SAMPLE)
    return result


def expected_files(kind,previous):
    assert kind in ('native','collector','fleet')
    expected=projected(previous)
    if kind in ('native','fleet','collector'):
        expected.add(SAMPLE)
    return expected


def compare_compiled(kind, prior, result, revision):
    actual=result['source_hashes']
    expected=expected_files(kind,prior['source_hashes'])
    assert set(actual)==expected,(kind,sorted(set(actual)^expected))
    assert actual==sources(revision,expected)
    dep='compiled_depfiles' if kind=='collector' else 'per_depfile_source_hashes'
    assert set(result[dep])==set(prior[dep])
    for name,files in prior[dep].items():
        predicted=projected(files)
        if name=='roster-tests.d':
            predicted.add(SAMPLE)
        actual_map=result[dep][name]
        assert actual_map=={path:actual[path] for path in predicted},(name,sorted(set(actual_map)^predicted))
    return len(actual)


def review(revision=None,published=False):
    assert __debug__
    current=git('rev-parse','HEAD').decode().strip()
    if revision is None:
        revision=current
    assert current==revision
    git('merge-base','--is-ancestor',CORE,revision)
    reader=bound(dict(path=str(V/'horizon296-current-reader-build-v1/output/build.json'),
                      sha256='54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff'))
    maps={k:historical(k)['source_hashes'] for k in DONOR}
    maps['reader']=reader['compiled_sources']
    counts={k:len(m) for k,m in maps.items()}
    assert counts==dict(native=301,fleet=674,collector=119,prior=112,reader=77),counts
    union={}
    for m in maps.values():
        for key,digest in m.items():
            assert union.setdefault(key,digest)==digest,key
    delta=set(git('diff','--name-only','--diff-filter=M',BASE,revision).decode().splitlines())
    assert delta==ALLOWED['fleet'],delta
    footprint=set().union(*(expected_files(k,maps[k]) for k in ('native','fleet','collector')))
    source=sources(revision,footprint|set(union))
    for role,mapping in maps.items():
        assert {p for p,d in mapping.items() if d!=source[p]}==ALLOWED[role],role
    if published:
        git('merge-base','--is-ancestor',revision,'origin/account-updates')
        assert sources('origin/account-updates',source)==source
    return dict(revision=revision,prior_counts=counts,existing_unique=len(union),new_unique=len(footprint),
                predicted={k:len(expected_files(k,maps[k])) for k in ('native','collector','fleet')},
                legacy_changes={r:sorted(paths) for r,paths in ALLOWED.items()},
                source_map_sha256=sha(PINS['canonical'](source)),origin_checked=published,
                admission_issued=False,publication_authorized=False)


if __name__=='__main__':
    print(json.dumps(review(),sort_keys=True))
