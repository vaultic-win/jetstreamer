"""Require actual joint v3 build/drain receipts and a matching v1014+ report."""
from pathlib import Path
import runpy,subprocess
HERE=Path(__file__).resolve().parent
PRIVATE='af822499d0b938a3631be6de889aa9202b0f2d95'
RESTORED='e81bf57d79cf37e8c6c09ccb665a11be9e243d41'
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
 q=paired()
 relative='scripts/horizon_foundation_delivery247_20261124/joint_264_229_v1012/joint_pair.py'
 assert q['digest']((HERE/'paired_joint.py').read_bytes())=='a186ff447aeeac9480afbc02b65efa934692a12dfd4af2566d8585f62798601f'
 q['blobs'](tip,{relative:'a186ff447aeeac9480afbc02b65efa934692a12dfd4af2566d8585f62798601f'})
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 result=q['controls'](references,tip,bound,ref,success,boot)
 assert bound(references['native'])['source_revision']==PRIVATE
 assert result['release']==references['release']
 deadline=q['report'](report,references,bound)
 return dict(result,report=report,deadline=deadline)
def check_fit(census,fit,report,bound,cpus,ram,disk):
 return paired()['check_fit'](census,fit,report,bound,cpus,ram,disk)
