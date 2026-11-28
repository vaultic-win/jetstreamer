"""Run released entry points with the genuine declined guard and a private second attempt."""
from contextlib import contextmanager
from copy import deepcopy
import fnmatch
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import third143_guard as g

FIXTURE_IID = '13714302000000000000000000000001'
FIXTURE_GUARD = '13714302000000000000000000000002'
FIXTURE_TIMER = '13714302000000000000000000000003'


def refused(action, reasons):
    try:
        action()
    except (ValueError, OSError) as exc:
        g.need(any(reason in str(exc) for reason in reasons), 'unrelated refusal '+repr(exc))
        return str(exc)
    raise ValueError('accepted invalid '+str(reasons))


def transport_checks(scratch):
    root = scratch/'guard-test'
    root.mkdir(mode=0o700)
    path = root/g.FIRST
    real = g.RECEIPTS/g.FIRST
    original = real.read_bytes()
    def put(data=original):
        path.write_bytes(data)
        path.chmod(0o600)
    def read():
        return g.sample(root,path)
    put()
    expected, _, inode = read()
    checks = {}
    path.unlink()
    os.mkfifo(path,0o600)
    checks['nonregular'] = refused(read,['unsafe native guard'])
    path.unlink(); path.symlink_to(real)
    checks['symlink'] = refused(read,['Too many levels'])
    path.unlink(); put()
    indirect = scratch/'indirect'; indirect.symlink_to(root, target_is_directory=True)
    checks['indirect_directory'] = refused(lambda:g.sample(indirect,indirect/path.name),['indirect native guard directory'])
    hard = root/'extra-link'; os.link(path,hard)
    checks['multilink'] = refused(read,['unsafe native guard'])
    hard.unlink()
    os.chown(path,1001,0)
    checks['foreign_owner'] = refused(read,['unsafe native guard'])
    os.chown(path,0,0); path.chmod(0o644)
    checks['foreign_mode'] = refused(read,['unsafe native guard'])
    put(original+b' ')
    checks['changed_digest'] = refused(lambda:g.sample(root,path,expected),['digest changed'])
    put()
    _,_,inode=read()
    other=root/'replacement'
    other.write_bytes(original); other.chmod(0o600)
    other.replace(path)
    checks['replaced_inode'] = refused(lambda:g.sample(root,path,expected,inode),['inode changed'])
    normal = os.fdopen
    class RenameDuringRead:
        def __init__(self,fd,mode):
            self.file=normal(fd,mode)
        def __enter__(self):
            return self
        def __exit__(self,*args):
            self.file.close()
        def read(self,size):
            data=self.file.read(size)
            other.write_bytes(data); other.chmod(0o600); other.replace(path)
            return data
    with patch.object(os,'fdopen',RenameDuringRead):
        checks['racing_inode'] = refused(read,['during read'])
    data = json.loads(original)
    put(json.dumps(dict(data,guard_invocation_id='0'*32)).encode())
    checks['wrong_guard_invocation'] = refused(read,['foreign native guard invocation'])
    put(original)
    checks['immutable_rejects_native_mode'] = refused(lambda:g.immutable(expected),['unsealed static evidence'])
    actor = g.immutable(g.history_refs()['owner'])
    for label,key,val in [('wrong_producer','producer_invocation_id','0'*32),
                          ('wrong_plan','plan_sha256','0'*64),('wrong_floor','minimum_free_bytes',0)]:
        bad = dict(data,**{key:val})
        checks[label]=refused(lambda:g.check(bad,g.OLD_IID,actor['producer_pid'],actor['guard_plan'],data['minimum_free_bytes']),
                              ['does not cover'])
    return checks


