"""Phase-specific bounds for the published V5b pricing functions."""
from pathlib import Path
import re
import runpy

if not __debug__:
    raise RuntimeError("Assertions required")
HERE = Path(__file__).resolve().parent
E = runpy.run_path(str(HERE / 'compare.py'))
V = E['BASE']
# The original E229 release names this operator revision.
BASE = 'ad88137b4b4b3e7700154a1fa7d769b46e44fbe5'
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/'
ROOT = CONTROL = HERE if HERE in E['KITS'].values() else E['BUILD']
LOCK = V / 'horizon-seven-publication-controller-v222/cycle.lock'
CPUS = [20, 21]
PHYSICAL = {20, 21, 84, 85}
MASK = '20-21'
RAM = 1 << 30 if CONTROL == E['BUILD'] else 512 << 20
DISK = 128 << 20
LIMIT = 120
CUSTODY = 90


def fixed(value, n=64):
    assert isinstance(value, str) and re.fullmatch('[0-9a-f]{'+str(n)+'}',value) and int(value,16)
    return value


def pin(p,sha):
    return dict(path=str(p),sha256=fixed(sha))


def window(deadline, now):
    assert deadline-1800 <= now < deadline-LIMIT-CUSTODY, 'Require a fresh compatible cut and more than 210 s remaining'


def unit(mode):
    return E['UNITS'][mode]
