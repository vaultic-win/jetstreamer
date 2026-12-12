"""Check real immutable verifier metadata and produce the E212 dependency manifest offline."""
from pathlib import Path
import ast
import hashlib
import json
import re
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
W=Path('/home/ubuntu/.jetstreamer-private/foundation212-91677935-production-v998-dec12')
RDIR=W/'scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained'
REV='34e5dca041e304b1cd86156b13f59461df7dcf13'
LEGACY='48e3ba8738abc5c39997f20d71fbb4e1d33263cf'
V=Path('/var/lib/jetstreamer')
sha=lambda b:hashlib.sha256(b).hexdigest()
encode=lambda obj:(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
assert __debug__ and sha((RDIR/'review_production.py').read_bytes())=='73a518858f495ac96b7c3d7d2db1f7b12401904c8015edfc68c3477990cda42d'
assert sha((RDIR/'capacity.py').read_bytes())=='ad11f6cc043cebcd4e615620e63d31f59838c475d8bc5e5f8703f98defd10b9b'
assert sha((RDIR/'seal_dispatch.py').read_bytes())=='1579e4ead4406348cfdb134dd11db5f36bdf1ff7fc0ed40043cf8cf25a94e38e'
R=SimpleNamespace(**runpy.run_path(str(RDIR/'review_production.py')))
REQUIRED=runpy.run_path(str(RDIR/'seal_dispatch.py'))['REQUIRED_TESTS']
C=SimpleNamespace(**runpy.run_path(str(HERE/'compatibility.py')))

def passed_names(doc):
    if isinstance(doc,str):
        return set(re.findall(r'^test (\S+) \.\.\. ok$',doc,re.M))
    if isinstance(doc,dict):
        return passed_names(list(doc.values()))
    if isinstance(doc,list):
        return set().union(*(passed_names(x) for x in doc))
    return set()

def timings(build):
    # Launch is written after service start. These are measured intervals between receipts.
    path=Path(build['launch']['path'])
    launch=C.bound(build['launch'])
    drained=C.ref(path.parent/'verified-drain.json')
    drain=C.bound(drained)
    assert drain['launch']==build['launch'] and drain['pid1_success']==build['pid1_success']
    assert drain['invocation_id']==launch['owner']['InvocationID'] and drain['physically_drained']
    t=int(re.search(r'(?:^|;)t=([0-9a-f]+)',drain['pid1_success'])[1],16)*1000
    a=path.stat().st_mtime_ns
    b=Path(drained['path']).stat().st_mtime_ns
    assert a<t<b
    return dict(launch=build['launch'],drain=drained,iid=drain['invocation_id'],
                launch_receipt_to_pid1_exit_seconds=round((t-a)/1e9,6),
                launch_receipt_to_drain_seconds=round((b-a)/1e9,6))

def actor_paths(epoch,actor):
    tree=ast.parse(actor)
    methods={m.name:m for m in tree.body if isinstance(m,ast.FunctionDef)}
    paths=[x.value for x in ast.walk(methods['semantic']) if isinstance(x,ast.Constant)
           and isinstance(x.value,str) and x.value.endswith('.rs')]
    assert len(paths)==(8 if epoch==229 else 4)
    policy=ast.unparse(methods['verification_roster'])
    assert 'source_revision' in policy and '--is-ancestor' in policy and 'verification_handoff.rs' in policy
    assert 'compiled_sources' in ast.unparse(methods['plan']) and 'compared_paths' in ast.unparse(methods['plan'])
    for check in ('verification_roster','admission_census','actor_revision'):
        assert check in ast.unparse(methods['dispatch'])
    if epoch==230:
        assert 'compare-retained230-99689371-retry-strict-overlap' in ast.unparse(methods['verify'])
    else:
        assert 'strict-overlap' not in ast.unparse(methods['verify'])
    return sorted(paths)

def audit():
    review=R.review(REV)
    assert review['source_map_sha256']=='1799ab72ba20837b04fa13d405d37590cfce7f3ad1ee3a9187120c7c5f2609ca'
    reader=C.bound(C.READER)
    catalog=json.loads(C.catalog_bytes())
    assert len(catalog['compared_paths'])==28 and not C.git('diff','--name-only',reader['revision'],REV,'--',*catalog['compared_paths'])
    prior=C.prior(229)
    old_release=C.bound(prior['members']['verification-release.json']['ref'])
    old_refs={k:old_release['native_builds'][tag] for k,tag in [('native','roster'),('fleet','fleet')]}
    data={k:C.bound(r)['source_hashes'] for k,r in old_refs.items()}
    data.update(collector229=R.historical('collector')['source_hashes'],collector230=R.historical('prior')['source_hashes'],
                reader=reader['compiled_sources'])
    assert {role:len(m) for role,m in data.items()}==dict(native=300,fleet=673,collector229=119,collector230=112,reader=77)
    previous={}
    for mapping in data.values():C.merge_checked(previous,mapping)
    C.source_check(LEGACY,previous)
    assert len(previous)==873
    proposed=R.sources(REV,previous)
    delta={role:{p:dict(previous=h,candidate=proposed[p]) for p,h in mapping.items() if proposed[p]!=h}
           for role,mapping in data.items()}
    assert {k:set(v) for k,v in delta.items()}==dict(native=R.CHANGES,fleet=R.CHANGES|{R.J},collector229=set(),collector230=set(),reader=set())
    kit={}
    union={}
    for role in ('native','collector','fleet'):
        accepted=R.historical(role)
        expected=R.expected_files(role,accepted['source_hashes'])
        hashes=R.sources(REV,expected)
        C.merge_checked(union,hashes)
        required=REQUIRED['roster' if role=='native' else role]
        names=passed_names(accepted)
        assert len(names)=={'native':443,'collector':257,'fleet':74}[role] and set(required).isdisjoint(names)
        kit[role]=dict(donor_acceptance=C.pin(V/R.DONOR[role][0]/'accepted-build.json',R.DONOR[role][1]),
                       donor_timing=timings(accepted),donor_passes=len(names),
                       source_count=len(hashes),source_map_sha256=sha(encode(hashes)),
                       additional_selectors=list(required),prior_exact_tests=len(accepted['additional_exact_tests']))
    for role in ('collector229','collector230','reader'):C.merge_checked(union,data[role])
    assert len(union)==len(previous)+1+5+4
    lanes={}
    for e in (229,230):
        # Only the original bindings and historical metadata are used for the offline branch.
        pair=dict(controls=old_refs,checked_source=REV,reader=reader['artifacts']['verify_archive'])
        old=C.current_lane(e,pair)
        scope=old['scope']
        actor=R.git('show',REV+':'+scope['actor_source'])
        calls=actor_paths(e,actor)
        assert set(calls)<=set(data['collector'+str(e)])
        assert sha(actor)==scope['actor']['sha256']==data['native'][scope['actor_source']]==data['fleet'][scope['actor_source']]
        for role,tag in [('native','roster'),('fleet','fleet')]:
            assert old_refs[role]==old['release']['native_builds'][tag]
        lanes[e]=dict(registration=old['watcher']['registration'],producer=old['claim']['invocation_id'],
                watcher=old['watcher']['watcher']['InvocationID'],actor=scope['actor'],actor_source=scope['actor_source'],
                scope=old['original']['dispatch-scope.json'],installation=old['original']['installation.json'],
                release=scope['roster_release'],collector=old['release']['native_builds']['collector'],
                collector_checked_at_tip=calls,strict_positions=old['profile']['strict_overlap_required']['positions'],
                automatic_strict_overlap=e==230,protected=len(C.prior(e)['protected']))
    fifth='scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989414/'
    code=R.git('show',REV+':'+fifth+'strict_prefix.py')
    assert sha(code)=='1e5ba7d824cf43785ddb6eeab3892e1950abdb315b5ed1de0e80b7128dca63e4'
    assert b"native=release['roster']" in code and b"STATE/f'dispatch-release-" in code
    producer=C.bound(old_release['producer_release'])
    assert producer['roster']==old_release['roster'] and producer['native_builds']==old_release['native_builds']
    assert b'strict229_fifth::active(n)?' in R.git('show',REV+':'+R.N+'.rs')
    assert b'retained212_91677935' not in R.git('show',LEGACY+':'+R.N+'.rs')
    assert b'retained212_91677935' in R.git('show',REV+':'+R.N+'.rs')
    return dict(schema='foundation-212-91677935-dispatch-preparation-v1',source_revision=REV,production_kit_sha256=C.PREPARED,
        original_revision=LEGACY,old_controls=old_refs,prior_count=len(previous),prior_map_sha256=sha(encode(previous)),
        counts={k:len(v) for k,v in data.items()},reader_compared=len(catalog['compared_paths']),reader=C.READER,
        conflicts=delta,lanes=lanes,expected=kit,expected_union_count=len(union),expected_union_sha256=sha(encode(union)),
        strict229=dict(source=fifth+'strict_prefix.py',sha256=sha(code),producer_release=old_release['producer_release'],
            requested_census=producer['roster'],recognizes_successor=False,uses_original_dispatch=True),
        original_census_recognizes_successor=False,builds_executed=False,installed=False,observed_live=False,
        publication_authorized=False,admission_issued=False)

if __name__=='__main__':print(encode(audit()).decode(),end='')
