"""Root-only inert deployment plan for the additive E264 incident operator kit."""
import argparse,hashlib,json,os,runpy,stat,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
KIT=Path('/var/lib/jetstreamer/horizon264-114156709-membership-incident-recovery-dec13-v2')
P='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_membership_v2/'
REPO='/home/ubuntu/workspace/jetstreamer'
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+REPO,'-C',REPO,*args],timeout=30)
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def write(path,raw):
 with path.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
def prepare(revision,stage):
 assert os.geteuid()==0 and __debug__ and stage.is_absolute() and stage.resolve()==stage and not stage.exists() and not KIT.exists()
 tip=git('rev-parse','origin/account-updates').decode().strip();git('merge-base','--is-ancestor',revision,tip)
 files={n:git('show',revision+':'+P+n) for n in ('source_gate.py','launch.py','policy.py','finish.py','prepare_verification.py')}
 assert all(raw==git('show',tip+':'+P+n)==(HERE/n).read_bytes() for n,raw in files.items())
 stage.mkdir(mode=0o700)
 members=[]
 for n,raw in files.items():write(stage/n,raw);members.append(dict(name=n,source=str(stage/n),sha256=hashlib.sha256(raw).hexdigest(),mode=0o400))
 plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members)
 raw=encode(plan);write(stage/'deployment-plan.json',raw)
 return dict(plan=dict(path=str(stage/'deployment-plan.json'),sha256=hashlib.sha256(raw).hexdigest()),source_revision=revision,canonical_state_created=False,units_installed=False,production_admitted=False)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--revision',required=True);p.add_argument('--stage',required=True,type=Path);a=p.parse_args()
 print(json.dumps(prepare(a.revision,a.stage),sort_keys=True))
