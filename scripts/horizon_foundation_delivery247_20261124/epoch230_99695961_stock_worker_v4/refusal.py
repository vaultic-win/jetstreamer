"""Exact V3 refusal and original V2 predecessor. This module never resets a unit."""
from pathlib import Path
import hashlib
import os
import runpy

if not __debug__:raise RuntimeError('Assertions required')
K=Path('/var/lib/jetstreamer/horizon230-99695961-stock-worker-v1065-dec13-v3')
STATE=K/'worker'
CONTROL=K/'controls'
D=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
UNIT='qa-foundation-230-99695961-stock-worker-v1065-dec13-v3-worker.service'
IID='64ad9feac9bb43a498f7efd4675ba404'
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
REV='8da0a48b706a46019bb39113c2fbfff18fb8b4b4'
HOST=dict(device=66305,inode=542357)
def pin(p,h):return dict(path=str(p),sha256=h)
BIND=pin(CONTROL/'binding.json','c44144f9acda136a3c1ff5c7e1063aac1a8f003213c21cc3a8ce39b92bc266f8')
SEAL=pin(CONTROL/'deployment-seal-receipt.json','cdac6892bfbf18045143e5387d8d2ca21fb740aaefbd4b8ba34c29068de1c42d')
REVIEW=pin(D/'close-230-stock-worker-inert-v1066-dec13.py','304060b679d5ae05014f33dc603c5ebf92a7194b00f3e307284781badec85cd9')
DRAIN=pin(D/'230-99695961-stock-worker-inert-failed-v1066-dec13-v3.json','d9ac076b7efbf906ad11e546c0efbf472b87af266e136c4b8965081f780a7020')
V2_DRAIN='8d0224e4bbc171e9eaef94ac7757bb076399f86c425859b0d51cfc872b58c8f6'
RECORDS={p:pin(STATE/p,h) for p,h in [
 ('admission.json','17421b1e71f66f4c4692cbe2a4a018218bfb27dfc9a2e6d146ff1f9a16e48083'),
 ('startup-failure.json','4886fe6e9613a587f5a2fe3e7a97d87104070fd41bf2083be98c6c82ed5f8235'),
 ('failed-stderr.log','867d3dd6f936f0b55aea57199189818a4cbc926cce853422615d089284fe79b8'),
 ('failed-stdout.log',hashlib.sha256(b'').hexdigest())]}
EVENTS=['7d4958e842da4a758f6c1cdc7b36dcc5','39f53479d3a045ac8e11786248231fbf',
        '98e322203f7a4ed290d09fe03c09fe15','d9b373ed55a64feb8242e02dbe79a49c']
FAILED=dict(Id=UNIT,LoadState='loaded',ActiveState='failed',SubState='failed',Result='exit-code',
   InvocationID=IID,MainPID='0',ControlPID='0',NRestarts='0',ControlGroup='',Job='',ExecMainPID='644594',
   ExecMainCode='1',ExecMainStatus='1',ExecMainStartTimestampMonotonic='336545259657',ExecMainExitTimestampMonotonic='336605504491')
FILES={'admit.py':'989391c5a74401b4f10b57501f648be1fabefa1b548cb0f6571fbe109673d24c',
 'build.py':'4bcb85f1d8665d3237de971eb864ae29189c6bd82e4ab040f105ae34040f62a1',
 'contract.py':'765a295fdb9a935afbb98b9079cbe19fabd1999e3a542bf049d9301af15eb52f',
 'failure.py':'1bf461bbd90527ebcfdf5f4d1f2ee231540e955ad4b5e7737bb435c6e4d03746',
 'trace.py':'5bdf39dfdcb256538353835f277df788e7bc921f076df3146ceb13b0bbac5b7a'}


def evidence(io):
    refs=dict(d=DRAIN,b=BIND,s=SEAL,a=RECORDS['admission.json'],f=RECORDS['startup-failure.json'])
    def prior(r):
        t=io['identity'](r['path'])
        group,mode=((1000,0o440) if r==refs['a'] else (0,0o444) if r in (SEAL,BIND) else (0,0o400))
        assert (t['uid'],t['gid'],t['mode'])==(0,group,mode) and t['size']<=262144
        assert io['ref'](r['path'])==r
        return t
    for r in [*refs.values(),RECORDS['failed-stderr.log'],REVIEW]:prior(r)
    text=Path(RECORDS['failed-stderr.log']['path']).read_text()
    prior(RECORDS['failed-stderr.log'])
    return dict(stderr=text,**{k:io['read'](r) for k,r in refs.items()})


