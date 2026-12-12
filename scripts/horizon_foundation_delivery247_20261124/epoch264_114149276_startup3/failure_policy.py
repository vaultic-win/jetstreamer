"""Bind the failed V2 inert startup without altering any retained evidence."""
from pathlib import Path
import hashlib,json
FAILURE={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/joint-230-229-264-266-v1010-dec12-v1/failed-264-startup-v2.json','sha256':'0763742ca8cbaf56e7098b52f213d68d1cbbfaf2847db5778323c661c4ef4f9f'}
OLD=Path('/var/lib/jetstreamer/horizon264-114149276-retained-disk-v2')
UNIT='horizon-qualify-264-114149276-retained-disk-v2.service'
IID='1243936706b64072a49dcd96dbaa4715'
INSTALL={'path':'/var/lib/jetstreamer/horizon264-114149276-retained-private-verification-v2/installation.json','sha256':'91733cbfcfe572ec0b11ff8f1c04b6f4508ad82e26ad77fd0310a61ea6208e2c'}
SCOPE={'path':'/var/lib/jetstreamer/horizon264-114149276-retained-private-verification-v2/dispatch-scope.json','sha256':'80a184fd07595bd81d721dbd0e5d5c4bbac2a6d97ae4bb8390e28695f09f1d87'}

def validate(doc,read):
    assert doc['schema']=='foundation-264-inert-v2-startup-failed-drain-v1'
    assert (doc['epoch'],doc['unit'],doc['invocation'])==(264,UNIT,IID)
    assert doc['producer_drained'] is doc['guard_drained'] is True
    for key in ('guard_release','production_admitted','publication_authorized','replay_started','worker_started'):
        assert doc[key] is False,key
    assert doc['reason']=="AssertionError('/var/lib/jetstreamer/horizon264-114149276-retained-disk-v2/epoch-hashes.txt')"
    assert len(doc['manager'])==5
    for name,row in doc['manager'].items():
        assert row['ActiveState']=='inactive' and row['Job']==''
        for key in ('MainPID','ControlPID'):assert row.get(key,'0')=='0'
        assert row.get('ControlGroup','')==''
    events=[r for r in doc['manager_events'] if r.get('MESSAGE')==UNIT+': Deactivated successfully.']
    assert len(events)==1
    event=events[0]
    assert event['_PID']=='1' and event['INVOCATION_ID']==IID and event['_BOOT_ID']==doc['boot_id']
    assert event['UNIT']==UNIT and event['__CURSOR'].startswith('s=')
    refs=doc['inputs']
    assert refs['profile']==dict(path=str(OLD/'profile.json'),sha256='0909d478ea35249444246ed260570b73df59828469b2489eadb52d7e666fcfba')
    assert refs['preflight']==dict(path=str(OLD/'preflight.json'),sha256='d1b2ccf64535fef5320bc150f566399bc901033b3afa8171143dd52d110b2a01')
    assert read(refs['failed-startup'])==dict(reason=doc['reason'],publication_authorized=False)
    guard=read(refs['guard-plan']);ready=read(refs['ready'])
    assert guard['unit']==ready['unit']==UNIT and guard['invocation_id']==ready['producer_invocation_id']==IID
    assert ready['worker_started'] is False and ready['runner_plan_sha256']==refs['runner-plan']['sha256']
    install=read(INSTALL);scope=read(SCOPE)
    assert install['scope']==SCOPE and install['actor']==scope['actor']
    assert install['admission_issued'] is install['publication_authorized'] is False
    assert scope['producer']==UNIT and scope['guarded_replay_profile']==refs['profile']
    assert scope['publication_authorized'] is False
    assert scope['roster_release']['sha256']=='b8685192ff503b29a9a80e9b45709a07ca1119518e72d6ef5c705e96b7ee2172'
    return dict(failed_startup=FAILURE,unused_verification_installation=INSTALL,unused_verification_scope=SCOPE,original_profile=refs['profile'],original_preflight=refs['preflight'],
                original_invocation=IID,original_replay_started=False,old_state_preserved=True,publication_authorized=False)


def raw(ref):
    p=Path(ref['path']);before=p.lstat()
    assert p.resolve(strict=True)==p and before.st_nlink==1
    ready=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v2/receipts/startup-ready.json')
    if p==ready:
        assert before.st_uid==before.st_gid==1000 and before.st_mode&0o777==0o400
    else:
        assert before.st_uid==0 and not before.st_mode&0o222
    raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==ref['sha256']
    assert p.lstat()==before
    return raw


def bound(ref):return json.loads(raw(ref))

def verify(read=bound):
    doc=read(FAILURE);result=validate(doc,read)
    if read is bound:
        for item in doc['inputs'].values():raw(item)
        install=read(INSTALL)
        for item in [install['actor'],*install['units'].values()]:raw(item)
    return result
