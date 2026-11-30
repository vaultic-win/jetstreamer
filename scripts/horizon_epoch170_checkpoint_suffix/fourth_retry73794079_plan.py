"""Validate the held fourth 170 gate and fund its worker from current physical storage."""
from pathlib import Path
import runpy
import subprocess

import fourth_retry73794079_packages as packages
import third_retry73794079_plan as previous
from following_prepare import need, read
from physical170_price import calculate

fourth, third = packages.fourth, packages.third
source_plan, peer = previous.source_plan, previous.peer
POLICY = 'live-guard-overlap-and-century-reserve-v1'


def attach(provider):
    prior = previous.attach(provider)
    api = runpy.run_path(str(provider/packages.reg.ROSTER))
    core = runpy.run_path(str(provider/'continuation_price.py'))['prior']
    route = api['fourth_receiver'](core)
    need(route.history is prior and route.INTERFACE == packages.SCOPE, 'foreign fourth 170 receiver')
    return route


def packet(original, drained):
    prior_packet = previous.packet(original, drained)
    scope, prior_scope, end = map(read,(packages.SCOPE,third.SCOPE,fourth.DRAIN))
    actor = read(end['owner'])
    terminal = end['native_terminal']
    need(end['schema']=='horizon-170-unarmed-native-drain-v1' and end['scope']==third.SCOPE
         and end['prior_drain']==third.DRAIN and end['native_cgroups_drained'] and end['guard_never_armed']
         and end['permit_absent'] and not end['resource_credit_bytes'] and actor['interface']==third.SCOPE
         and end['owner']['path']==prior_scope['actor_path'] and read(end['start'])['interface']==third.SCOPE
         and terminal in end['pid1'] and terminal['MESSAGE_ID']=='98e322203f7a4ed290d09fe03c09fe15'
         and terminal['_PID']=='1' and terminal['_UID']=='0' and terminal['EXIT_CODE']=='exited'
         and terminal['EXIT_STATUS']=='1' and terminal['INVOCATION_ID']==actor['producer_invocation_id']==fourth.IID
         and terminal['UNIT']==actor['unit']==original.UNIT, 'different third native no-permit exit')
    need(scope['previous_interface_for_retry']==third.SCOPE and scope['unreleased_failed_attempt']==fourth.DRAIN
         and read(scope['namespace'])['predecessor_namespace']==prior_scope['namespace']
         and scope['following_input']==prior_scope['following_input']==prior_packet['proposed_scope']['following_input']
         and scope['retained_comparison']==prior_scope['retained_comparison']
         and all(not Path(prior_scope[k]).exists() for k in ('barrier','release_path','plan_path','enrollment_path')),
         'fourth gate lost predecessor input or authority')
    return dict(prior_packet,scope=third.SCOPE,drain=fourth.DRAIN,previous_scope=prior_scope,proposed_scope=scope,
                terminal=terminal,second_drain=third.DRAIN)


def validate_booking(q, evidence, held, scope_pin=packages.SCOPE, previous_iid=fourth.IID):
    row = q['hourly170_from_73794079_accounting']
    actor = row['actor']
    need(not q['preparation_only'] and q['resource_credit_bytes']==0 and row['producer_booking_reused']
         and row['additional_ram']==row['additional_home']==row['resident_credit']==0
         and (row['producer_memory'],row['guard_memory'],row['home_growth'])==(56<<30,1<<30,8<<30),
         'original CPU, RAM or disk booking changed')
    pub=q['publication167_allocation']
    need(pub['unit']=='horizon-retained-publish-167-20261129-v1.service' and pub['memory_max']==8<<30
         and pub['cpu_micros_per_second']==2_000_000 and pub['resource_credit_bytes']==0,
         'missing existing publication booking')
    if held:
        scope=evidence['proposed_scope']
        need(actor['phase']=='held' and actor['invocation']!=previous_iid and actor['release'] is None
             and actor['interface']==scope_pin and actor['actor']['path']==scope['actor_path']
             and read(scope_pin)==scope, 'wrong native invocation for held fit')
    else:
        need(actor['phase']=='terminal' and actor['invocation']==previous_iid and actor['interface']==evidence['scope']
             and actor['release'] is None and actor['native_terminal']['__CURSOR']==evidence['terminal']['__CURSOR'],
             'missing exact unarmed prior owner')
    return row


