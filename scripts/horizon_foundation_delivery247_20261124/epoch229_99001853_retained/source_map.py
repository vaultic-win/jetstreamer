"""Predict E229 rustc source inputs and selectors from the accepted, private E231 V4 release."""
from pathlib import Path
import re

DONOR = 'cd11aaf27616d08e8a229750a4f1dc4b8e615c45'
RESTORED = '5cce23aff86ed5b86317be2e72e2ec9f7ad75a1f'
V = Path('/var/lib/jetstreamer')
DONOR_KITS = 'horizon231-99958116-controls-v1023-dec13-v4-'
PACKAGE = 'scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/'
NATIVE = 'tools/singleton211-launch/src/native262/foundation_roster/'
COLLECTOR = 'tools/horizon266-overlap-compare/src/terminal/'
REGISTRY = NATIVE+'verification_handoff.rs'
HOURLY = COLLECTOR+'hourly_retained230_next.rs'
ROLE_COUNT = {'native':341, 'collector':151, 'fleet':712}
OLD_SELECTORS = {'native':207, 'collector':331, 'fleet':69}
NEW_SELECTORS = {'native':9, 'collector':37, 'fleet':4}
NATIVE_INPUTS = (NATIVE+'retained229_99001853.rs', NATIVE+'strict229_99001853.rs',
                 PACKAGE+'verify_private.py',
                 'scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_231_264_266/dispatch.py')
COLLECTOR_INPUTS = (COLLECTOR+'hourly229_99001853_retained.rs', COLLECTOR+'hourly229_99001853_causal.rs',
                    COLLECTOR+'causal229_99001853_poh.rs')


def additional(kind, donor, selectors):
    old = set(donor['additional_exact_tests'])
    assert len(old) == OLD_SELECTORS[kind]
    names = set()
    selected = []
    for row in selectors[kind]:
        assert set(row) == {'selector','ignored'} and type(row['ignored']) is bool
        name = row['selector']
        assert re.fullmatch(r'[A-Za-z0-9_:]+',name) and name not in names
        names.add(name)
        if name not in old:
            selected.append(dict(name=name,ignored=row['ignored']))
    assert len(selected)==NEW_SELECTORS[kind]
    assert sum(x['ignored'] for x in selected)==dict(native=1,collector=6,fleet=2)[kind]
    return selected


def translated(before, aliases, additions):
    """Apply the same transform separately to every test and production depfile."""
    assert set(additions)==set(NATIVE_INPUTS+COLLECTOR_INPUTS) and len(aliases)==14
    assert not set(before)&set(additions)
    result=before.copy()
    for name in aliases.keys() & before.keys():
        assert before[name]==aliases[name]['donor_sha256'],name
        result[name]=aliases[name]['compiled_sha256']
    for sentinel,names in ((REGISTRY,NATIVE_INPUTS),(HOURLY,COLLECTOR_INPUTS)):
        if sentinel in before:
            result.update({key:additions[key] for key in names})
    return result


def check_compiled(kind, build, donor, aliases, additions, selectors):
    assert kind in ROLE_COUNT and donor['source_revision']==DONOR
    assert len(donor['source_hashes'])==ROLE_COUNT[kind]
    assert re.fullmatch('[0-9a-f]{40}',build['source_revision']) and build['source_revision']!=DONOR
    for item in (build,donor):
        assert item['tests_passed'] is True and item['publication_authorized'] is False
        for name,result in item['additional_exact_tests'].items():
            assert f'test {name} ... ok' in result.splitlines(), name
            assert re.search(r'^test result: ok\. 1 passed; 0 failed; 0 ignored;',result,re.M),name
    predicted=translated(donor['source_hashes'],aliases,additions)
    assert len(predicted)==ROLE_COUNT[kind]+(3 if kind=='collector' else 4)
    assert build['source_hashes']==predicted
    field='compiled_depfiles' if kind=='collector' else 'per_depfile_source_hashes'
    maps={key:translated(v,aliases,additions) for key,v in donor[field].items()}
    assert build[field]==maps
    assert predicted=={k:v for sub in maps.values() for k,v in sub.items()}
    assert all(sub.items()<=predicted.items() for sub in maps.values())
    old=set(donor['additional_exact_tests'])
    current={x['name'] for x in additional(kind,donor,selectors)}
    assert set(build['additional_exact_tests'])==old|current
    return True
