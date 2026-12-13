"""Separate parent-only invocation. No entry point to rehearsal or production."""
from pathlib import Path
import runpy
import sys

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    here=Path(__file__).resolve().parent
    c=runpy.run_path(str(here/'contract.py'))
    assert here==c['VIEW'] and len(sys.argv)==3 and sys.argv[1] in ('bootstrap','inside')
    entry=runpy.run_path(str(c['ACTORS']/'startup.py'))
    entry['handler']('parent-view',sys.argv[1],sys.argv[2])
