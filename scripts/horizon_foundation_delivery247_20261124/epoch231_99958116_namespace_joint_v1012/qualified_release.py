"""Require actual joint v2 build/drain receipts and a matching v1013+ report."""
from pathlib import Path
import runpy,subprocess
HERE=Path(__file__).resolve().parent
PRIVATE='a60b311d50bbb26d0991644f135c9c4ddac9983e'
RESTORED='ed6a9a70e39263b6b86841fffd5c66191a0da3e6'
KEYS=('native','collector','fleet','release','native_drain','collector_drain','fleet_drain')
def paired():return runpy.run_path(str(HERE/'paired_joint.py'))
def arguments(*digests):
 assert len(digests)==7
 return paired()['arguments'](*digests)
def validate(references,report,tree,bound,ref,success):
 assert references==arguments(*[references[k]['sha256'] for k in KEYS])
 tree=Path(tree)
 command=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
 tip=subprocess.check_output([*command,'rev-parse','origin/account-updates'],text=True).strip()
 subprocess.run([*command,'merge-base','--is-ancestor',RESTORED,tip],check=True)
 q=paired();boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 result=q['controls'](references,tip,bound,ref,success,boot)
 assert bound(references['native'])['source_revision']==PRIVATE
 assert result['release']==references['release']
 deadline=q['report'](report,references,bound)
 return dict(result,report=report,deadline=deadline)
def check_fit(census,fit,report,bound,cpus,ram,disk):
 return paired()['check_fit'](census,fit,report,bound,cpus,ram,disk)
