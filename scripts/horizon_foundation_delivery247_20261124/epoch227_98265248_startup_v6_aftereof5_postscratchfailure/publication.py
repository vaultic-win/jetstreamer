"""Bind each current startup source and exact copied joint-capacity companion."""
from pathlib import Path
import hashlib,runpy
HERE=Path(__file__).resolve().parent
SOURCE=Path('scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_startup_v6_aftereof5_postscratchfailure')
TOOLS=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-fixture-tools-v6-eof5-postscratchfailure')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def admission(root):
 c=runpy.run_path(str(HERE/'contract.py'))
 return {n:(root/SOURCE/n).read_bytes() for n in c['ADMISSION_FILES']},None

def check(source):
 assert source['schema']=='foundation-227-98265248-inert-publication-v6'
 c=runpy.run_path(str(HERE/'contract.py'))
 root=Path(source['checkout']);revision=source['source_revision'];q=c['S']['root_gate']()
 tip=q['origin']();q['git']('merge-base','--is-ancestor',revision,tip)
 files,_=admission(root)
 for rev in (revision,tip):
  q['blobs'](rev,{str(SOURCE/k):v for k,v in source['operator_hashes'].items()})
  q['blobs'](rev,{str(SOURCE/k):sha(v) for k,v in files.items()})
 assert set(source['operator_hashes'])==set(c['IMMUTABLE'])
 assert source['admission_hashes']=={k:sha(v) for k,v in files.items()}
 assert source['prerequisites']==c['prerequisite_ref']()
 assert source['guard_acceptance']==c['acceptance']() and source['guard']==c['guard']()
 if HERE==TOOLS:
  for name,digest in source['operator_hashes'].items():assert c['ref'](HERE/name)['sha256']==digest
  for name,raw in files.items():assert (HERE/name).read_bytes()==raw
  assert (HERE/'previous-controls-binding.json').read_bytes()==(c['EOFCODE']/'controls-binding.json').read_bytes()
  assert c['bound'](c['ref'](HERE/'controls-binding.json'))==c['M']['J']['binding'](c['bound'](c['ref'](HERE/'previous-controls-binding.json')))
 return True
