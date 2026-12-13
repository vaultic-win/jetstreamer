"""Compose the E229 V5 overlay on the fixed E231 repair and retained E227 peers."""
import ast
import json
from pathlib import Path
import re
import runpy

if not __debug__: raise RuntimeError("enable assertions")
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'model.py'))
K,E,SHA,P,N,D=(M[k] for k in ('K','E','SHA','P','N','D'))
CHANGED={D[k] for k in M['ACTIVE']}
ADDED=set(N.values())
ROLES=('native','collector','fleet')
COUNTS={'native':(386,335),'collector':(179,460),'fleet':(755,92)}
NATIVE={N[k] for k in ('old','st','vv')}
COLLECTOR={N[k] for k in ('sr','ca','po')}
EXTEND={'native':{K['LIB']:NATIVE,'roster-tests.d':NATIVE},
        'collector':{'horizon266-overlap-compare.d':COLLECTOR,'overlap-tests.d':COLLECTOR},
        'fleet':{K['LIB']:NATIVE}}


def selectors():
    prior=json.loads((P['V1']/'control-selectors.json').read_bytes())
    extra={role:[dict(name=M['retry'](r['selector']),ignored=r['ignored'])
                 for r in prior[role] if r['selector']!=M['retry'](r['selector'])] for role in ROLES}
    extra['native'].append(dict(name='native262::foundation_roster::retained229_99001853_v5::alias_tests::private_guard_alias_must_be_read_only_and_point_to_new_backing',ignored=False))
    extra['fleet'].append(dict(name='fleet::focused_foundation::tests::postincident_229_guard_and_bootstrap_are_exact',ignored=False))
    assert [len(extra[r]) for r in ROLES]==[7,37,4]
    assert [sum(t['ignored'] for t in extra[r]) for r in ROLES]==[1,6,1]
    return extra


def render():
    original,basis,inputs=M['inputs']()
    changed=M['native'](inputs)|M['collector'](inputs)|M['fleet'](inputs)
    changed['vv']=(HERE/'verify_private.py').read_text()
    ast.parse(changed['vv'])
    values=dict(original)
    values.update({N.get(k,D[k]):text for k,text in changed.items()})
    assert values.keys()-original.keys()==ADDED and len(ADDED)==6
    assert {k for k in original if values[k]!=original[k]}==CHANGED and len(CHANGED)==8
    assert {k for k,v in values.items() if M['PREFLIGHT'] in v}=={N['old'],D['ho'],D['fl']}
    retained=dict(basis['retained_aliases'])
    paths=dict(basis['paths'])
    for row in paths.values():
        assert retained.setdefault(row['compiled_copy'],row['compiled_sha256'])==row['compiled_sha256']
    for path in CHANGED|ADDED:
        f=Path(path)
        to=path if path in ADDED else str(f.with_stem(f.stem+'_after231_retained229_v5_dec13'))
        assert to not in retained
        paths[path]=dict(compiled_copy=to,compiled_sha256=SHA(values[path].encode()))
    assert len({row['compiled_copy'] for row in paths.values()})==len(paths)==len(values)
    assert all(SHA(raw.encode())==paths[path]['compiled_sha256'] for path,raw in values.items())
    tests=selectors()
    combined={r:basis['selectors'][r]+tests[r] for r in ROLES}
    for role,rows in combined.items():
        assert len({x['name'] for x in rows})==len(rows)
        for test in tests[role]:
            name=test['name'].split('::')[-1]
            # Nested discriminator tests belong to the retained child modules.
            if not re.search('::(third|fourth|fifth|sixth)_discriminator::',test['name']):
                assert any('fn '+name+'(' in text for text in changed.values()),test
    return values,dict(basis,schema='foundation-229-99001853-after231-overlay-v5',
            paths=paths,changed=sorted(set(basis['changed'])|CHANGED),added=sorted(set(basis['added'])|ADDED),
            retained_aliases=retained,selectors=combined,additional_229=tests,
            preflight_229_sha256=M['PREFLIGHT'],profile_229_sha256=M['PROFILE'],
            expected_counts={r:list(v) for r,v in COUNTS.items()},expected_unique_compiled=946,
            expected_unique_published=1068,production_admitted=False,native_compiled=False)


def from_actual():
    profile,proof=P['profiles']()
    assert P['encoded'](profile)==(HERE/'profile-contract.json').read_bytes()
    assert P['encoded'](proof)==(HERE/'preflight-contract.json').read_bytes()
    return render()


def extend_maps(builds):
    """The accepted E231 triple must cover every donor depfile and executed selector."""
    values,overlay=render()
    original,basis=E['render'](M['PRIOR'])
    result={}
    for role in ROLES:
        build=builds[role]
        old=build[K['DEPFILES'][role]]
        before=K['merge'](old)
        assert before==build['source_hashes']
        assert [len(before),len(build['additional_exact_tests'])]==basis['expected_counts'][role]
        assert all(row['name'] in build['additional_exact_tests'] for row in basis['selectors'][role])
        assert not before.keys()&ADDED and EXTEND[role].keys()<=old.keys()
        for path in before.keys()&original.keys():
            assert before[path]==SHA(original[path].encode()),path
        for leaf,additions in EXTEND[role].items():
            assert all(D[next(k for k,v in N.items() if v==path)] in old[leaf] for path in additions)
        result[role]={leaf:{k:SHA(values[k].encode()) if k in values else row[k]
                            for k in sorted(row.keys()|EXTEND[role].get(leaf,set()))} for leaf,row in old.items()}
        delta=overlay['additional_229'][role]
        assert set(item['name'] for item in delta).isdisjoint(build['additional_exact_tests'])
        assert (len(K['merge'](result[role])),len(build['additional_exact_tests'])+len(delta))==COUNTS[role]
    assert result['native'][K['LIB']]==result['fleet'][K['LIB']]
    assert len(K['merge']({r:K['merge'](m) for r,m in result.items()}))==946
    return result,overlay


def public_inputs(maps,overlay,prior,base,private,restored):
    assert prior['schema']=='foundation-231-99958116-after227-source-policy-v1'
    assert len(prior['published'])==1054 and prior['compiled_unique']==940
    compiled=K['merge']({r:K['merge'](m) for r,m in maps.items()})
    assert len(compiled)==946
    aliases=dict(prior['aliases'])
    aliases.update({k:r['compiled_copy'] for k,r in overlay['paths'].items() if k!=r['compiled_copy']})
    assert len(set(aliases.values()))==len(aliases) and set(aliases)<=compiled.keys()
    published=K['merge'](dict(prior=prior['published'],retained=overlay['retained_aliases'],
                               current={aliases.get(k,k):v for k,v in compiled.items()}))
    assert len(published)==1068
    assert len({base,private,restored})==3 and all(re.fullmatch('[a-f0-9]{40}',v) for v in (base,private,restored))
    return dict(schema='foundation-229-99001853-after231-source-policy-v5',base=base,private=private,
                restored=restored,aliases=aliases,published=published,compiled_unique=946,
                admission_issued=False,publication_authorized=False)
