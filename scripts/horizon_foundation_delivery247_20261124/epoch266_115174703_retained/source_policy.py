"""Recheck compiled sources and every retained public alias for this generation."""
from pathlib import Path
import hashlib,json,re
POLICY_SHA = '6235bed550525065a73bb58b246a6d155bfa91b2d559cbe30117dffc14b3e849'
STATE=Path('/var/lib/jetstreamer/horizon266-115174703-operator-dec13-v2')
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_peer_dispatch_v1/'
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

RUNTIME=Path('/var/lib/jetstreamer/horizon266-115174703-retained-disk-dec13-v1')
ORIGINAL_SEALS={RUNTIME:'7dbedea0c60a169cad739df92ba6d095e8184f5018b2f1949e67d4f0e7895927',RUNTIME/'assets':'98451c98205e8cdf28db0e06ed540ff19c95f59e7aa66a1f1c34e944e64bfc17'}
def deployed(ops):
 seals=[]
 for folder in (*ORIGINAL_SEALS,STATE):
  binding=ops['reference'](folder/'deployment-seal-receipt.json')
  if folder!=STATE:assert binding['sha256']==ORIGINAL_SEALS[folder]
  seal=ops['bound'](binding)
  assert seal['destination']==str(folder) and seal['schema']=='jetstreamer-sealed-deployment-receipt-v1'
  assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
  assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'))
  if folder==STATE:
   assert len(seal['members'])==4
   assert {m['name'] for m in seal['members']}=={'launch.py','source-policy.json','source_policy.py','source_gate.py'}
  for m in seal['members']:
   p=folder/m['name']
   assert p.parent==folder and p.resolve(strict=True)==p
   assert ops['reference'](p)['sha256']==m['sha256']
   st=p.lstat()
   assert st.st_uid==st.st_gid==0 and st.st_nlink==1 and st.st_size==m['bytes']
   assert st.st_mode==0o100000+int(m['mode'],8) and not st.st_mode&0o222
  seals.append(binding)
 return seals

def qualified_controls(ops, release):
 assert release['operator_seals']==deployed(ops)
 assert release['retained266_115174703']['launcher']==ops['reference'](STATE/'launch.py')
 import runpy
 binding=release['qualified_controls']
 body=ops['bound'](binding)
 assert body['schema']=='foundation-266-115174703-joint-qualified-controls-v1'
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
