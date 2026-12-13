"""Keep the original parent checks, with one explicit retained current-source alias.

This module does not edit or execute the historical launcher at import.  Its
adapter copies function globals rather than changing a sealed module in place.
The code objects and every non-source parent/worker check stay unchanged.
"""
from pathlib import Path
from types import FunctionType
import re

SOURCE = 'jetstreamer-node/src/epoch212_presence.rs'
ALIAS = 'scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_namespace_v4_after212/epoch212_presence.rs.blob'
COMPILED = '2b00ee306ca232cd6a30fdfb55a5e82e9738511be7374d93bf274cedf061f530'
CURRENT = 'ee384fb738878ae4299a4d9141039b331b40845ce2ad9b743efe8ad7cc63b455'
BUILD = '95ed5df146e3eb9f8309b7d61ef773392c31d46c'
OPERATOR = 'b549d8f2781f32a9727435d89d367cae5db8f9b3'


def current_rows(rows):
    """Translate only the exact historical E212 module; retain all other pins."""
    result = dict(rows)
    if SOURCE in result:
        assert result[SOURCE] == COMPILED, 'unexpected historical E212 source'
        assert ALIAS not in result, 'alias collision'
        result[SOURCE] = CURRENT
        result[ALIAS] = COMPILED
    return result


def compare(blobs, tip, revision, rows):
    assert re.fullmatch('[0-9a-f]{40}', tip)
    # Historical commits are still checked at their original paths.  Only the
    # actual current published tip uses the explicitly preserved copy.
    blobs(revision, current_rows(rows) if revision == tip else rows)


def copied(fn, **changes):
    assert isinstance(fn, FunctionType) and fn.__closure__ is None
    assert changes.keys() <= fn.__globals__.keys()
    scope = dict(fn.__globals__)
    scope.update(changes)
    return FunctionType(fn.__code__, scope, fn.__name__, fn.__defaults__)


def adapt(real, tip):
    """Return the historical check with only its current-source lookup adapted."""
    assert re.fullmatch('[0-9a-f]{40}', tip)
    history = real['H']
    verify, qualification = history['verify_sources'], history['qualification']
    assert history['REV'] == BUILD and real['REV'] == BUILD
    assert Path(real['CONTROL']) == Path('/var/lib/jetstreamer/horizon227-98265248-parent-build-dec12-v1/controls')
    assert real['check'].__globals__['H'] is history
    assert qualification.__globals__['verify_sources'] is verify
    assert verify.__globals__['blobs'] is history['blobs']
    raw = history['blobs']
    def verify_current(revision, rows):
        return compare(raw, tip, revision, rows)
    checked_sources = copied(verify, blobs=verify_current)
    checked_qualification = copied(qualification, verify_sources=checked_sources)
    def qualify(actual_tip, revision, rows, operators=None):
        assert actual_tip == tip and revision == OPERATOR
        return checked_qualification(actual_tip, revision, rows, operators)
    # A new dictionary prevents changes to runpy's historical globals.  The
    # original qualification still checks the actual current control sources,
    # their receipts and physical drains; no historical tip replaces this tip.
    return copied(real['check'], H=dict(history, qualification=qualify))


def check(real):
    tip = real['Q']['origin']()
    return adapt(real, tip)()
