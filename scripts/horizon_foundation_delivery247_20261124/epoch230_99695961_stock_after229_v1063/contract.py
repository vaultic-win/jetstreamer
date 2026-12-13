"""Read-only input bindings for the E229 post-failure derivative of the worker fit."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
W=runpy.run_path(str(HERE/'window.py'))
ORIGINAL=runpy.run_path(str(W['worker_source']()/'contract.py'))
for key in ('V','MASK','pin','SOURCE','BASE','CPUS','PHYSICAL','RAM','DISK','ROOT','CUSTODY','LIMIT','window'):
    globals()[key]=ORIGINAL[key]
CONTROL=W['DEST']
