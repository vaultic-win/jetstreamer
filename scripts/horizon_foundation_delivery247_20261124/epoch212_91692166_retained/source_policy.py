"""Recheck compiled sources and every retained public alias for this generation."""
from pathlib import Path
import hashlib,json,re
POLICY_SHA = 'ecdc2d4ff20c44eac626987fd7f99965402ab666c1bc4d65ab96494789f13e78'
STATE=Path('/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v1')
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_after212_dispatch_v1/'
def check_sources(git,build,tip):
 raw=(STATE/'source-policy.json').read_bytes()
 assert hashlib.sha256(raw).hexdigest()==POLICY_SHA
 policy=json.loads(raw);revision=build['source_revision'];refs=build['source_hashes']
 assert re.fullmatch('[a-f0-9]{40}',revision) and refs
 git('merge-base','--is-ancestor',revision,tip)
 def digest(rev,name):return hashlib.sha256(git('show',rev+':'+name)).hexdigest()
 for name,expected in refs.items():
  assert digest(revision,name)==expected,name
  row=policy['paths'].get(name)
  if row:
   assert row['compiled_sha256']==expected,name
   name=row['compiled_copy']
  assert digest(tip,name)==expected,name
 for name,expected in policy['retained'].items():assert digest(tip,name)==expected,name

def qualified_controls(ops, release):
 import runpy
 binding=release['qualified_controls']
 body=ops['bound'](binding)
 assert body['schema']=='foundation-212-91692166-joint-qualified-controls-v1'
 assert body['publication_authorized'] is body['admission_issued'] is False
 gate=release['controls_source_gate']; path=Path(gate['path'])
 assert path==STATE/'source_gate.py' and ops['reference'](path)==gate
 revision=release['operator_revision'];tip=ops['git']('rev-parse','origin/account-updates').decode().strip()
 ops['git']('merge-base','--is-ancestor',revision,tip)
 for rev in (revision,tip):
  assert hashlib.sha256(ops['git']('show',rev+':'+PACKAGE+'source_gate.py')).hexdigest()==gate['sha256']
 result=runpy.run_path(str(path))['validate_controls'](body['scope_bindings'],ops['bound'],ops['git'],tip)
 assert body['private']==result['builds']['native']['source_revision']
 for kind,key in [('native','roster'),('collector','collector'),('fleet','fleet')]:
  assert release['native_builds'][key]==body['scope_bindings'][kind]
  assert ops['bound'](release['native_builds'][key])==result['builds'][kind]
 assert release['roster']==result['builds']['native']['artifact']
 assert release['fleet']==result['builds']['fleet']['artifact']
 return result
