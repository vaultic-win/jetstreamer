"""Seal a separate artifact-requalification generation; no image or resource sampling."""
import argparse,hashlib,json,os,runpy,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2];C=runpy.run_path(str(HERE/'common.py'))
def main():
 assert __debug__ and os.geteuid()==0
 p=argparse.ArgumentParser();p.add_argument('--native-release',nargs=2,required=True);p.add_argument('--report-completion',nargs=2,required=True);a=p.parse_args()
 git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
 def g(*args):return subprocess.check_output([*git,*args])
 assert not g('status','--porcelain');head=g('rev-parse','HEAD').decode().strip();remote=g('ls-remote','origin','refs/heads/account-updates').decode().split()[0]
 assert remote==g('rev-parse','origin/account-updates').decode().strip();g('merge-base','--is-ancestor',head,'origin/account-updates')
 source_hashes={}
 for x in HERE.iterdir():
  if x.is_file():
   name=str(x.relative_to(REPO));body=x.read_bytes();assert g('show','origin/account-updates:'+name)==body;source_hashes[name]=hashlib.sha256(body).hexdigest()
 release_ref=dict(zip(('path','sha256'),a.native_release));release=C['bound'](release_ref);build=C['bound'](release['build'])
 assert release['roster']==build['artifact']==C['ref'](release['roster']['path']) and build['tests_passed'] is True and build['publication_authorized'] is False
 for name,sha in build['source_hashes'].items():assert hashlib.sha256(g('show','origin/account-updates:'+name)).hexdigest()==sha
 cut_ref=dict(zip(('path','sha256'),a.report_completion));cut=C['bound'](cut_ref);observer=C['bound'](cut['observer'])
 origin=C['load_origin']();assert not C['KIT'].exists();C['KIT'].mkdir(mode=0o755);C['OUT'].mkdir(mode=0o700)
 stage=Path(tempfile.mkdtemp(prefix='metadata-',dir=C['KIT']))
 b=dict(schema='foundation-212-artifact-requalification-binding-v1',source_revision=head,source_hashes=source_hashes,native_release=release_ref,report_completion=cut_ref,next_routine_not_before_utc=observer['cadence']['next_routine_observation_not_before_utc'],maximum_seconds=C['MAXIMUM'],verification_seconds=C['VERIFY_SECONDS'],original_compilation_invocation=C['OLD_IID'],original_refs=origin['refs'],original_controls={n:C['ref'](C['OLD']/n) for n in sorted(C['ORIGINAL_MEMBERS'])},controls={n:dict(path=str(C['CONTROL']/n),sha256=C['ref'](HERE/n)['sha256']) for n in sorted(C['MEMBERS'])},cargo_rerun=False,producer_started=False)
 C['save'](stage/'binding.json',b)
 members=[dict(name=n,source=str(HERE/n),sha256=C['ref'](HERE/n)['sha256'],mode=0o444) for n in sorted(C['MEMBERS'])]
 members.append(dict(name='binding.json',source=str(stage/'binding.json'),sha256=C['ref'](stage/'binding.json')['sha256'],mode=0o444))
 plan=C['save'](stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(C['CONTROL']),members=members))
 sealer=C['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment';sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853';assert C['ref'](sealer)['sha256']==sha
 subprocess.run([str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha],check=True)
 subprocess.run(['/usr/bin/python3','-IB',str(C['CONTROL']/'launch.py'),'check'],check=True)
 print(json.dumps(dict(binding=C['ref'](C['CONTROL']/'binding.json'),seal=C['ref'](C['CONTROL']/'deployment-seal-receipt.json'),image_accessed=False,service_started=False,cargo_rerun=False,launch_command=['sudo','-n','/usr/bin/python3','-IB',str(C['CONTROL']/'launch.py'),'run'],finish_command=['sudo','-n','systemd-run','--scope','--quiet','--unit='+C['VERIFY_SCOPE'],'--property=AllowedCPUs=30-31','--property=MemoryMax=4G','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(C['CONTROL']/'verify-drain.py')])))
if __name__=='__main__':main()
