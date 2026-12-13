"""Exact independent E264 collector candidate for unchanged full V5b fitting."""
from pathlib import Path
import re
V=Path('/var/lib/jetstreamer')
BASE='ad88137b4b4b3e7700154a1fa7d769b46e44fbe5'
SOURCE='scripts/horizon_foundation_delivery247_20261124/'
EPOCH=264
CONTROL=ROOT=V/'horizon264266-alternate-recovery-dec13-v2'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
CPUS=[30,31]
PHYSICAL={30,31,94,95}
MASK='30-31'
RAM=128<<20
WORK=0
DISK=2<<20
LIMIT=60
CUSTODY=90

def fixed(v,n=64):
    assert isinstance(v,str) and re.fullmatch('[0-9a-f]{'+str(n)+'}',v) and int(v,16)
    return v

def pin(p,sha):return dict(path=str(p),sha256=fixed(sha))

def unit(mode):
    assert mode=='collect'
    return 'foundation-264-alternate-recovery-dec13-v2.service'

def window(deadline,now):
    assert deadline-1800<=now<deadline-LIMIT-CUSTODY
