"""Prepare the fleet prerequisite only after root supplies a real new native acceptance."""
import argparse,hashlib,json,os
from pathlib import Path
HERE=Path(__file__).resolve().parent;V=Path('/var/lib/jetstreamer');UNION='horizon266-115161723-controls-cpuquote-v1004-dec12-v2'
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def bound(r):
 p=Path(r['path']);m=p.lstat();assert p.resolve()==p and m.st_uid==0 and not m.st_mode&0o222 and m.st_size<32<<20 and ref(p)==r;return json.loads(p.read_bytes())
def main():
 cli=argparse.ArgumentParser();cli.add_argument('release_sha');cli.add_argument('build_revision');cli.add_argument('output',type=Path);a=cli.parse_args()
 contract=json.loads((HERE/'donor-contract.json').read_bytes());old=bound(contract['registry']);rr=dict(path=str(V/(UNION+'-native')/'native-roster-release.json'),sha256=a.release_sha);r=bound(rr);b=bound(r['build']);dref=ref(V/(UNION+'-native')/'verified-drain.json');d=bound(dref)
 assert r['source_revision']==b['source_revision']==a.build_revision and r['roster']==b['artifact'] and b['tests_passed'] is True and b['publication_authorized'] is False
 assert d['physically_drained'] is True and d['invocation_id']==b['invocation_id'] and d['pid1_success']==b['pid1_success'] and d['build']==b['native_build'] and d['launch']==b['launch']
 selectors=sorted(set(old['selectors'])|set(json.loads((HERE/'new-selectors.json').read_bytes())))
 for name in selectors:
  out=b['additional_exact_tests'][name];assert out.splitlines().count('test '+name+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in out
 result=dict(old,native_release=rr,native_acceptance=r['build'],native_launch=b['launch'],native_source_revision=a.build_revision,source_revision=a.build_revision,compiled_input_count=len(b['source_hashes']),selectors=selectors,fleet_test_execution_claimed=False)
 assert not a.output.exists()
 with a.output.open('xb') as f:os.fchmod(f.fileno(),0o600);f.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
 print(json.dumps(ref(a.output)))
if __name__=='__main__':main()
