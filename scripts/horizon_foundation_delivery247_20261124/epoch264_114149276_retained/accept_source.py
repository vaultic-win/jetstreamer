"""Root-controlled exact offline actor qualification; never start recovery or repeat PoH."""
from pathlib import Path
import hashlib,json,os,runpy,subprocess,time
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon264-114149276-retained-source-build-dec12-v1'
W=Path('/home/ubuntu/.jetstreamer-private/foundation264-retained114149276-source-dec12')
UNIT='qa-foundation-264-114149276-retained-source-build-dec12-v1.service'
REV='efdf9991541fae27b44fe3c1b4fb2e5921cfe9c9'
PLAN='ACTUAL_DEPLOYMENT_PLAN_SHA256'
COMMON=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
def main():
 assert os.geteuid()==0 and __debug__
 assert hashlib.sha256(COMMON.read_bytes()).hexdigest()==COMMON_SHA
 h=runpy.run_path(str(COMMON));ref,bound,save=h['reference'],h['bound'],h['publish']
 git=['git','-c','safe.directory='+str(W),'-C',str(W)]
 assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==REV and not subprocess.check_output([*git,'status','--porcelain'])
 assert bound(ref(KIT/'deployment-seal-receipt.json'))['plan_sha256']==PLAN
 manifest=bound(ref(KIT/'sources.json'));tip=subprocess.check_output([*git,'rev-parse','origin/account-updates'],text=True).strip()
 remote=subprocess.check_output(['sudo','-n','-u','ubuntu','--preserve-env=SSH_AUTH_SOCK',*git,'ls-remote','origin','refs/heads/account-updates'],text=True).split()[0]
 assert tip==remote,'Refresh/verify the shared remote before admission'
 subprocess.run([*git,'merge-base','--is-ancestor',REV,tip],check=True)
 for p,d in manifest['source_hashes'].items():
  assert hashlib.sha256(subprocess.check_output([*git,'show',tip+':'+p])).hexdigest()==d
  assert hashlib.sha256((W/p).read_bytes()).hexdigest()==d
 publication=dict(schema='foundation-264-retained-source-publication-v1',published_revision=tip,build_checkout_revision=REV,source_hashes=manifest['source_hashes'],remote_branch='refs/heads/account-updates',source_bytes_published=True)
 existing=KIT/'published-source.json'
 if existing.exists():
  prior=bound(ref(existing))
  assert all(prior[k]==v for k,v in publication.items() if k!='published_revision') and prior['source_bytes_published']
  subprocess.run([*git,'merge-base','--is-ancestor',prior['published_revision'],tip],check=True)
 else:
  save(existing,publication)
 subprocess.run(['/usr/bin/python3','-IB',str(KIT/'admit.py')],check=True)
 lref=ref(KIT/'launch.json');l=bound(lref);iid=l['owner']['InvocationID'];deadline=time.monotonic()+135
 while h['props'](UNIT,'ActiveState')['ActiveState'] in ('active','activating','deactivating'):
  assert time.monotonic()<deadline;time.sleep(2)
 h['drained'](UNIT);cursor=h['clean_success'](UNIT,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
 bref=ref(KIT/'output/build.json');b=bound(bref)
 assert b['admission']==l['admission'] and b['invocation_id']==iid and b['tests_passed'] and not b['publication_authorized']
 assert b['normal_test_count']==6 and b['actual_source_validation_succeeded'] is True
 assert b['proposal']==ref(b['proposal']['path'])
 checker=runpy.run_path(str(KIT/'build.py'))
 assert checker['validate_outputs'](manifest,b['actual_source_validation_output'],True)==b['proposal']
 assert b['schema']=='foundation-264-114149276-retained-source-build-v1'
 assert b['source_revision']==bound(ref(KIT/'published-source.json'))['published_revision'] and b['build_checkout_revision']==REV
 assert b['commands']==manifest['commands'] and len(b['commands'])==len(b['command_results'])==4
 for cmd,result in zip(b['commands'],b['command_results']):
  assert result['phase']==cmd['phase'] and result['argv']==cmd['argv'] and result['exit_code']==0
 assert b['command_results'][1]['stdout']==b['test_output'] and b['command_results'][3]['stdout']==b['actual_source_validation_output']
 checker['validate_tests'](b['test_output'])
 assert set(b['depfiles'])=={'source.d','source-tests.d'}
 for name,depfile in b['depfiles'].items():
  assert depfile['file']==ref(KIT/'output'/name) and depfile['source_hashes']==manifest['source_hashes']
 assert b['rustc']==manifest['rustc'] and b['dependencies']==manifest['dependencies']
 candidate=bound(b['proposal']);assert candidate['schema']=='foundation-264-114149276-retained-source-candidate-v1' and candidate['publication_authorized'] is False
 assert b['artifact']==ref(b['artifact']['path']) and b['source_hashes']==manifest['source_hashes']
 assert not b['archive_payload_scanned'] and not b['full_poh_repeated']
 accept=save(KIT/'accepted-build.json',b|dict(build=bref,launch=lref,pid1_success=cursor,cgroup_drained=True))
 print(json.dumps(dict(acceptance=accept,artifact=b['artifact'],actual_six_tests_passed=True,source_proposal=b['proposal'],recovery_started=False,full_poh_repeated=False,successor_runtime_still_unqualified=True)),flush=True)
if __name__=='__main__':main()
