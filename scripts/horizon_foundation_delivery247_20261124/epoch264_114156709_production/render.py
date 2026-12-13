"""Render the complete E264 source model in memory, with explicit source-only emission."""
from pathlib import Path
import ast,json,runpy
HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/'overlay.py'));P=runpy.run_path(str(HERE/'profile.py'));C=P['C'];O=runpy.run_path(str(HERE/'operator_renderer.py'))
DONORS={k:C['pin']('/var/lib/jetstreamer/horizon227-98265248-replay-build-dec13-v1-'+('native' if k=='roster' else k)+'/accepted-build.json',v) for k,v in {'roster':'bdd2c14525e049ed62db61898c38d004f5932f0241c71a0e6b12e0383ecd66f9','collector':'7b3baa92245afc6fca0ce6a5de499da2c5401f4b325c521703c498c03524dee7','fleet':'514f9c5a8b5a5b14543857be1a856ee7ba529da4dd6d5c54f61b786fc3207be5'}.items()}
def render():
 selection=json.loads((HERE/'resource-selection.json').read_bytes());assert (selection['tree_gib'],selection['producer_ram_gib'])==(704,160)
 metadata=P['render'](selection,C['pin'](C['STATE']/'resource-selection.json',C['sha'](C['encode'](selection))))
 sources,overlay=X['compose'](metadata)
 gate=(HERE/'source_gate.py.in').read_text();n=X['N'];c=X['C'];prefix=X['P']
 values={'E264_DONOR_ACCEPTANCES':DONORS,'E264_SOURCE_ALIASES':{k:v['compiled_copy'] for k,v in overlay['paths'].items()},'E264_RETAINED_SOURCES':overlay['retained'],'E264_CHANGED_SOURCES':list(X['CHANGED']),
  'E264_ADDED_SOURCES':{'roster':[X['NATIVE'],prefix+'verify_private.py',prefix+'peer_dispatch.py',prefix+'peer227_dispatch.py'],'fleet':[X['NATIVE'],prefix+'verify_private.py',prefix+'peer_dispatch.py',prefix+'peer227_dispatch.py'],'collector':[X['COLLECTOR'],prefix+'epoch-hashes.txt']},
  'E264_NEW_SELECTORS':{('roster' if k=='native' else k):v for k,v in overlay['selectors'].items()}}
 for key,value in values.items():assert gate.count(key)==1;gate=gate.replace(key,repr(value))
 operators=O['render'](metadata,gate)
 operators.update(runpy.run_path(str(HERE/'peer_renderer.py'))['render'](gate))
 sources.update(operators)
 for name,data in metadata.items():sources[prefix+'prepared/'+name]=data.decode()
 sources[prefix+'epoch-hashes.txt']=(HERE/'epoch-hashes.txt').read_text()
 for name,data in sources.items():
  if name.endswith('.py'):ast.parse(data,filename=name)
  if name.endswith('.json'):json.loads(data)
 overlay['operator_sources']={k:X['sha'](v) for k,v in operators.items()}
 overlay['metadata']={k:X['sha'](v) for k,v in metadata.items()}
 return sources,overlay
if __name__=='__main__':
 sources,overlay=render();print(json.dumps(dict(files=len(sources),overlay=overlay),sort_keys=True))
