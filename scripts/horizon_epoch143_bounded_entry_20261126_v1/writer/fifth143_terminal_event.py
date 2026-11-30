"""Record the outcome PID1 delivers to the private fifth epoch 143 interval's completion handler."""

import json
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

BASE=Path('/var/lib/jetstreamer/horizon_runtime_data/epoch143-fifth-hourly-20261129-v1')
OUTPUT=BASE/'terminal-capture-v1'
PACKAGE=BASE/'terminal-hooks-v1'
UNIT='horizon-qualify-143-fifth-hourly-20261129-v1.service'
IID='f88b3f1e2b1c48aeb4bc9e290f3fec60'
SUCCESS='7ad2d189f7e94e70a38c781354912448'
FAILURE='d9b373ed55a64feb8242e02dbe79a49c'


def need(ok,why):
    if not ok:
        raise ValueError(why)


def ref(path):
    path=Path(path)
    s=path.lstat()
    need(path.resolve()==path and stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222,
         'unsealed closure input '+str(path))
    return dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def read(pin):
    path=Path(pin['path'])
    need(ref(path)==pin,'different closure input '+str(path))
    return json.loads(path.read_bytes())


def save(path,document):
    raw=(json.dumps(document,sort_keys=True,indent=2)+'\n').encode()
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.event-',delete=False) as f:
        os.fchmod(f.fileno(),0o400)
        f.write(raw);f.flush();os.fsync(f.fileno())
    try:
        try:os.link(f.name,path)
        except FileExistsError:need(path.read_bytes()==raw,'different retained terminal event')
        fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:os.unlink(f.name)
    return ref(path)


def capture(mode):
    need(mode in ('success','failure') and os.geteuid()==0 and __debug__,'expected PID1 success/failure handler')
    scope=read(ref(PACKAGE/'SCOPE.json'))
    proof=ref(PACKAGE/'deployment-seal-receipt.json')
    seal=read(proof)
    for member in seal['members']:
        need(ref(PACKAGE/member['name'])['sha256']==member['sha256'],'unbound closure operator')
    actor=read(scope['bindings']['actor'])
    progress=read(scope['bindings']['progress'])
    fields=('MONITOR_UNIT','MONITOR_INVOCATION_ID','MONITOR_SERVICE_RESULT','MONITOR_EXIT_CODE','MONITOR_EXIT_STATUS')
    terminal={k:os.environ.get(k) for k in fields}
    observer=os.environ['INVOCATION_ID']
    need(re.fullmatch('[0-9a-f]{32}',observer) and observer!=IID and Path('/proc/self/cgroup').read_text().strip()==
         '0::/system.slice/'+scope['handlers'][mode] and (terminal['MONITOR_UNIT'],terminal['MONITOR_INVOCATION_ID'])==(UNIT,IID)
         and (terminal['MONITOR_SERVICE_RESULT']=='success')==(mode=='success')
         and terminal['MONITOR_SERVICE_RESULT'] and scope['unit']==actor['unit']==UNIT
         and actor['producer_invocation_id']==progress['producer_invocation_id']==IID
         and actor['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
         and progress['transactions']>0,'different PID1 outcome, handler, boot or invocation')
    if mode=='success':
        need((terminal['MONITOR_EXIT_CODE'],terminal['MONITOR_EXIT_STATUS'])==('exited','0'),'unexpected successful exit')
    # The manager's MONITOR_* environment is delivered from the triggering job.
    # Save that outcome even if journald has yet to expose the supplementary cursor.
    native=dict(schema='horizon-143-fifth-hourly-manager-exit-v1',producer=scope['bindings']['actor'],
                progress=scope['bindings']['progress'],operator=proof,monitor=terminal,handler=scope['handlers'][mode],
                handler_invocation=observer,boot=actor['boot_id'],archive_publication_authorized=False)
    primary=save(OUTPUT/'PID1_EXIT.json',native)
    command=['/usr/bin/journalctl','-q','-b','--no-pager','-n','2','-o','json','_PID=1','UNIT='+UNIT,'INVOCATION_ID='+IID,
             'MESSAGE_ID='+(SUCCESS if mode=='success' else FAILURE)]
    out=subprocess.run(command,text=True,capture_output=True,timeout=8)
    if out.returncode==0 and out.stdout.strip():
        rows=[json.loads(line) for line in out.stdout.splitlines()]
        need(all(r['_PID']=='1' and r['UNIT']==UNIT and r['INVOCATION_ID']==IID and
                 r['_BOOT_ID']==actor['boot_id'].replace('-','') and (mode=='success' or r.get('UNIT_RESULT')==terminal['MONITOR_SERVICE_RESULT']) for r in rows),'unexpected manager journal identity')
        save(OUTPUT/'PID1_JOURNAL.json',dict(exit=primary,events=rows))
    return primary


if __name__=='__main__':
    need(len(sys.argv)==2,'requires exactly one outcome')
    print(json.dumps(capture(sys.argv[1])),flush=True)
