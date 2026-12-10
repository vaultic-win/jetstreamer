"""Render the exact successful causal namespace into a runtime profile; never admit work."""
from pathlib import Path
import hashlib,json,os
HERE=Path(__file__).resolve().parent
PREP=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-causal-replay-preparation')
STATE=Path('/var/lib/jetstreamer/horizon229-98986209-bank98979572-disk-v1')
REC=Path('/var/lib/jetstreamer/horizon229-98979572-causal-fixture-receipts-dec10-v2')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def encode(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
def ref(path):return dict(path=str(path),sha256=digest(path.read_bytes()))
def main():
 assert os.geteuid()==0 and __debug__
 candidate=PREP/'fixture-qualified-candidate-profile.json'
 assert ref(candidate)['sha256']=='859db2810b6504e7c872564249a4264fea785006cdfd0f0abeec81dd411541f0'
 p=json.loads(candidate.read_bytes());assert p['namespace_qualified'] and not p['production_admitted']
 assert p['fixture_verified_drain']==ref(REC/'verified-drain.json')
 assert p['fixture_verified_drain']['sha256']=='ab5653aff631208b03360340ccc9b3080e57021e31a5884e408026dec0e70c07'
 assert p['fixture_retirement']==ref(REC/'retired.json')
 p['schema']='foundation-epoch229-98986209-standalone-disk-runtime-profile-v1'
 p['ext4_layout_helper']={'path':str(STATE/'assets/disk_layout.py'),'sha256':ref(HERE/'disk_layout.py')['sha256']}
 p['checkpoint_names']=dict(path=p['readonly_bindings'][2]['path'],sha256=p['readonly_bindings'][2]['sha256'])
 p['source_revision']='08d769a2e95d3bb70512f4a449e3ca81cc58c501'
 p['parent_source_revision']='b37faeccad18192ed7627b46937012ad78acf636'
 raw=encode(p);profile=dict(path=str(STATE/'profile.json'),sha256=digest(raw))
 proof=dict(schema='foundation-epoch229-98986209-standalone-disk-preflight-v1',profile=profile,
   exact_disk_namespace_fixture=p['exact_disk_namespace_fixture'],fixture_output=ref(REC/'sealed-result.json'),
   native_mount_and_cli_preflight_passed=True,production_admitted=False,publication_authorized=False,
   restored_bank=p['bootstrap_bank_witness'],bootstrap_custody=p['bootstrap_custody'],continuity=p['continuity'],source_profile=p['standalone_source_profile'])
 out=PREP/'runtime-render';out.mkdir(exist_ok=True)
 for name,data in [('profile.json',raw),('preflight.json',encode(proof))]:
  dest=out/name
  if dest.exists():assert dest.read_bytes()==data
  else:
   with dest.open('xb') as f:f.write(data);f.flush();os.fchmod(f.fileno(),0o444);os.fsync(f.fileno())
 print(json.dumps(dict(profile=profile,preflight=dict(path=str(STATE/'preflight.json'),sha256=digest(encode(proof))),staging=str(out))))
if __name__=='__main__':main()
