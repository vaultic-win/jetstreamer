"""Use the full current roster and both native no-permit receipts to price the third gate."""
import json
import subprocess
from pathlib import Path
import re
import runpy
from types import ModuleType

import third_retry73794079_packages as packages
from following_prepare import need, read
from retry73794079_launcher import read_receiver as read_second_receiver

third = packages.third
old = third.retry


def source_plan():
    path = old.PACKET/'retry_plan.py'
    module = ModuleType('original_epoch170_gate_price')
    module.__file__ = str(path)
    exec(compile(old.script(path.name), str(path), 'exec'),module.__dict__)
    return module


def attach(provider):
    prior = read_second_receiver(provider)
    api = runpy.run_path(str(provider/packages.reg.ROSTER))
    core = runpy.run_path(str(provider/'continuation_price.py'))['prior']
    module = api['third_receiver'](core)
    need(module.history is prior and module.INTERFACE == third.SCOPE, 'different third-attempt pricing receiver')
    return module


def packet(original, drained):
    custody = original.evidence(drained_native=drained)
    scope, prior, end = map(read,(third.SCOPE,old.SCOPE,third.DRAIN))
    guard = read(end['guard'])
    native, = (event for event in end['pid1'] if event.get('MESSAGE_ID') == '98e322203f7a4ed290d09fe03c09fe15')
    actor = read(end['owner'])
    need(guard['invocation_id'] == native['INVOCATION_ID'] == actor['producer_invocation_id'] == third.IID
         and native['UNIT'] == guard['unit'] == actor['unit'] == original.UNIT
         and native['_PID'] == '1' and native['EXIT_CODE'] == 'exited' and native['EXIT_STATUS'] == '1'
         and end['owner']['path'] == prior['actor_path'] and end['guard']['path'] == prior['plan_path']
         and end['native_cgroups_drained'] and end['timer_stopped_after_exit'] and end['permit_absent']
         and not end['resource_credit_bytes'] and actor['interface'] == old.SCOPE
         and prior['previous_interface_for_retry'] == custody['scope']
         and scope['previous_interface_for_retry'] == old.SCOPE and scope['unreleased_failed_attempt'] == third.DRAIN
         and scope['following_input'] == prior['following_input'] == custody['previous_scope']['following_input']
         and read(scope['namespace'])['predecessor_namespace'] == prior['namespace'], 'third gate lost a previous owner or its bootstrap')
    for doc in (prior, custody['previous_scope']):
        for key in ('barrier','release_path'):
            need(not Path(doc[key]).exists(), 'a previous 170 gate has '+key)
    need(not Path(prior['enrollment_path']).exists(), 'second retry acquired a writer enrollment')
    # The drained second timer no longer imposes its fluctuating floor. Retain
    # the original custody minimum and let the current roster reprice all live guards.
    return dict(custody,scope=old.SCOPE,drain=third.DRAIN,previous_scope=prior,proposed_scope=scope,terminal=native,
                drained_guard=guard,retained_inputs=custody['scope'],first_drain=custody['drain'])


def peer(whole, parent):
    key = f'checkpoint_169_{parent.peer_bank}_accounting'
    row = whole[key]
    ready = read(read(whole['writer'])['ready'])
    pin = ready[parent.peer_field]
    interface = read(pin)
    need(whole['resource_credit_bytes'] == 0 and row['writer_enrolled'], 'changed 169 peer registration')
    unit = interface['unit']
    matching = [r for r in whole['base_169']['native']['observed_actors'] if r['epoch'] == 169]
    if not row['charged']:
        need(not row.get('owner') and not matching, 'unbooked 169 has an observed owner')
        return dict(phase=row['phase'], iid=None, unit=unit, interface=pin)
    owner = row['owner']
    need(owner['unit']['Id'] == unit and row['phase'] == owner['phase'] and read(row['enrollment'])['interface'] == pin
         and bool(re.fullmatch('[0-9a-f]{32}',owner['invocation_id'])), 'different epoch 169 owner or scope')
    actor = read(owner['actor'])
    need(actor['producer_invocation_id'] == owner['invocation_id'] and actor['producer_unit'] == unit, 'wrong charged 169 actor')
    if row['phase'] == 'terminal':
        end = owner['terminal']
        raw = subprocess.check_output(['/usr/bin/journalctl','-q','--no-pager','-o','json','_PID=1','_UID=0',
            'UNIT='+unit,'INVOCATION_ID='+owner['invocation_id'],'_BOOT_ID='+actor['boot_id'].replace('-',''),
            'MESSAGE_ID='+end['MESSAGE_ID']],text=True,timeout=15)
        actual = [json.loads(line) for line in raw.splitlines()]
        need(len(actual) == 1 and all(actual[0].get(k) == value for k,value in end.items())
             and end['MESSAGE_ID'] == '7ad2d189f7e94e70a38c781354912448'
             and row['resident_bytes'] == row['additional_ram'] == row['additional_cpu'] == 0
             and row['additional_home'] == row['remaining_output'] + row['control']
             and not matching, 'terminal 169 still active or lost its remaining output')
    else:
        need(row['phase'] in ('worker','bootstrap') and owner['unit']['InvocationID'] == owner['invocation_id']
             and len(matching) == 1 and matching[0]['invocation_id'] == owner['invocation_id']
             and matching[0]['unit'] == unit and actor['guard_plan'] == owner['guard_plan']
             and row['observed_floor'] == read(owner['guard_plan'])['minimum_free_bytes']
             and read(owner['release'])['held'] == owner['actor'],'different live 169 guard, release or booking')
    return dict(phase=row['phase'],iid=owner['invocation_id'], unit=unit, actor=owner['actor'],interface=pin)


def for_parent(parent):
    original = source_plan()
    scoped = source_plan()
    scoped.IID, scoped.RETRY = third.IID,third.CONTROL
    scoped.PEER_169 = f'checkpoint_169_{parent.peer_bank}_accounting'
    scoped.evidence = lambda *,drained_native: packet(original,drained_native)
    base = scoped.screen
    def screen(whole,evidence, *, held=False,armed_floor=None):
        identity = peer(whole,parent)
        # The new proof already binds the third namespace. The historical price
        # validates its proposal by comparing that new binding to the predecessor.
        proposed = dict(evidence['proposed_scope'],namespace=read(old.SCOPE)['namespace'])
        result = base(whole,dict(evidence,proposed_scope=proposed),held=held,armed_floor=armed_floor)
        charged = result['runway']['protected_peer_output']
        peer_row = whole[scoped.PEER_169]
        if identity['phase'] in ('worker','bootstrap'):
            need(charged[scoped.PEER_169] >= peer_row['remaining_output'] and
                 result['minimum_guard_floor'] >= peer_row['observed_floor'], 'sibling 169 guard or runway omitted')
        else:
            need(scoped.PEER_169 not in charged,'closed or idle 169 priced as running')
        if held:
            need(whole['hourly170_from_73794079_accounting']['actor']['interface'] == third.SCOPE,
                 'post-start quote selected a different attempt')
        return dict(result, epoch169_peer=identity, second_drain=third.DRAIN, first_drain=packages.reg.DRAIN)
    scoped.screen=screen
    # Selecting the correct receiver is the only change to the original full
    # roster -> held actor -> first guard sample -> funded receipt sequence.
    code=old.script('retry_plan.py')
    begin,end=code.index('def fresh_locked('),code.index('def main(')
    fresh=third.once(code[begin:end], 'receiver = price_api["retry_receiver"](core)',
                     'receiver = price_api["third_receiver"](core)')
    exec(compile(fresh,scoped.__file__,'exec'),scoped.__dict__)
    return scoped
