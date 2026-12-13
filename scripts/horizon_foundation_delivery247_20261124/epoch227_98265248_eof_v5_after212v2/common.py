"""Exact EOF-only retry scope; no operational actions at import."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess
HERE=Path(__file__).resolve().parent
SOURCE=Path('scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_eof_v5_after212v2')
BASE=Path('/var/lib/jetstreamer')
NEG=BASE/'horizon227-98265248-retained-workerless-dec13-v4'
CODE=BASE/'horizon227-98265248-retained-worker-eof-tools-dec13-v5-after212v2'
KIT=BASE/'horizon227-98265248-retained-worker-eof-dec13-v5'
RUN=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v5-worker-eof')
UNIT='horizon-qualify-227-98265248-retained-worker-eof-dec13-v5.service'
NEGATIVE=dict(path=str(NEG/'verified-drain.json'),sha256='7955755c6542feb0d2810c8ccc2e368af16351de426824f963c676b8dcd050e0')
NEG_SOURCE=dict(path=str(NEG/'source.json'),sha256='a48350275936703d1eb78432053071b6cac68d9b216f82805fa85dc057419a5e')
PROSPECTIVE=dict(path=str(NEG/'prospective-inputs.json'),sha256='46e9d034e5d0a7306c6ea692fe9c21d051d5c34bfab647de2377c6c3b1bf6da5')
SEAL=dict(path=str(NEG/'deployment-seal-receipt.json'),sha256='ce47cd928f0063f5b9e4d7bcbd3fd5fbea103838746589b88c5c09d9a6ae786f')
FILES=('common.py','selection.py','fixture_eof.py','guard_proof.py','worker_exec_probe.py','mount_namespace.py','host_namespace.py','handoff.py','failure_v4.py','prepare.py','negative-source.json','prospective-inputs.json','borrowed-sources.json')
FILES += ('capacity.py', 'active212.py', 'retry_transition.py', 'retry_source_gate.py', 'retry_dispatch.py', 'retry_account_controller.py', 'retry_account_controller_v1.py', 'joint.py', 'source_gate.py', 'transition.py', 'transition_runner.py', 'dispatch.py', 'pricing.py', 'fit.py', 'account_controller.py', 'incident.py', 'source_proof.py', 'epoch227.py', 'qualified_release.py', 'staged253.py')

def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def pin(p,h):
 assert re.fullmatch('[0-9a-f]{64}',h) and int(h,16)
 return dict(path=str(p),sha256=h)
def ref(p):
 p=Path(p);s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_size<32<<20
 raw=p.read_bytes();after=p.lstat()
 assert all(getattr(s,k)==getattr(after,k) for k in ('st_dev','st_ino','st_uid','st_gid','st_mode','st_nlink','st_size','st_ctime_ns','st_mtime_ns'))
 return pin(p,sha(raw))
def read(r):
 assert ref(r['path'])==r
 return json.loads(Path(r['path']).read_bytes())
def git(root,*args):
 return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(root),'-C',str(root),*args])

def donor():
 original=read(NEG_SOURCE);assert ref(NEG/'deployment-seal-receipt.json')==SEAL
 assert sha((HERE/'negative-source.json').read_bytes())==NEG_SOURCE['sha256']
 assert sha((HERE/'prospective-inputs.json').read_bytes())==PROSPECTIVE['sha256']
 for name,h in original['namespace_source_files']['deployed'].items():assert ref(NEG/name)==pin(NEG/name,h)
 assert original['namespace_source_files']['deployed']==json.loads((HERE/'borrowed-sources.json').read_bytes())
 return original

def old():
 if HERE==CODE:donor();folder=NEG
 else:folder=HERE.parent/'epoch227_98265248_namespace_v4_after212'
 return runpy.run_path(str(folder/'selection.py'))

def failed():return runpy.run_path(str(HERE/'failure_v4.py'))['check'](read)

def publication(expected=None):
 assert HERE==CODE and __debug__
 r=ref(CODE/'source.json');assert expected is None or r['sha256']==expected
 s=read(r);assert s['schema']=='foundation-227-eof-retry-source-v5-after212v2'
 assert s['negative_source']==NEG_SOURCE and s['negative']==NEGATIVE and s['negative_seal']==SEAL
 assert s['failure']==failed() and s['publication_authorized'] is False
 original=donor();assert s['guard_qualification']==original['guard_qualification']
 capacity=runpy.run_path(str(HERE/'capacity.py'))
 assert capacity['binding'](read)==s['controls_binding']
 prior=old();q=prior['root_gate']();revision=s['revision'];tip=q['origin']()
 q['git']('merge-base','--is-ancestor',revision,tip)
 assert set(s['files'])==set(FILES)
 for rev in (revision,tip):q['blobs'](rev,{str(SOURCE/name):h for name,h in s['files'].items()})
 for name,h in s['files'].items():assert ref(CODE/name)==pin(CODE/name,h)
 seal=q['sealed'](CODE)
 return dict(source=r,seal=seal,failure=s['failure'],negative=NEGATIVE),prior
