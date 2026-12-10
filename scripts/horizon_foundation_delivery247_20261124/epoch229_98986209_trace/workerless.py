import json,os,runpy,subprocess,sys
from pathlib import Path
S=Path('/var/lib/jetstreamer/horizon229-98986209-trace-preparation-v1')
scope=json.loads((S/'fixture-plan.json').read_bytes())
def stamp(p):
    st=p.lstat()
    return dict(device=st.st_dev,inode=st.st_ino,size=st.st_size,ctime_ns=st.st_ctime_ns,mtime_ns=st.st_mtime_ns)
assert scope['environment']['JETSTREAMER_HISTORICAL_TRACE']=='1'
assert os.geteuid()==1000 and os.sched_getaffinity(0)=={20}
root=Path(scope['root'])
layout=runpy.run_path(scope['layout']['path'])
mounts=layout['mounts'](Path('/proc/self'))
work=layout['covering'](mounts,root)
assert work['fstype']=='ext4' and 'rw' in work['mode']
assert layout['covering'](mounts,root/'scratch')==work
actual=[]
for binding in scope['bindings']:
    dest=Path(binding['destination'])
    meta=stamp(dest)
    assert not dest.stat().st_mode & 0o222
    assert all(meta[k]==binding[k] for k in meta)
    assert 'ro' in mounts[dest]['mode'] and 'rw' not in mounts[dest]['mode']
    actual.append(meta)
absent=Path(scope['environment']['JETSTREAMER_HISTORICAL_WORKER_V1_6_20'])
assert not absent.exists()
child=subprocess.run(scope['argv'],env=os.environ|scope['environment'],text=True,capture_output=True,timeout=25)
log=child.stdout+'\n'+child.stderr
print(json.dumps({'schema':'foundation-epoch229-98986209-workerless-mount-observation-v1',
    'invocation_id':os.environ['INVOCATION_ID'],'bindings':actual,'exit':child.returncode,'log':log,
    'scratch_fstype':work['fstype'],'worker_intentionally_absent':str(absent),'publication_authorized':False}),flush=True)
assert child.returncode!=0 and str(absent) in log and not list((root/'output').iterdir()),log
assert '98978468' in log and '98986209' in log,log
