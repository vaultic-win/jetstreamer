"""Preserve and independently join the exact inert V1 failure. Never reset or retry it."""
from pathlib import Path
import os
OLD=Path('/var/lib/jetstreamer/horizon229-98997265-diagnostic-ab-dec13-v1')
UNIT=OLD.name+'.service'
IID='cb3f82cdea3049b4b1b79d7b21663b98'
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
RECEIPT=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-98997265-diagnostic-ab-v1-inert-failure-dec13.json',sha256='165fdebf0c2d5ca9dffe6e36c15cbfb787e1e60a0f09c4d958a766aac11bc24e')
PINS={'admission.json':'9651c4864cb48b6dbe366f3fd3fab07c86ea4e6f9a319b919f0a3aca47249915','controller-admission.json':'82d6a93615e40e2d869a3c8d44b0a5359d8a2de5b5f219adda1d672b752cd962','deployment-seal-receipt.json':'238c69cec81170b1cb5fc09ec46db1ea84b44ad40d4dc3dafd08bec3051b1c0f','fresh-fit.json':'a7e5581b1ec6a1c4b3f998f5dd6d96ec9583d44eb88a8c89b1d2689b7bd25c65','operator_io.py':'471175a4d3b080dfa6b25ec8d3e367777b2051595a2a3415b0ac4df25cd75a61','qualify.py':'2add122648e10c083112dbdf79de3525c533f4b5a710ea4a9f3ffea06a5edb4b','startup-failure.json':'fabd0c723843d5134bcdcb752c68d05f7c8bc51f36677e5af846dee7167cd1ca'}
ABSENT=('controller-launch.json','launch.json','launch.ready','exit.json','accepted-capture.json','verified-drain.json')
EMPTY=dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])
CLOSED=dict(Id=UNIT,LoadState='loaded',ActiveState='failed',SubState='failed',Result='exit-code',InvocationID=IID,MainPID='0',ControlPID='0',NRestarts='0',ControlGroup='',Job='',ExecMainPID='406016',ExecMainCode='1',ExecMainStatus='1',ExecMainStartTimestampMonotonic='335558018256',ExecMainExitTimestampMonotonic='335573056656')


def validate(d,f):
    assert d['schema']=='foundation-229-diagnostic-inert-failure-v1'
    assert d['unit']==f['unit']==UNIT and d['invocation_id']==IID and d['boot']==BOOT
    assert d['original_exit']==f['exit']==1 and d['closed']==CLOSED
    assert d['physically_drained'] is d['no_automatic_retry'] is f['no_automatic_retry'] is True
    for k in ('guards_passed','launch_authorized','private_namespace_id_retained','replay_authorized','publication_authorized'):assert d[k] is False
    assert d['records']=={n:dict(path=str(OLD/n),sha256=h) for n,h in PINS.items()}
    assert d['operator']==dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/close-229-ab-v1-inert-dec13.py',sha256='9a63680d907ba69064e4f2cc5296d4d24c8f374e9f7601b7c860753500822ca6')
    assert f['admission']==d['records']['admission.json'] and f['error']==''
    assert f['stdout']==dict(path=str(OLD/'failed-stdout.log'),sha256='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855')
    assert f['stderr']==dict(path=str(OLD/'failed-stderr.log'),sha256='e8d82a030c359ee506e2086404c1ec2e942713151176b2e76f9ebceab2e7c2fd')
    assert d['output']==f['ledger']==dict(directory=dict(device=66305,inode=121681415),files={},total_bytes=0)
    assert d['scans']==[EMPTY,EMPTY]
    events=d['pid1'];assert len(events)==4
    assert [r['MESSAGE_ID'] for r in events]==['7d4958e842da4a758f6c1cdc7b36dcc5','39f53479d3a045ac8e11786248231fbf','98e322203f7a4ed290d09fe03c09fe15','d9b373ed55a64feb8242e02dbe79a49c']
    for r in events:
        assert (r['_PID'],r['_UID'],r['_BOOT_ID'],r['UNIT'],r['INVOCATION_ID'])==('1','0',BOOT,UNIT,IID)
        assert r['__CURSOR'].startswith('s=') and not r['MESSAGE'].endswith('Deactivated successfully.')
    stamps=[int(r['__REALTIME_TIMESTAMP']) for r in events];assert stamps==sorted(stamps) and len(set(stamps))==4
    assert events[2]['EXIT_CODE']=='exited' and events[2]['EXIT_STATUS']=='1' and events[3]['UNIT_RESULT']=='exit-code'
    return dict(receipt=RECEIPT,unit=UNIT,invocation_id=IID,original_exit=1,old_output_bytes=0,old_launch_authorized=False,private_namespace_id_retained=False)


def inspect(I,physical=True):
    d=I['read'](RECEIPT);f=I['read'](d['records']['startup-failure.json']);answer=validate(d,f)
    refs=[RECEIPT,d['operator'],*d['records'].values(),f['stdout'],f['stderr']]
    before={r['path']:I['identity'](r['path']) for r in refs}
    assert all(I['ref'](r['path'])==r for r in refs)
    if physical:
        assert I['closed'](UNIT) and I['props'](UNIT,list(CLOSED))==CLOSED
        assert all(not os.path.lexists(OLD/n) for n in ABSENT)
        assert not os.path.lexists('/proc/'+CLOSED['ExecMainPID'])
        out=OLD/'output';s=out.lstat()
        assert out.resolve(strict=True)==out and (s.st_dev,s.st_ino)==(66305,121681415) and not list(out.iterdir())
        # No namespace identifier was retained. Do not invent that proof: repeat
        # the original whole-process old-kit/output closure and exact failed unit.
        assert I['no_consumers'](OLD,out)==EMPTY
        assert I['closed'](UNIT) and I['props'](UNIT,list(CLOSED))==CLOSED
    assert all(I['identity'](p)==s for p,s in before.items())
    return dict(answer,physically_rechecked=physical,identities=before)