def for_parent(parent, *, attempt=fourth, scope_pin=packages.SCOPE, make_packet=packet, lookup='fourth_receiver'):
    original=source_plan()
    scoped=source_plan()
    scoped.IID,scoped.RETRY=attempt.IID,attempt.CONTROL
    scoped.PEER_169=f'checkpoint_169_{parent.peer_bank}_accounting'
    scoped.evidence=lambda *,drained_native:make_packet(original,drained_native)
    def screen(q,evidence, *,held=False,armed_floor=None):
        identity=peer(q,parent)
        account=validate_booking(q,evidence,held,scope_pin,attempt.IID)
        # The accepted roster still covers resources, including the bounded verifier.
        # Its historical disk allowance is superseded only for this new producer.
        runtime=scoped.installed_pricer()(q,evidence['drawdown'])
        d=calculate(q)
        need(runtime['future_home_existing_booking']==d['candidate'] and runtime['guard_cap']==scoped.CAP
             and runtime['producer_memory_max']==account['producer_memory'] and runtime['guard_memory_max']==account['guard_memory']
             and runtime['producer_cpu_quota_micros']==6_000_000 and runtime['guard_cpu_quota_micros']==1_000_000,
             'existing replay guard or compute envelope changed')
        if identity['phase'] in ('worker','bootstrap'):
            need(any(r['epoch']==169 and r['invocation']==identity['iid'] for r in d['active']),
                 'lost executing peer 169 in physical census')
        floor=d['guard_floor']
        matched_floor=armed_floor is None or armed_floor==floor
        fits=matched_floor and min(d['margin'],runtime['ram_margin'])>=0
        runway=dict(runtime,available_home=d['available'],required_home=d['required'],guard_floor=floor,home_margin=d['margin'],
            protected_peer_output={r['unit']:r['overlap_growth'] for r in d['active']},
            protected_143_remaining=d['auxiliaries'].get('fifth_143_preparation',0),drawdown_allowance=0,fits=fits)
        return dict(phase='prestart' if not held else 'held' if armed_floor is None else 'post-guard',
            fits=fits, home_margin=d['margin'], unarmed_home_margin=d['margin'],physical_disk=d,disk_policy=POLICY,
            minimum_guard_floor=floor,selected_guard_floor=floor,arm_cushion=0,ram_margin=runtime['ram_margin'],
            retained170_booking=account['actor']['actor'],runway=runway,epoch169_peer=identity,epoch169_account=scoped.PEER_169,
            epoch167_owner=q['publication167_allocation'].get('owner'),fleet=q['fleet'],provider=q['package'],writer=q['writer'],
            first_drain=packages.reg.DRAIN,second_drain=third.DRAIN,third_drain=fourth.DRAIN,replay_launch_authorized=False,
            archive_publication_authorized=False,resource_credit_bytes=0)
    scoped.screen=screen
    body=third.retry.script('retry_plan.py')
    begin,end=body.index('def fresh_locked('),body.index('def main(')
    fresh=third.once(body[begin:end],'receiver = price_api["retry_receiver"](core)',f'receiver = price_api["{lookup}"](core)')
    exec(compile(fresh,scoped.__file__,'exec'),scoped.__dict__)
    return scoped


def metadata_margin(whole, quote, prefix='horizon-170-fourth-private-'):
    need(whole['hourly170_from_73794079_accounting']['actor']['phase']=='terminal'
         and quote['disk_policy']==POLICY, '170 fixture no longer owns its idle booking')
    # The 8 MiB fixture replaces the full 170 candidate while it holds the operation lock.
    # Return the space above commitments before the common fixture deducts its own 8 MiB.
    # The previous complete native writer trial ran for 144.2 seconds. Limit the
    # private, workerless fixture and bind the charge to its actual PID 1 settings.
    unit = Path(Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]).name
    need(unit.startswith(prefix) and unit.endswith('.service'),
         'physical fixture price requires its own native unit')
    raw = subprocess.check_output(['/usr/bin/systemctl','show','--all','-p',
          'Id,RuntimeMaxUSec,TimeoutStopUSec,KillMode',unit],text=True,timeout=15)
    fields=dict(line.split('=',1) for line in raw.splitlines())
    need(fields==dict(Id=unit,RuntimeMaxUSec='3min',TimeoutStopUSec='5s',KillMode='control-group'),
         'different maximum lifetime for the private metadata fixture')
    d=calculate(whole,candidate=8 << 20,bounded_seconds=185)
    print('Fourth 170 private fixture HOME margin',d['margin'],'at',d['available'],'available',flush=True)

    return d['margin']+d['candidate']