def manager_state(actor, guard_iid):
    names = (g.UNIT,g.GUARD+'.service',g.GUARD+'.timer')
    common = dict(LoadState='loaded',Job='',ControlPID='0',MemorySwapMax='0',NRestarts='0',KillMode='control-group')
    return {names[0]:dict(common,Id=names[0],ActiveState='active',SubState='running',
                         InvocationID=actor['producer_invocation_id'],MainPID=str(actor['producer_pid']),
                         MemoryMax=str(40<<30),CPUQuotaPerSecUSec='2s',ControlGroup='/system.slice/'+g.UNIT),
            names[1]:dict(common,Id=names[1],ActiveState='inactive',SubState='dead',MainPID='0',
                         MemoryMax=str(1<<30),CPUQuotaPerSecUSec='1s',InvocationID=guard_iid,ControlGroup=''),
            names[2]:dict(common,Id=names[2],ActiveState='active',SubState='waiting',BindsTo=g.UNIT,
                         InvocationID=actor['guard_timer_invocation_id'])}


def archived_held(account):
    actor = g.immutable(g.history_refs()['owner'])
    sample = g.sample(g.RECEIPTS,g.RECEIPTS/g.FIRST,actor['first_guard'])
    api = account['guarded_owner']
    managers = manager_state(actor,sample[1]['guard_invocation_id'])
    with patch.dict(api.__globals__, manager=managers.__getitem__,
                    time=SimpleNamespace(time=lambda:sample[1]['recorded_unix_seconds']+1)):
        result = api(managers[g.UNIT],g.BASE)
    g.need(result['actor'] == g.history_refs()['owner'] and result['iid'] == g.OLD_IID and result['phase'] == 'held'
           and result['floor'] == sample[1]['minimum_free_bytes']
           and result['physical'] == sample[1]['root_physical_observation']['first']['physical_bytes'],
           'normal held reader failed the genuine archived native guard')
    return result


def manager(root, argv):
    state = json.loads((root/'manager.json').read_bytes())
    if argv[0] == 'show':
        name, = [a for a in argv if a in state]
        fields = argv[argv.index('-p')+1].split(',')
        for k in fields:
            print(k+'='+state[name].get(k,''))
        return
    g.need(argv[0] == 'list-units','unexpected fixture manager method')
    print(subprocess.check_output([str(root/'real-systemctl'),*argv],text=True),end='')
    for name, info in state.items():
        if fnmatch.fnmatchcase(name,argv[-1]) and info['ActiveState']=='active':
            print(name,'loaded active',info['SubState'],'isolated epoch 143 observation')


@contextmanager
def private_manager(root, state):
    from shlex import quote
    bind=lambda a,b:subprocess.run(['/usr/bin/mount','--bind',str(a),str(b)],check=True)
    actual=Path('/usr/bin/systemctl')
    real=root/'real-systemctl'
    real.touch(); bind(actual,real)
    (root/'manager.json').write_text(json.dumps(state))
    action='exec '+' '.join(quote(s) for s in [sys.executable,'-IB',str(Path(__file__).resolve()),'manager',str(root)])+' "$@"'
    script=root/'model-systemctl'
    script.write_text('#!/bin/sh\ncase "$1" in\n show) for word in "$@"; do case "$word" in '
       +'|'.join(state)+') '+action+';; esac; done;;\n'
       +' list-units) for word in "$@"; do case "$word" in '+quote('horizon-qualify-*')+'|'+quote('horizon*143*')+') '
       +action+';; esac; done;;\n list-jobs|list-timers|is-active|cat|status) ;;\n *) exit 83;; esac\nexec '
       +quote(str(real))+' "$@"\n')
    script.chmod(0o755); bind(script,actual)
    try:
        yield
    finally:
        subprocess.run(['/usr/bin/umount',str(actual)],check=True)
        subprocess.run(['/usr/bin/umount',str(real)],check=True)


