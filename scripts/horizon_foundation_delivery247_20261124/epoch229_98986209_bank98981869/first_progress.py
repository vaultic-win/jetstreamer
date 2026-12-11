from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
root = Path('/var/lib/jetstreamer/horizon229-98986209-bank98981869-disk-v1')
launch_path=root/'cadence-registration.json'
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
launch_digest=sys.argv[1]
assert re.fullmatch('[0-9a-f]{64}',launch_digest)
assert digest(launch_path)==launch_digest
launch=json.loads(launch_path.read_bytes()); inv=launch['invocation_id']
assert (launch['bootstrap_slot'],launch['first_replay_slot'],launch['target_slot'])==(98978468,98978469,98986209)
guard=Path(launch['active_guard']['path']);assert digest(guard)==launch['active_guard']['sha256']
origin=int(json.loads(guard.read_bytes())['recorded_unix_seconds'])
assert launch['profile']=={'path':str(root/'profile.json'),'sha256':'4485f707f9bf77e84314959f8436dba6c3885d18afc01842d7e8367c9318bdcf'}
query=['journalctl','-b','--follow','--no-tail','--no-pager','--since=@'+str(origin-1),'--output=json',f'_SYSTEMD_INVOCATION_ID={inv}','_SYSTEMD_UNIT='+launch['unit'],'_EXE='+launch['node_path'],'_PID='+str(launch['main_pid']),'_UID=1000','--grep=progress slot|block slot']
clock='__REALTIME_TIMESTAMP'
matcher=re.compile(r'\b(?:progress slot|block slot) (\d+)')
proc=subprocess.Popen(query, stdout=subprocess.PIPE)
previous=None
try:
    for line in proc.stdout:
        j=json.loads(line)
        found=matcher.search(j['MESSAGE'])
        if not found or not launch['first_replay_slot']<=int(found[1])<=launch['target_slot']:
            continue
        if j['_SYSTEMD_INVOCATION_ID']!=inv or j['_SYSTEMD_UNIT']!=launch['unit']: continue
        event_seconds=int(j[clock])//1_000_000
        guard=Path(launch['active_guard']['path'])
        valid=json.loads(guard.read_bytes())
        assert digest(guard)==launch['active_guard']['sha256']
        assert valid['producer_invocation_id']==inv and valid['producer_stop_enabled'] and valid['trip_reason'] is None
        assert valid['workers'] and valid['recorded_unix_seconds']<=event_seconds
        current={'slot':int(found[1]), 'message':j['MESSAGE'], 'cursor':j['__CURSOR'], 'realtime_usec':int(j[clock])}
        if previous is None:
            previous=current
            continue
        if current['slot']<=previous['slot']:
            continue
        samples=[]
        for f in (root/'guard-receipts').glob('sample-*.json'):
            sample=json.loads(f.read_bytes())
            if sample['producer_invocation_id']==inv and sample['workers'] and sample['recorded_unix_seconds']<=event_seconds:
                samples.append((sample['recorded_unix_seconds'],f,sample))
        _, active_path, active_sample=max(samples,key=lambda row:row[0])
        assert active_sample['producer_stop_enabled'] and active_sample['trip_reason'] is None
        assert active_sample['plan_sha256']==launch['guard_plan']['sha256'] and not active_sample['root_physical_observation']['exceeds_budget']
        assert event_seconds-active_sample['recorded_unix_seconds']<=18 and active_sample['producer']['pid']==launch['main_pid']
        target=root/'first-protected-progress.json'
        receipt={'unit':launch['unit'],'invocation_id':inv,'boot_id':j['_BOOT_ID'],'launch':{'path':str(launch_path),'sha256':launch_digest},
                 'first_live_guard':launch['active_guard'],'slot':int(found[1]),'target_slot':launch['target_slot'],
                 'journal_realtime_us':int(j[clock]),'message':j['MESSAGE'],'cursor':j['__CURSOR'],'publication_authorized':False}
        receipt.update(first_progress=previous,second_progress=current,active_guard={'path':str(active_path),'sha256':digest(active_path)})
        with target.open('xb') as f:
            raw=(json.dumps(receipt,indent=2,sort_keys=True)+'\n').encode()
            f.write(raw);f.flush();os.fchmod(f.fileno(),0o400);os.fsync(f.fileno())
        d=os.open(root,os.O_DIRECTORY);os.fsync(d);os.close(d)
        print(json.dumps({'path':str(target),'sha256':digest(target),'slot':int(found[1])}),flush=True)
        break
    else: raise RuntimeError('journal closed before first replay movement')
finally:
    proc.terminate()
    proc.wait(5)
