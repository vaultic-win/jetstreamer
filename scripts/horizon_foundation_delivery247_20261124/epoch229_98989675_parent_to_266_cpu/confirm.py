"""Require the independent readback scope to have exited before handing the compiler result onward."""
import json
import os
import runpy
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'admission266.py'))
M=A['M']
Q=M['Q']
KIT=M['KIT']

def confirm(sha):
    assert __debug__ and os.geteuid()==0 and HERE==M['CONTROL']
    proof=dict(path=str(KIT/'verified-drain.json'),sha256=sha)
    drain=M['bound'](proof)
    post=M['bound'](drain['postexit_admission'])
    assert drain['independent_verifier']==M['ref'](HERE/'verify-drain.py')
    assert drain['schema']=='foundation-epoch229-retained-98994104-bank98989675-parent-verified-drain-v1'
    assert drain['unit']==M['UNIT'] and drain['source_revision']==M['REV']
    assert drain['publication_authorized'] is drain['replay_admitted'] is False
    assert drain['cgroup_drained'] is drain['mount_drained'] is True
    assert post['actual_launch']==drain['launch']==M['ref'](KIT/'launch.json')
    assert post['scope']==M['VERIFY_SCOPE'] and post['compiler_drained'] is True
    assert post['maximum_seconds']==M['CUSTODY_ALLOWANCE']
    assert post['fit']['cpus']==sorted(M['CPUS']) and post['fit']['siblings']==[64,65,66,67]
    cursor=M['scope_exit'](post['scope'],post['scope_iid'],drain['boot_id'])
    M['success'](drain['unit'],drain['invocation'],drain['pid1_success_cursor'],drain['boot_id'])
    binding=M['read'](HERE/'roster-binding.json')
    assert Q['sealed'](HERE)
    assert M['worker_binding'](binding['worker_drain'])==binding['worker_binding']
    A['confirmed_history'](binding,drain,post)
    assert drain['worker']==binding['worker_binding']['worker'] and drain['worker']==M['bound'](drain['build'])['worker']
    assert M['file'](drain['parent'])==KIT/'output/jetstreamer-node'
    assert drain['parent']==M['bound'](drain['build'])['parent']
    assert runpy.run_path(str(HERE/'custody.py'))['metadata'](M['IMAGE'])==drain['postexit_image_identity']
    return M['save'](KIT/'postexit-confirmed.json',dict(verified_drain=proof,postexit=drain['postexit_admission'],
        readback_pid1_success_cursor=cursor,readback_physically_drained=True,worker=drain['worker'],parent=drain['parent'],
        replay_admitted=False,publication_authorized=False))

if __name__=='__main__':
    assert len(sys.argv)==2
    print(json.dumps(confirm(sys.argv[1])))
