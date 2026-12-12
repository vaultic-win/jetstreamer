from pathlib import Path
import hashlib,runpy
FITTER=Path('/var/lib/jetstreamer/horizon229-98994104-worker-build-dec12-v1/controls/fit.py')
def live(census,kit,cpu,ram,disk):
    assert FITTER.resolve()==FITTER and FITTER.stat().st_uid==0 and not FITTER.stat().st_mode & 0o222
    assert hashlib.sha256(FITTER.read_bytes()).hexdigest()=='f95673d2762a6e4e9c3f42dc447b686578739a60183a92599b84638c88ede420'
    return runpy.run_path(str(FITTER))['live'](census,kit,cpu,ram,disk)
