"""Append the adjacent E231 retry to E227 V7, with an exact additive restored-path ledger."""
from pathlib import Path
from hashlib import sha256
import ast
import json
import re
import runpy

if not __debug__:raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/'donor.py'))
A=runpy.run_path(str(HERE/'consumers.py'))
N=A['N']
R=D['R']
K=D['K']
TREE=N['TREE']
sha=lambda b:sha256(b).hexdigest()
roles=('native','collector','fleet')
native={N[k] for k in ('MODULE','PROFILE','ACTOR')}
collector={N['PROFILE'], A['POH']}
EXTEND={
    'native':{K['LIB']:native,'roster-tests.d':native},
    'collector':{'horizon266-overlap-compare.d':collector,'overlap-tests.d':collector},
    'fleet':{K['LIB']:native,'jetstreamer-r2.d':{N['PROFILE']},'reader-tests.d':{N['PROFILE']}},
}
COUNTS={'native':(383,328),'collector':(176,423),'fleet':(752,88)}
CHANGED={N['ROSTER'],N['FOCUSED'],N['VERIFY'],A['MAIN'],A['HOURLY'],A['TERMINAL'],A['FLEET']}
ADDED=native|collector


def selectors():
    old=json.loads((HERE.with_name('epoch231_99958116_enrollment_v4')/'additional-tests.json').read_bytes())
    tests={k:[] for k in roles}
    for role,entries in old['roles'].items():
        for entry in entries:
            name=entry['selector'].replace('::retained231_99958116::','::retained231_99958116_retry::')
            name=name.replace('retained_231_99958116_genuine_parent_view_is_only_parent_authority','retry_rejects_a_different_source_profile_or_incomplete_parent')
            name=name.replace('retained_99958116_scope_prices','retry_99958116_scope_prices')
            name=name.replace('retained231_99958116_full_strict','retry231_99958116_full_strict')
            name=name.replace('::retained231_99958116_poh::','::retained231_99958116_retry_poh::')
            name=name.replace('retained_99958116_keeps','retry_99958116_keeps')
            if role=='fleet': name=name.replace('retained_231_99958116_','retry_231_99958116_')
            assert name!=entry['selector'],name
            tests[role].append(dict(name=name,ignored=entry['ignored']))
    tests['native'].append(dict(name='native262::foundation_roster::roster_tests::retry231_99958116_quote_charges_the_four_producers_guard_and_watcher',ignored=False))
    tests['fleet'].append(dict(name='fleet::focused_foundation::tests::retry_231_evidence_and_live_argv_are_exact',ignored=False))
    assert {role:len(items) for role,items in tests.items()}=={'native':9,'collector':9,'fleet':3}
    return tests


def render(preflight_sha):
    assert re.fullmatch('[0-9a-f]{64}',preflight_sha) and int(preflight_sha,16)
    donor,basis=D['composed']()
    values=dict(donor)
    for name,key in (('focused','FOCUSED'),('roster','ROSTER'),('verification','VERIFY')):
        path=N[key]
        values[path]=N[name](donor[path])
    for name,key in (('main','MAIN'),('collector','HOURLY'),('terminal','TERMINAL')):
        path=A[key]
        values[path]=A[name](donor[path])
    values[A['FLEET']]=A['fleet'](donor[A['FLEET']],preflight_sha)
    values[A['POH']]=A['poh']()
    values[N['MODULE']]=N['native_module'](preflight_sha)
    values[N['ACTOR']]=(HERE/'verify_private.py').read_text()
    ast.parse(values[N['ACTOR']])
    values[N['PROFILE']]=(HERE/'profile-contract.json').read_text()
    assert sha(values[N['PROFILE']].encode())==N['SHA']
    assert {p for p in donor if donor[p]!=values[p]}==CHANGED and values.keys()-donor.keys()==ADDED
    assert {p for p,s in values.items() if preflight_sha in s}=={N['MODULE'],A['FLEET']}
    aliases=dict(basis['retained_aliases'])
    paths=dict(basis['paths'])
    for path,item in basis['paths'].items():
        assert aliases.setdefault(item['compiled_copy'],item['compiled_sha256'])==item['compiled_sha256']
    for path in CHANGED|ADDED:
        name=Path(path)
        target=path if path in ADDED else str(name.with_stem(name.stem+'_after227_retained231_dec13_v2'))
        assert target not in aliases
        paths[path]=dict(compiled_copy=target,compiled_sha256=sha(values[path].encode()))
    assert len(set(r['compiled_copy'] for r in paths.values()))==len(paths)==len(values)
    assert all(sha(raw.encode())==paths[path]['compiled_sha256'] for path,raw in values.items())
    tests=selectors()
    combined={role:basis['selectors'][role]+tests[role] for role in roles}
    for role,rows in combined.items():
        assert len({x['name'] for x in rows})==len(rows)
        for item in tests[role]:
            assert any('fn '+item['name'].split('::')[-1]+'(' in text for text in values.values()),item
    return values,dict(basis,schema='foundation-231-99958116-after227-overlay-v1',
        paths=paths,changed=sorted(set(basis['changed'])|CHANGED),added=sorted(set(basis['added'])|ADDED),
        retained_aliases=aliases,selectors=combined,additional_231=tests,preflight_sha256=preflight_sha,
        expected_counts={k:list(v) for k,v in COUNTS.items()},expected_unique_compiled=940,
        expected_unique_published=1054,production_admitted=False,native_compiled=False)


