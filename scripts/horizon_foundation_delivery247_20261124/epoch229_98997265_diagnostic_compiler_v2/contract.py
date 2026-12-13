"""Inert E229 A+B candidate for the unchanged post229 V5b pricing implementation."""
from pathlib import Path
import re
V=Path('/var/lib/jetstreamer')
BASE='ad88137b4b4b3e7700154a1fa7d769b46e44fbe5'
SOURCE='scripts/horizon_foundation_delivery247_20261124/'
EPOCH=229
CONTROL=ROOT=V/'horizon229-98997265-diagnostic-ab-build-dec13-v2'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
CPUS=[0,1]
PHYSICAL={0,1,64,65}
MASK='0-1'
RAM=1<<30
WORK=128<<20
DISK=128<<20
LIMIT=120
CUSTODY=90

def fixed(value,n=64):
    assert isinstance(value,str) and re.fullmatch('[0-9a-f]{'+str(n)+'}',value) and int(value,16)
    return value

def pin(p,sha):return dict(path=str(p),sha256=fixed(sha))

def window(deadline,now):
    assert deadline-1800<=now<deadline-LIMIT-CUSTODY,'Need 120 s compiler plus 90 s reporting/drain headroom'

def unit(mode):
    assert mode=='build'
    return 'qa-foundation-229-98997265-diagnostic-ab-build-dec13-v2.service'