def new_attempt(operator, quote, floor, scope):
    durable = operator['durable']
    old = g.immutable(g.history_refs()['owner'])
    prior = g.immutable(old['booking'])
    r = quote['third_hourly_143_accounting']
    booking = dict(prior, retry_scope=scope, fleet=quote['fleet'],writer=quote['writer'],price_seal=quote['package'],
                   price=operator['ref'](Path(quote['package']['path']).with_name('capacity.py')),
                   operator=operator['ref'](g.RETRY/'operator-v1/launch_third_hourly143.py'),
                   record_at=int(time.time()),prestart_tree_physical_bytes=r['current_tree'])
    booking_ref=durable(g.RETRY/'BOOKING_1.json',booking)
    old_plan=g.immutable(old['guard_plan'])
    new_plan=dict(old_plan,invocation_id=FIXTURE_IID,minimum_free_bytes=floor)
    guard_plan=durable(g.RETRY/'ACTUAL_GUARD_PLAN.json',new_plan)
    _, row, _ = g.sample(g.RECEIPTS,g.RECEIPTS/g.FIRST,old['first_guard'])
    new_row=dict(row,guard_invocation_id=FIXTURE_GUARD,producer_invocation_id=FIXTURE_IID,
                 producer=dict(row['producer'],invocation_id=FIXTURE_IID,pid=os.getpid()),
                 plan=guard_plan['path'],plan_sha256=guard_plan['sha256'],minimum_free_bytes=floor,
                 available_bytes=quote['available_home'],recorded_unix_seconds=int(time.time()))
    path=g.RECEIPTS/('sample-'+FIXTURE_GUARD+'.json')
    with path.open('xb') as out:
        os.fchmod(out.fileno(),0o600); out.write(json.dumps(new_row).encode())
    pin,data,inode = g.sample(g.RECEIPTS,path)
    g.check(data,FIXTURE_IID,os.getpid(),guard_plan,floor)
    actor=dict(old,producer_invocation_id=FIXTURE_IID,producer_pid=os.getpid(),
               start_ticks=int(Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]),
               guard_plan=guard_plan,first_guard=pin,first_guard_inode=inode,guard_timer_invocation_id=FIXTURE_TIMER,
               recorded_unix_seconds=int(time.time()),retry_scope=scope,booking=booking_ref)
    actor_ref=durable(g.RETRY/'HELD_OWNER.json',actor)
    return actor,actor_ref,booking


def quote_under(operator,booking,phase,actor=None):
    try:
        return operator['checked_roster'](booking,held=actor),None
    except ValueError as exc:
        rs=list(g.RETRY.glob('THIRD_143_REFUSED_*.json'))
        g.need('fit refused' in str(exc) and rs,'failed outside normal admission: '+str(exc))
        path=max(rs,key=lambda p:p.lstat().st_mtime_ns)
        pin=operator['ref'](path); result=g.immutable(pin)
        g.need(not result['fits'] or min(result['ram_margin'],result['home_margin'])<=0,'unexpected positive refusal')
        return result,pin


