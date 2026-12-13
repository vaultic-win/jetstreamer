"""Literal source checks for the separate inert startup package."""
from pathlib import Path
import hashlib,runpy
HERE=Path(__file__).resolve().parent
SOURCE=Path('scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_startup_after253')
TOOLS=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v2')
BRIDGE_SOURCE=SOURCE.with_name('epoch227_98265248_guard_after253')/'bridge.py'
BRIDGE_SHA='be67aa522e55baeec47e384f682d1773f174bea399330757e3a56adfd28f414f'
NS=SOURCE.with_name('epoch227_98265248_namespace_after253')


def sha(raw):return hashlib.sha256(raw).hexdigest()
def admission(root):
 bridge=root/BRIDGE_SOURCE
 assert sha(bridge.read_bytes())==BRIDGE_SHA
 b=runpy.run_path(str(bridge))
 originals={k:(root/b['SOURCE']/k).read_bytes() for k in b['ORIGINAL']}
 return b['render'](originals,{38,44}),b

def check(source):
 assert source['schema']=='foundation-227-98265248-inert-publication-v2'
 c=runpy.run_path(str(HERE/'contract.py'))
 root=Path(source['checkout']);revision=source['source_revision'];q=c['S']['root_gate']()
 tip=q['origin']();q['git']('merge-base','--is-ancestor',revision,tip)
 files,b=admission(root)
 for rev in (revision,tip):
  q['blobs'](rev,{str(SOURCE/k):v for k,v in source['operator_hashes'].items()})
  q['blobs'](rev,{str(BRIDGE_SOURCE):BRIDGE_SHA})
  q['blobs'](rev,{str(b['SOURCE']/k):v for k,v in b['ORIGINAL'].items()})
 assert set(source['operator_hashes'])==set(c['IMMUTABLE'])
 assert source['admission_hashes']=={k:sha(v) for k,v in files.items()}
 assert source['prerequisites']==c['prerequisite_ref']()
 assert source['guard_acceptance']==c['ACCEPTED'] and source['guard']==c['GUARD']
 if HERE==TOOLS:
  for name,digest in source['operator_hashes'].items():assert c['ref'](HERE/name)['sha256']==digest
  for name,raw in files.items():assert (HERE/name).read_bytes()==raw
 return True
