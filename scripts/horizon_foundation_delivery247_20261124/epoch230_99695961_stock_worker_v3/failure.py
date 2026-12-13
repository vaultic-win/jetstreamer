"""Read only the five named failed attempt files and the root's immutable drain."""
from pathlib import Path
import hashlib

if not __debug__:raise RuntimeError('Assertions required')
STATE=Path('/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1062-dec13-v1/worker')
DRAIN=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/230-99695961-stock-worker-failed-v1064-dec13-v1.json')
UNIT='qa-foundation-230-99695961-stock-worker-v1062-dec13-v1-worker.service'
IID='b8930cf13aa84ee78800e295a8a67295'
PID=4054825
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
REFS={k:dict(path=str(p),sha256=h) for k,p,h in (
 ('failure',STATE/'failure.json','052fc4503bf8188e314d67f83fd17bc7547bf8a2bcef7d418e44a8a7181ab961'),
 ('stderr',STATE/'failed-stderr.log','78dbfa83ef2d2af9fa39391adb4ada1c322fc5cef3b4d60cfa7f9a342d01a406'),
 ('stdout',STATE/'failed-stdout.log','e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'),
 ('admission',STATE/'admission.json','0047b9e3f0b51f07f9a6e01323bd14ed836726c9b2d2f6816db212716a8670b5'),
 ('start',STATE/'start.json','8626665f0bf2206e1ffa5dbae0d5a0d77b71da7dca107b8b122d04974380628b'),
 ('drain',DRAIN,'8d0224e4bbc171e9eaef94ac7757bb076399f86c425859b0d51cfc872b58c8f6'))}
CLOCK='a1854ec59eb8ff79791f961b393dbe6cd5a0b3ea270884770fa8fa884da1caee'
SEAL='0cca7f29a37c62d9b7a35e96be6a16cb47543079e5bcb502be020e3841ed2373'
ORIGIN='43bce4c634af1a69c2234d1a6abb9e1509511f68'


def documents(I):
    rows={}
    for k,r in REFS.items():
        path=Path(r['path'])
        s=I['identity'](path)
        assert (s['uid'],s['gid'],s['mode'])==((0,1000,0o440) if k in ('admission','start') else (0,0,0o400))
        assert s['size']<=32768
        if k in ('stderr','stdout'):
            data=path.read_bytes()
            assert hashlib.sha256(data).hexdigest()==r['sha256']
            rows[k]=data.decode()
        else:rows[k]=I['read'](r)
        assert I['identity'](path)==s
    return rows


def check(rows):
    d,a,s,f=(rows[k] for k in ('drain','admission','start','failure'))
    assert all(d[k]==v for k,v in REFS.items() if k!='drain')
    assert d['schema']=='foundation-230-99695961-stock-worker-failed-drain-v1'
    assert d['unit']==a['unit']==s['unit']==f['unit']==UNIT
    assert d['invocation_id']==s['owner']['InvocationID']==IID and s['owner']['MainPID']==str(PID)
    assert d['boot_id'].replace('-','')==a['boot']==BOOT
    assert d['accepted'] is d['production_replay'] is d['qualification'] is False
    assert d['physically_drained'] is True and d['exit_code']==f['exit']==1
    assert f['admission']==s['admission']==REFS['admission']
    assert f['stderr']==REFS['stderr'] and f['stdout']==REFS['stdout']
    assert not rows['stdout'] and s['runtime_max_usec']==1200000000
    assert a['clock']['source']==ORIGIN and a['clock']['seal']['sha256']==SEAL and a['clock']['clock']['sha256']==CLOCK
    assert a['source_revision']=='36073ba2491a2c64700d593f46730076afcd2b68'
    assert a['report']['completion']['sha256']=='928316cc54bf2169d56e83409ccb7d43195535f69392bf9d1c59fe10f0407136'
    assert len(d['checks'])==2 and d['checks'][0]['checked']<d['checks'][1]['checked']<=d['observed_at']
    for c in d['checks']:
        assert c['namespace']==s['private_namespace'] and c['missing_pid']==PID and c['cgroup_absent'] is True
        assert c['scan']==dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])
        m=c['properties']
        assert m['InvocationID']==IID and m['ActiveState']=='failed' and m['Result']=='exit-code'
        assert m['MainPID']==m['ControlPID']==m['NRestarts']=='0' and m['Job']==m['ControlGroup']==''
    x,=[v for v in d['pid1'] if v.get('EXIT_STATUS')=='1']
    assert x['UNIT']==UNIT and x['INVOCATION_ID']==IID and x['_PID']=='1' and x['_UID']=='0' and x['_BOOT_ID']==BOOT
    assert x['EXIT_CODE']=='exited' and x['__CURSOR']
    assert s['authorized']<int(x['__REALTIME_TIMESTAMP'])/1e6<d['checks'][0]['checked']
    for msg in ('unchanged_executable_is_a_physical_write_under_stock_policy ... FAILED',
          'epoch230_observe.rs:26:36','No such file or directory','4 passed; 1 failed; 0 ignored',
          'RuntimeError: Cargo failed at command 14: 101'):
        assert msg in rows['stderr']
    return dict(unit=UNIT,iid=IID,boot=BOOT,refs=REFS,exit=1,physical_drain=True,accepted=False,
                elapsed_usec=int(x['__REALTIME_TIMESTAMP'])-round(s['authorized']*1e6))


def closed(I):
    assert I['closed'](UNIT)
    v=I['props'](UNIT,['InvocationID','ActiveState'])
    assert v==dict(InvocationID=IID,ActiveState='failed')
    assert not any((STATE/name).exists() for name in ('accepted.json','retained','exit.json','candidate.bin'))
    return check(documents(I))
