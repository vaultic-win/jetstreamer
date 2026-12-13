"""Candidate-only parameters for the unchanged V5b full-roster fitter."""
from pathlib import Path
import re

def pin(path,digest):
    assert isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
    return dict(path=str(path),sha256=digest)

def window(deadline,now):
    assert deadline-1800 <= now < deadline-120-90, 'Need full120s bound plus90s reporting headroom'

def contract(epoch):
    assert epoch in (264,266)
    cpus=[30,31] if epoch==264 else [60,61]
    target=114163221 if epoch==264 else 115181040
    root=Path('/var/lib/jetstreamer')/f'horizon{epoch}-{target}-pre-gcs-compact-v1'
    return dict(EPOCH=epoch,V=Path('/var/lib/jetstreamer'),ROOT=root,CONTROL=root/'controls',
      BASE='ad88137b4b4b3e7700154a1fa7d769b46e44fbe5',
      SOURCE='scripts/horizon_foundation_delivery247_20261124/',CPUS=cpus,
      PHYSICAL=set(cpus+[c+64 for c in cpus]),RAM=1<<30,DISK=128<<20,
      WORK=128<<20,LIMIT=120,CUSTODY=90,pin=pin,window=window)