def from_actual(accepted_sha):
    gate=runpy.run_path(str(HERE/'preflight.py'))
    pre,*_=gate['inputs'](accepted_sha)
    pin=gate['receipt'](gate['STATE']/'preflight.json',pre)
    values,overlay=render(pin['sha256'])
    return values,overlay,pin


def extend_maps(builds,preflight_sha):
    """Upgrade the original accepted V7 depfiles. A still missing V7 build is never treated as acceptance."""
    values,overlay=render(preflight_sha)
    original,old=D['composed']()
    result={}
    for role in roles:
        build=builds[role]
        before=build[K['DEPFILES'][role]]
        oldmap=K['merge'](before)
        assert build['source_hashes']==oldmap
        assert (len(oldmap),len(build['additional_exact_tests']))==tuple(old['expected_counts'][role])
        assert not ADDED&oldmap.keys()
        for path in oldmap.keys()&original.keys():
            assert oldmap[path]==sha(original[path].encode())
        assert EXTEND[role].keys()<=before.keys()
        for name,X in EXTEND[role].items():
            if N['PROFILE'] in X:
                assert 'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment/profile-contract.json' in before[name]
        result[role]={leaf:{k:sha(values[k].encode()) if k in values else row[k]
                            for k in sorted(row.keys()|EXTEND[role].get(leaf,set()))} for leaf,row in before.items()}
        full=K['merge'](result[role])
        additions=overlay['additional_231'][role]
        assert set(r['name'] for r in additions).isdisjoint(build['additional_exact_tests'])
        assert (len(full),len(build['additional_exact_tests'])+len(additions))==COUNTS[role]
    assert result['native'][K['LIB']]==result['fleet'][K['LIB']]
    assert len(K['merge']({role:K['merge'](rows) for role,rows in result.items()}))==940
    return result,overlay


def public_inputs(maps,overlay,prior,base,private,restored):
    assert prior['schema']=='foundation-227-98265248-after256-joint-source-policy-v1'
    assert len(prior['published'])==1043 and prior['compiled_unique']==936
    compiled=K['merge']({role:K['merge'](rows) for role,rows in maps.items()})
    assert len(compiled)==940
    aliases=dict(prior['aliases'])
    aliases.update({p:row['compiled_copy'] for p,row in overlay['paths'].items() if p!=row['compiled_copy']})
    assert len(set(aliases.values()))==len(aliases) and set(aliases)<=compiled.keys()
    published=K['merge'](dict(prior=prior['published'],retained=overlay['retained_aliases'],
                               current={aliases.get(k,k):v for k,v in compiled.items()}))
    assert len(published)==overlay['expected_unique_published']==1054
    assert len({base,private,restored})==3
    assert all(re.fullmatch('[0-9a-f]{40}',v) for v in (base,private,restored))
    return dict(schema='foundation-231-99958116-after227-source-policy-v1',base=base,private=private,
                restored=restored,aliases=aliases,published=published,compiled_unique=940,
                admission_issued=False,publication_authorized=False)
