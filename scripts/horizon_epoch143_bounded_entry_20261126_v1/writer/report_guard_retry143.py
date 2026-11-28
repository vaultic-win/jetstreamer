"""Report epoch 143's first guarded transaction on the cadence writer's existing conditional event chain."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stage_guard_retry143 as deploy
import third143_guard as guard

EPOCH = 143
IID = '41c5ecff798649b58ca2c8a2fdd9971e'
ACTOR = dict(path=str(guard.RETRY/'HELD_OWNER.json'),sha256='cc467f425f1cfa66eeb8eb1e0762a869ec8d90dc7a6fb298b077d6a6a34bfb65')
SCOPE = dict(path=str(guard.RETRY/'contract-v1/RETRY.json'),sha256='a57493d2359aec21b6f22a48df246f8aa6b15f31c7970ebfe6fcc9a90f90caae')
POST_GUARD = dict(path=str(guard.RETRY/'POST_GUARD_SCREEN.json'),sha256='7f11db0448870e29bba926d8444b4e9a36ffbd42b872be9feb34c7fabe3c4cff')


def publisher(owner, active, ready):
    manager = subprocess.check_output(['/usr/bin/systemctl','show',active['new']['unit'],'-p',
                                      'Id,MainPID,InvocationID,ActiveState,Job'],text=True,timeout=12)
    actual = dict(line.split('=',1) for line in manager.splitlines())
    guard.need(actual == dict(Id=active['new']['unit'],MainPID=str(active['new']['pid']),
                              InvocationID=active['new']['invocation_id'],ActiveState='active',Job='')
               and deploy.reference(Path(owner['path'])) == owner and ready['third143_guard_retry'] == SCOPE
               and ready['third143_retry_operator'] == guard.immutable(SCOPE)['operator'],
               'different live cadence owner or epoch 143 scope')


def status_event(mode):
    # Model, client, private durable receipts and event reconciliation all come from the active cadence package.
    state = deploy.shared.current()
    _,_,_,_,owner,active,ready = state
    publisher(owner,active,ready)
    writer = Path(active['new']['program'])
    members = {r['name']:r['sha256'] for r in deploy.read(ready['package'])['members']}
    for name in ('third_hourly143.py','third143_guard.py','first_hourly143.py','status_cycle.py'):
        guard.need(members[name] == deploy.frozen(writer.with_name(name))['sha256'],'different deployed '+name)
    api = runpy.run_path(str(writer))
    import evidence as ev
    import status
    import third_hourly143 as third
    import hourly143_status as first
    import ram_retry143 as prior
    pin = ev.bound(guard.RETRY/'FIRST_PROTECTED_PROGRESS.json')
    progress = ev.checked(pin)
    actor = guard.immutable(ACTOR)
    paid = guard.immutable(POST_GUARD)
    guard.need(progress['held_owner'] == ACTOR and progress['producer_invocation_id'] == actor['producer_invocation_id'] == IID
               and actor['retry_scope'] == SCOPE and paid['fits'] and paid['third_hourly_143_accounting']['owner']['actor'] == ACTOR
               and (guard.RETRY/'barrier/allow').read_bytes() == IID.encode() and progress['transactions']>0
               and progress['account_updates']>0 and 61_794_628 <= progress['slot'] <= progress['last_requested_slot'] == 61_801_662,
               'different first transaction or protected plan')
    head = deploy.head()
    fleet = ev.checked(head)
    now = datetime.now(timezone.utc).replace(microsecond=0)
    c = SimpleNamespace(now=now,stamp=now.strftime('%Y-%m-%dT%H:%M:%SZ'),fleet=fleet,fleet_ref=head,
                        sample_ref=fleet['observer'],prior={'inventory':fleet['authenticated_inventory']})
    def live():
        publisher(owner,active,ready)
        row = third.census(c,fleet.get(prior.PROFILE.field))
        guard.need(row['phase']=='worker' and row['transaction_replay_claimed'] and row['first_progress']==pin
                   and row['held_owner']==ACTOR and row['worker']['pid']==progress['worker_pid']
                   and row['worker']['start_ticks']==progress['worker_start_ticks'] and deploy.head()==head,
                   'native 143 worker, first progress or fleet changed')
        return row
    row = live()
    store = status.Storage()
    keys = store.s3.list_objects_v2(Bucket=status.BUCKET,Prefix='epoch-143.',MaxKeys=8)
    guard.need(not keys['IsTruncated'] and [r['Key'] for r in keys['Contents']]==[status.key(EPOCH)],
               'different authenticated epoch 143 inventory')
    etag, raw = store.get(EPOCH)
    head_receipt = fleet['complete_active_status_receipts'][str(EPOCH)]
    previous = head_receipt
    old = ev.checked(previous)
    event_dir = ev.STATUS_ROOT/('event-143-third-guard-retry-'+IID)
    intent, receipt = event_dir/'INTENT.json', event_dir/'RECEIPT.json'
    if intent.exists():
        event=ev.content(intent)
        previous=event['previous_receipt'];old=ev.checked(previous)
        if previous != head_receipt:
            # An intervening normal cycle may already have adopted the same projected worker.
            current=ev.checked(head_receipt)
            if current.get(third.PROGRESS_FIELD)==pin and current['after_etag']==etag and status.body(current['after_status'])==raw:
                return dict(status=head_receipt,already_adopted=True,after_etag=etag,after_status=current['after_status'])
            previous,_=api['external_event'](EPOCH,head_receipt,event['before_etag'],status.body(event['before_status']))
            guard.need(previous==event['previous_receipt'],'intervening status fork')
    else:
        if old['after_etag']!=etag or old['after_sha256']!=ev.digest(raw):
            previous,old = api['external_event'](EPOCH,previous,etag,raw)
        api['authenticated'](store,EPOCH,previous)
        if old.get(third.PROGRESS_FIELD)==pin and old['after_status']['phase']=='replay' and old['producer_invocation_id']==IID:
            return dict(status=previous,already_adopted=True,after_etag=etag,after_status=old['after_status'])
        guard.need(third.baseline(previous)==previous and old['current_repair_owner']=='/root'
                   and old['after_etag']==etag and old['after_sha256']==ev.digest(raw)
                   and status.body(old['after_status'])==raw, 'unrecognized epoch 143 status predecessor')
        after, detail = third.forecast(c,row,old)
        guard.need(set(after)==status.FIELDS and after['phase']=='replay' and after['epoch']==EPOCH
                   and after['estimated_remaining_millis']>0 and detail['producer_invocation_id']==IID
                   and detail[third.ACTOR_FIELD]==ACTOR and detail[third.PROGRESS_FIELD]==pin
                   and not detail['measured_canonical_progress'], 'forecast lacks native 143 evidence')
        event=dict(epoch=EPOCH,key=status.key(EPOCH),previous_receipt=previous,before_status=old['after_status'],
                   before_etag=etag,before_sha256=ev.digest(raw),conditional_header='If-Match',
                   after_status=after,after_sha256=ev.digest(status.body(after)),sampled_at_utc=c.stamp,
                   observer=fleet['observer'],fleet_predecessor=head,private143_origin=ev.bound(first.INITIAL),
                   new_progress=pin,worker_evidence=row['worker'],native_guard=row['guard'],guard_retry_scope=SCOPE,
                   archive_publication_authorized=False,replay_launch_authorized=False,**detail)
        if mode=='check':
            return dict(before_etag=etag,proposed=after,first_protected_progress=pin,
                        rate_source=detail['recorded_rate']['first'],would_mutate=False)
        ev.ensure_dir(event_dir);ev.durable(intent,event)
    guard.need(event['previous_receipt']==previous and event['before_status']==old['after_status']
               and event['before_sha256']==old['after_sha256'] and event['before_etag']==old['after_etag']
               and event['new_progress']==pin and event['producer_invocation_id']==IID
               and event[third.ACTOR_FIELD]==ACTOR and event['guard_retry_scope']==SCOPE
               and event['after_sha256']==ev.digest(status.body(event['after_status'])),
               'unrecognized pending first-progress event')
    if mode=='check':
        return dict(pending=ev.bound(intent),would_mutate=False)
    live()
    payload=status.body(event['after_status'])
    if raw==status.body(event['before_status']) and etag==event['before_etag']:
        guard.need(not receipt.exists(),'previous status reappeared after commit')
        try:
            written=store.put(EPOCH,etag,payload)
        except Exception:
            # A lost response is recoverable only when a fresh GET identifies the intended bytes.
            recovered,body=store.get(EPOCH)
            if body!=payload or recovered==etag:
                raise
            written=recovered
        etag,raw=store.get(EPOCH)
        guard.need(etag==written,'conditional 143 acknowledgement superseded')
    guard.need(raw==payload and ev.digest(raw)==event['after_sha256'] and etag!=event['before_etag'],
               'different authenticated R2 readback')
    ev.durable(receipt,dict(event,after_etag=etag,authenticated_readback=True))
    accepted, _=api['external_event'](EPOCH,previous,etag,raw)
    guard.need(accepted==ev.bound(receipt),'cadence did not recognize the published event')
    return dict(status=accepted,after_etag=etag,after_status=event['after_status'],first_protected_progress=pin)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('check','publish'))
    options=p.parse_args()
    guard.need(__debug__, 'validated status writer required')
    revision=deploy.git(deploy.REPO,'rev-parse','HEAD').decode().strip()
    deploy.git(deploy.REPO,'merge-base','--is-ancestor',revision,'origin/account-updates')
    source=Path(__file__).resolve()
    guard.need(deploy.git(deploy.REPO,'show',revision+':'+str(source.relative_to(deploy.REPO)))==source.read_bytes(),
               'unpublished first-progress adapter')
    with deploy.shared.LOCK.open('rb') as operation:
        fcntl.flock(operation,fcntl.LOCK_EX)
        print(json.dumps(status_event(options.mode)),flush=True)