def qualify(state,pin,rev):
    import stage_guard_retry143 as deploy
    from fixture_writer_cutover import exercise
    from qualify_adjacent_hourly170 import overlay
    from following_prepare import read, save
    from stage_adjacent_hourly170 import frozen
    from third143_retry_operator import verify_drain

    g.need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'private mount namespace required')
    verify_drain()
    pv,pdir,prior,wv,owner,active,ready=state
    deploy.current_pair(state)
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    root=Path('/tmp')
    # Overlay only each parent; existing child inodes, including old telemetry, remain bound to their host originals.
    for family in (pdir.parent,Path(active['new']['program']).parent.parent):
        overlay(root,family)
    price=deploy.stage('price',state,pin,rev,root)
    writer=deploy.stage('writer',state,pin,rev,root)
    handoff=deploy.proposal(state,writer,pin)
    handoff_ref=save(root/'WRITER_HANDOFF.json',handoff)
    private_cut=exercise(g.RETRY,handoff_ref,active['new'],Path(active['new']['program']).parent,
                         Path(writer['path']).parent,deploy.shared.LOCK,handoff['fleet'])
    directory=Path(price['path']).parent
    account=runpy.run_path(str(directory/'third143_account.py'))
    archived=archived_held(account)
    negatives=transport_checks(root)
    # Existing read-only scope, staged operator and previous root-only sample keep their original inodes.
    preparation_children = list(g.RETRY.iterdir())
    overlay(root,g.RETRY); overlay(root,g.RECEIPTS)
    operator=runpy.run_path(str(g.RETRY/'operator-v1/launch_third_hourly143.py'))
    head=deploy.head()
    stub=dict(fleet=head,writer=owner,price_seal=price,price=frozen(directory/'capacity.py'))
    pre, pre_ref=quote_under(operator,stub,'prospective')
    route=pre['third_hourly_143_accounting']
    g.need(route['phase']=='prospective' and route['charged'] and not route['owner']
           and pre['package']==price and pre['writer']==owner and pre['fleet']==head
           and pre['fifth_162_accounting']['charged'] and pre['adjacent_hourly170_accounting']
           and pre['post_assembly_167_ram_return']['returned_bytes']>0,
           'normal prestart did not charge complete roster')
    floor=route['minimum_sibling_floor']+min(1<<30,max(0,pre['home_margin']//4))
    actor,actor_ref,booking=new_attempt(operator,pre,floor,pin)
    with private_manager(root,manager_state(actor,FIXTURE_GUARD)):
        owner143=account['native']()
        post,post_ref=quote_under(operator,booking,'held',actor)
        lane=post['third_hourly_143_accounting']
        g.need(post['package']==price and post['writer']==owner and post['fleet']==head and lane['charged']
               and lane['phase']=='held' and lane['owner']==owner143 and owner143['actor']==actor_ref
               and owner143['iid']==FIXTURE_IID and lane['minimum_sibling_floor']>=floor
               and route['additional_ram']==lane['additional_ram']==36<<30
               and post['fifth162_simultaneous_runways']['epoch143']==lane['remaining_runway'],
               'normal held path omitted the genuine telemetry transport or shared runways')
        adverse=dict(post,fits=False,ram_margin=-1)
        gate=operator['checked_roster']
        with patch.dict(gate.__globals__,run=lambda *args:json.dumps(adverse)):
            negatives['underfunded_held']=refused(lambda:gate(booking,held=actor),['fit refused'])
        if post['fits']:
            with patch.dict(gate.__globals__,run=lambda *args:json.dumps(post)):
                negatives['foreign_held']=refused(lambda:gate(booking,held=dict(actor,producer_invocation_id='0'*32)),
                                                  ['another 143'])
    def result(q):
        return {k:q[k] for k in ('fits','home_margin','ram_margin','required_home','required_ram','fleet','writer')}
    report=dict(revision=rev,scope=pin,price_parent=prior,writer_parent=owner,writer_parent_package=ready['package'],
                price_members=deploy.shared.signature(price),writer_members=deploy.shared.signature(writer),
                private_cutover=private_cut,handoff=handoff,source_transport_mode='0600',archived_gate=archived,
                source_device_inode=g.archived(g.immutable)['first_guard_inode'],normal_entries=['third143_roster','whole_roster'],
                fixture_actor=actor_ref,postguard=owner143,prestart=result(pre),held=result(post),
                structural_prestart_refusal=pre_ref,structural_held_refusal=post_ref,negatives=negatives,
                fit_refusal_checked=True,production_started=False)
    # The preparation overlay is private. Bind a distinct output file via its existing parent only after unmounting it.
    for item in preparation_children:
        subprocess.run(['/usr/bin/umount',str(item)],check=True)
    subprocess.run(['/usr/bin/umount',str(g.RETRY)],check=True)
    out=save(g.RETRY/f'QUALIFIED_{time.time_ns()}.json',report)
    deploy.approved(Path(out['path']),out['sha256'],pin,rev)
    return dict(qualification=out,price=pv+1,writer=wv+1,prestart=result(pre),held=result(post))


if __name__=='__main__':
    g.need(sys.argv[1] == 'manager','expected private manager')
    manager(Path(sys.argv[2]),sys.argv[3:])
