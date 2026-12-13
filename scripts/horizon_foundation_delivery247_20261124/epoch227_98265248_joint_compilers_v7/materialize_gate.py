"""Render an immutable gate after genuine contract preparation; no writes."""
from pathlib import Path
import ast,runpy
HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/'qualification.py'))
DEPENDENCIES=('qualification.py','prior_gate.py','peers.py')
def render(reference):
 G['exact'](reference,G['BASE']/'contract.json')
 template=(HERE/'source_gate.py.in').read_text();assert template.count('@CONTRACT@')==1
 source=template.replace('@CONTRACT@',repr(reference));ast.parse(source)
 return dict({'source_gate.py':source.encode()},**{n:(HERE/n).read_bytes() for n in DEPENDENCIES})
