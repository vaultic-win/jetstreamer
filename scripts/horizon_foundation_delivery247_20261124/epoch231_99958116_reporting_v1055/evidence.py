"""Separate authenticated non-JSON package members from JSON fleet evidence."""
from pathlib import Path


def package_sources(bridge):
    """Enumerate the exact non-JSON payload of the two old and two switched packages."""
    expected = set()
    for phase, stem in bridge['NAMES'].items():
        old, current = bridge['PRIOR'](stem), bridge['NEW'](stem)
        dispatch = f'foundation-227-98265248-private-{stem}-dispatch-v7.service'
        collect = f'foundation-227-98265248-private-{stem}-collect-v7.service'
        expected.update(old/name for name in ('verify-private.py', 'SHA256SUMS', dispatch, collect))
        if phase == 'poh':
            expected.update(old/name for name in ('producer-start.jsonl', 'install_verification.py', 'controller-handoff.conf'))
        expected.update(current/name for name in ('verify-private.py', 'source_gate.py', 'source_cache.py', dispatch))
    assert len(expected) == 19
    return expected


def split_checked_sources(values, expected, ref):
    """Require the entire previously checked set; no arbitrary non-JSON extensions."""
    evidence, checked = [], []
    paths = set()
    for item in values:
        path = Path(item['path'])
        assert path.is_absolute() and path not in paths
        paths.add(path)
        assert set(item) == {'path', 'sha256'} and ref(str(path)) == item
        if path in expected:
            checked.append(item)
        else:
            assert path.suffix == '.json', path
            evidence.append(item)
    assert {Path(r['path']) for r in checked} == expected
    return evidence, checked