def check(d,b,s,a,f,stderr):
    assert d['schema']=='foundation-230-stock-worker-v3-inert-failure-v1'
    assert d['unit']==a['unit']==f['unit']==UNIT and a['boot']==d['boot']==BOOT and d['invocation_id']==IID
    assert d['original_exit']==f['exit']==1 and d['closed']==FAILED and d['operator']==REVIEW
    assert d['physically_drained'] is d['no_automatic_retry'] is True
    assert d['trace_created'] is d['mountinfo_retained'] is d['private_namespace_id_retained'] is False
    assert d['compiler_started'] is d['publication_authorized'] is d['launch_authorized'] is d['replay_authorized'] is False
    assert d['records']==RECORDS and d['host_directory']==a['host_directory']==HOST
    assert d['scans']==[dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])]*2
    assert a['schema']=='foundation-e230-stock-worker-admission-v3' and a['role']=='worker'
    assert a['binding']==BIND and a['seal']==SEAL and a['clock']==b['prerequisites']
    assert a['clock']['failure']['refs']['drain']['sha256']==V2_DRAIN
    assert a['report']['completion']['sha256']=='41dff2829fe82c4c53daca1a4292e6dc02495fd2db0325663d9d85f6e534ee60'
    assert b['schema']=='foundation-e230-stock-worker-binding-v3' and b['operator_revision']==b['published_tip']==REV
    assert b['catalog']==a['catalog'] and b['members']==FILES and b['policy']==a['policy']
    assert s['plan_sha256']=='d83f39f61a06bb3a06527c53b95ccb700f6e1568397031df2c82af97efe9be05'
    assert s['destination']==str(CONTROL)
    assert {r['name']:r['sha256'] for r in s['members']}==FILES|{'binding.json':BIND['sha256']}
    assert f['admission']==RECORDS['admission.json'] and f['stdout']==RECORDS['failed-stdout.log']
    assert f['stderr']==RECORDS['failed-stderr.log'] and stderr.endswith('AssertionError: missing root authorization\n')
    assert 'trace.py", line 30, in mount_record' in d['controller_traceback']
    assert "('shared:','master:','propagate_from:')" in d['controller_traceback']
    assert [r['MESSAGE_ID'] for r in d['pid1']]==EVENTS
    for r in d['pid1']:
        assert (r['_UID'],r['_PID'],r['_BOOT_ID'],r['UNIT'],r['INVOCATION_ID'])==('0','1',BOOT,UNIT,IID)
        assert r['__CURSOR']
    start,exit,failed=d['pid1'][1:]
    assert exit['EXIT_STATUS']=='1' and exit['EXIT_CODE']=='exited' and failed['UNIT_RESULT']=='exit-code'
    assert a['created']<int(start['__REALTIME_TIMESTAMP'])/1e6<int(exit['__REALTIME_TIMESTAMP'])/1e6
    return dict(unit=UNIT,iid=IID,boot=BOOT,refusal=DRAIN,binding=BIND,seal=SEAL,records=RECORDS,
        compiler_started=False,physical_drain=True,accepted=False,propagation_subtype_unknown=True)


def checked(io,live):
    rows=evidence(io)
    proof=check(**rows)
    assert {p.name for p in STATE.iterdir()}==set(RECORDS)
    assert io['ref'](STATE/'failed-stdout.log')==RECORDS['failed-stdout.log']
    for n,h in FILES.items():
        p=CONTROL/n
        t=io['identity'](p)
        assert (t['uid'],t['gid'],t['mode'])==(0,0,0o444)
        assert io['ref'](p)==pin(p,h)
    if live:
        assert io['closed'](UNIT) and io['props'](UNIT,list(FAILED))==FAILED
        assert not os.path.lexists('/proc/644594')
    return rows,proof


def verified(io,live):
    rows,proof=checked(io,live)
    old=runpy.run_path(str(CONTROL/'admit.py'))
    assert old['C']['envelope'](CONTROL,io,live=live)==(rows['b'],BIND,SEAL)
    assert rows['a']['properties']==old['properties']()
    return proof
