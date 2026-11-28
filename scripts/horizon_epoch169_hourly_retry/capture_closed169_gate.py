"""Record the exact closed-before-release epoch 169 without reading a nonexistent archive."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import closed169_gate as c
from checkpoint169_retry_registration import INTERFACE,read
from checkpoint169_registration import shared,frozen
from following_prepare import save


def capture():
    info=read(INTERFACE)
    api=runpy.run_path(info['reader']['path'])
    l=api['api']()
    held=read(c.HELD)
    end=api['native_end'](l,held)
    result=c.validate(read,c.IID,c.UNIT,c.HELD,c.LEASE,c.ENROLL,end)
    guards=[]
    for path in sorted(l.GUARDS.glob('sample-*.json'),key=lambda p:p.stat().st_mtime_ns):
        sample,r=l.pinned(path)
        c.need(sample['producer_invocation_id']==sample['producer']['invocation_id']==c.IID and sample['producer']['pid']==held['producer_pid']
               and sample['plan_sha256']==c.PLAN['sha256'] and sample['guard_sha256']==info['guard']['sha256'] and sample['producer_stop_enabled']
               and not any(sample[k] for k in ('workers','trip_reason','worker_observation_error','root_physical_observation_error')),
               'different 169 guard or an initialized worker')
        guards.append(r)
    c.need(len(guards)==4 and guards[0]==held['first_guard'],'incomplete guard evidence')
    units={}
    for unit in (l.UNIT,l.TIMER,l.TIMER.replace('.timer','.service')):
        st=l.manager(unit)
        c.need(st['ActiveState'] in ('inactive','failed') and not st['Job'] and not st.get('ControlGroup') and st.get('MainPID','0')==st.get('ControlPID','0')=='0',
               '169 guard or producer still occupied')
        units[unit]=st
    c.need(not l.CGROUP.exists() and not subprocess.check_output(['/usr/sbin/losetup','-j',str(c.IMAGE)]).strip(),'the image still has a consumer')
    scan=subprocess.run(['/usr/sbin/debugfs','-R','ls -p /ledger',str(c.IMAGE)],check=True,capture_output=True,text=True)
    names={line.split('/')[5] for line in scan.stdout.splitlines() if line}
    c.need(names=={'.','..','genesis.tar.bz2','compact-indexes'},'unexpected retained ledger output')
    result.update(guards=guards,pid1=end,units=units,ledger_members=sorted(names),reader=info['reader'],
                  guard=info['guard'],private_checkpoint_matched=False,canonical_writes=False)
    path=c.ROOT/'UNRELEASED_GUARD_CLOSURE.json'
    if path.exists():
        pin=frozen(path);c.need(read(pin)==result,'closure changed');return pin
    return save(path,result)


if __name__=='__main__':
    os.umask(0o077)
    with shared.LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        print(json.dumps(capture()))
