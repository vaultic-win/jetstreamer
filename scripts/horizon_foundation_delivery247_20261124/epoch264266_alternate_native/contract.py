"""Candidate-specific resource bounds. Import is inert and never observes the host."""
from pathlib import Path
import re
import runpy
if not __debug__:
    raise RuntimeError('Assertions required')
HERE=Path(__file__).resolve().parent
E=runpy.run_path(str(HERE/'compare.py'))
V=E['BASE']
BASE='ad88137b4b4b3e7700154a1fa7d769b46e44fbe5'
SOURCE='scripts/horizon_foundation_delivery247_20261124/'
MODE=next((mode for mode,path in E['KITS'].items() if path==HERE),'build')
EPOCH=266 if MODE=='266' else 264
ROOT=CONTROL=E['KITS'][MODE]
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
CPUS=[60,61] if MODE=='266' else [30,31]
PHYSICAL=set(CPUS+[c+64 for c in CPUS])
MASK=f'{CPUS[0]}-{CPUS[-1]}'
RAM=1<<30
WORK=128<<20
DISK=128<<20
LIMIT=120
CUSTODY=90

def fixed(value,n=64):
    assert isinstance(value,str) and re.fullmatch('[0-9a-f]{'+str(n)+'}',value) and int(value,16)
    return value

def pin(p,sha):
    return dict(path=str(p),sha256=fixed(sha))

def window(deadline,now):
    assert deadline-1800<=now<deadline-LIMIT-CUSTODY, 'Need 120 s task plus 90 s reporting headroom'

def unit(mode):
    return E['UNITS'][mode]
