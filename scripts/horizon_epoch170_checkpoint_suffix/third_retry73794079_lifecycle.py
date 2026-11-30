"""Exercise the sealed launcher order, saved-floor refusal and partial grant recovery on scratch."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import time

from following_prepare import need, read, reference, save


def exercise(module, scope_pin, bundle, location, native, enroll='--enroll-third-170-from-73794079'):
    root = Path(tempfile.mkdtemp(dir=location,prefix='third-170-gate-'))
    runner = module['Retry'].__new__(module['Retry'])
    scope = dict(read(scope_pin))
    paths = dict(START='intent',ACTOR='actor',GUARD_PLAN='plan',RELEASE='release',PROGRESS='progress')
    module.update({name:root/leaf for name,leaf in paths.items()},CONTROL=root)
    for key,leaf in (('barrier','allow'),('enrollment_path','enrollment'),('guard_receipts','samples')):
        scope[key] = str(root/leaf)
    (root/'samples').mkdir()
    iid,timer = '0123456789abcdef'*2,'1234567890abcdef'*2
    actor = dict(producer_invocation_id=iid,producer_pid=1234)
    state = dict(running=False,guard=False,floor=130,margin=5,simulate_loss=False)
    events = []
    actual_plan = module['plan']
    runner.scope,runner.scope_ref,runner.bundle = scope,scope_pin,bundle
    runner.provider = dict(path='/fixture/price',sha256='1'*64)
    runner.writer = dict(path='/fixture/writer',sha256='2'*64)
    plan = module['plan'] = SimpleNamespace(
        IID=actual_plan.IID, OP=actual_plan.OP, CAP=actual_plan.CAP, read=read,ref=reference,evidence=lambda **kwargs: None,
        runway_fits=actual_plan.runway_fits,
        native_state=lambda unit: dict(ActiveState='active' if state['running'] else 'failed'))
    def quote(phase):
        events.append(('fit',phase))
        return dict(provider=runner.provider,writer=runner.writer,phase=phase,observed=time.time(),
            selected_guard_floor=state['floor'], minimum_guard_floor=100,fits=True,
            physical_disk=dict(inventory=dict(inventory=dict(path='fixture-inventory',sha256='a'*64))),
            epoch169_peer=dict(phase='worker'),retained170_booking=reference(root/'actor') if state['running'] else None,
            runway=dict(fits=True,guard_floor=state['floor'], home_margin=state['margin'], available_home=state['floor']+10,
                        required_home=state['floor'],drawdown_allowance=1),guard_timer_invocation_id=timer,
            native_guard_sample=reference(root/'first-sample') if state['guard'] else None)
    runner.quote=quote
    def held():
        need(state['running'],'simulated held producer is absent')
        return actor,save(root/'actor',actor)
    runner.held=held
    def started():
        if (root/'allow').exists():
            need((root/'allow').read_bytes() == iid.encode() and (root/'release').is_file(), 'invalid simulated permit')
            return dict(phase='released')
        return None
    runner.started=started
    grant_ref = lambda: (reference(root/'release'),read(reference(root/'release')))
    def command(*argv):
        if argv[0] == '/usr/bin/systemd-run':
            intent=reference(root/'intent')
            need('--unit='+plan.UNIT in argv and '--property=Environment=HORIZON_170_START_INTENT_SHA256='+intent['sha256'] in argv
                 and not (root/'allow').exists() and not state['running'],'unbound or duplicate simulated start')
            events.append(('start',iid))
            state['running']=True
            return ''
        if enroll in argv:
            import json
            need(state['guard'] and not (root/'allow').exists(),'enrolled before guard')
            events.append(('enroll',iid))
            return json.dumps(save(root/'enrollment',dict(actor=reference(root/'actor'),writer_active=runner.writer)))
        need('drained_guard_timer' in str(argv),'unexpected simulated process command')
        return ''
    def arm(current,pin):
        need(current is scope and read(pin)['minimum_free_bytes'] == state['floor'] and state['running'] and not state['guard'],
             'unfunded or duplicate guard')
        save(root/'first-sample',dict(plan_sha256=pin['sha256'],producer_invocation_id=iid,trip_reason=None))
        state['guard']=True
        events.append(('arm',iid))
    def guarded():
        need(state['running'] and state['guard'] and not (root/'allow').exists(),'simulated guard lost the held gate')
        return dict(plan=reference(root/'plan'),actor=reference(root/'actor'),timer_invocation_id=timer)
    def permit(path, invocation):
        need(state['guard'] and reference(root/'release') == grant_ref()[0] and path == root/'allow' and iid == invocation,
             'simulated permit lacks a saved guarded release')
        if state['simulate_loss']:
            raise InterruptedError('simulated lost response before exclusive rename')
        native(path,invocation)
        events.append(('permit',iid))
    runner.guard=guarded
    runner.original=dict(publish_permit=permit,start_guard=arm)
    runner.node=SimpleNamespace(ALIAS='/run/horizon-170-from-73794079-v1',RELEASE_SCHEMA='fixture-release',
        native=SimpleNamespace(props=lambda *args:dict(ActiveState='active' if state['guard'] else 'inactive')),
        read_actor=lambda:(reference(root/'actor'),actor),release=lambda *args:grant_ref(),
        enrollment=lambda *args:reference(root/'enrollment'))
    runner.receiver=SimpleNamespace(contract=SimpleNamespace(checkpoint=lambda s:s['retained_comparison']))
    plan.UNIT=module['UNIT']
    module.update(command=command,clear_terminal=lambda *args:events.append(('confirmed-drain',args[0])),
                  writer_active=lambda _:runner.writer,head=lambda:dict(path='fixture-fleet',sha256='f'*64))
    # Set up a real saved start decision whose floor is higher than the next observed balance.
    stored=save(root/'saved-price',quote('prestart'))
    save(root/'intent',dict(interface=scope_pin,writer=runner.writer,price=stored,producer_unit=plan.UNIT,
        closed_comparison=scope['retained_comparison'],prior_drain=scope['unreleased_failed_attempt'],
        archive_publication_authorized=False))
    state['floor']=100
    try:
        runner.start()
    except ValueError as error:
        need('saved epoch 170 guard floor is unfunded before startup' in str(error) and not state['running']
             and not any(event[0]=='confirmed-drain' for event in events),'stale price consumed the timed gate')
    else:
        raise ValueError('underfunded saved guard floor started a timed gate')
    state['floor']=130
    runner.start()
    runner.arm()
    state['simulate_loss']=True
    try:
        runner.release()
    except InterruptedError:
        need((root/'release').is_file() and not (root/'allow').exists(),'grant loss crossed permit publication')
    else:
        raise ValueError('fixture did not reach the interrupted release')
    state['simulate_loss']=False
    need(runner.release()['phase']=='released' and all(fn()['phase']=='released' for fn in (runner.start,runner.arm,runner.release)),
         'saved grant recovery restarted the gate')
    operations=[kind for kind,_ in events if kind in ('start','arm','enroll','permit')]
    need(operations == ['start','arm','enroll','permit'] and (root/'allow').read_bytes() == iid.encode(),
         'recovered gate changed the guarded order or repeated a mutation')
    return dict(saved_unfunded_floor_refused=True,recovered_prepermit_grant=True,operations=operations,
                repeated_advance_kept_original_invocation=True,real_permit_rename=True,production_actor_started=False)
