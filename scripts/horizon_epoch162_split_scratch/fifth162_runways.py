"""Reconcile the fifth 162 interval with the final 143, 167, 169 and 170 allocations."""
from pathlib import Path

G = 1 << 30
CONTROL = 64 << 20
ROOT = Path('/var/lib/jetstreamer/horizon_runtime_data')
FOURTH = ROOT / 'epoch162-fourth-replay-20261128-v1/split-v1'
SUCCESSOR = ROOT / 'epoch169-from-73259077-20261128-v1/split-v1'
FOURTH_IID = '51a6bb9ffc6940d691d01dfce97aff7a'
SUCCESSOR_IID = '06c73ab4de3142cc861bc9a8415c791c'
LEASE = dict(path=str(FOURTH/'LEASE.json'), sha256='5eef5c4bb7dd2f3bb61203b816f7a1f1a553ca62d9a0dcd578cee851b0b2dd03')
GRANT = dict(path=str(SUCCESSOR/'GRANT.json'), sha256='dd5dc377474ff40a041d0e7d64c291821e40f089d3cab25248c17549b72c01f9')
HELD = dict(path=str(SUCCESSOR/'HELD_OWNER.json'), sha256='ff8a013b7ef69a85a764c48782ab2527850b32a3ed6c00fe2b5bbc84207f4821')
SUCCESSOR_LEASE = dict(path=str(SUCCESSOR/'LEASE.json'), sha256='e9c6102e4f0656140e8c99f8e8646fdd81c4587486c33d28f63647a55ace69e2')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def report169(whole, bound):
    lane = whole['successor_169_accounting']
    owner = lane['owner']
    grant, held, lease = map(bound, (GRANT, HELD, SUCCESSOR_LEASE))
    need(lane['charged'] and lane['writer_enrolled'] and owner
         and owner['phase'] == lane['phase'] and lane['phase'] in ('bootstrap','worker','terminal')
         and owner['invocation_id'] == held['producer_invocation_id'] == grant['iid'] == SUCCESSOR_IID
         and owner['lease'] == SUCCESSOR_LEASE and owner['actor'] == grant['held'] == HELD
         and owner['unit']['Id'] == held['producer_unit'] == lease['unit']
         and owner['guard_plan'] == held['guard_plan'] and lane['enrollment'] == grant['writer']
         and lease['profile'] == grant['profile'] and grant['profile']['combined_ram'] == 49*G
         and not grant['canonical_publication_authorized'], 'different accepted 169 grant, loan or current owner')
    if lane['phase'] != 'terminal':
        need(owner['release'] == GRANT and owner['unit']['InvocationID'] == SUCCESSOR_IID
             and int(owner['unit']['MainPID']) == held['producer_pid'], '169 grant is no longer protecting this producer')
    return dict(phase=lane['phase'], invocation_id=SUCCESSOR_IID, unit=owner['unit']['Id'], held=HELD,
                lease=SUCCESSOR_LEASE, grant=GRANT, guard_plan=owner['guard_plan'], start_intent=held['intent'],
                guard_floor=lane['observed_floor'], remaining_home_and_control=lane['additional_home'],
                resident_bytes=lane['resident_bytes'])


def complete(whole):
    """Finish after the final allocators. Keep their stricter margins, including negative ones."""
    fifth = whole['fifth_162_accounting']
    old = whole['fourth_162_accounting']
    cap = whole['base_169']['native']['fourth162_effective_cap']
    need(old['phase'] == 'terminal' and old['owner']['invocation_id'] == FOURTH_IID
         and old['owner']['lease'] == LEASE and old['remaining_output'] == 3*G
         and old['additional_home'] == 3*G+CONTROL and old['additional_ram'] == old['resident_credit'] == 0
         and cap['selected'] and (cap['previous_producer_max'],cap['producer_max'],cap['guard_max']) == (62*G,54*G,G)
         and cap['replaced_reserved_bytes'] == 8*G and not whole['resource_credit_bytes']
         and whole['private_verification167'] and whole['original_172_accounting']['retained_home_cap'] == 288*G
         and whole['adjacent_hourly170_accounting']['additional_home'] == whole['adjacent_hourly170_accounting']['additional_ram'] == 0,
         'lost preceding image, compact loan or incumbent reservations')
    raw = whole['base_169']['native']['raw']
    original = whole['epoch143_remaining_replay_home']
    dormant = (whole.get('epoch143_dormant_tree') or {}).get('physical_bytes',0)
    need(0 <= original <= 64*G and original+dormant == raw['guarded_hourly_remaining'], 'changed original 143 reservation')
    # Earlier providers reconcile the publication allocation before the third 143 and scanner allocate.
    sibling = whole['epoch143_protected_sibling_floor']
    whole['epoch143_protected_runway_required_home'] = max(whole['epoch143_protected_runway_required_home'],
                                                          whole['required_home'],sibling+original)
    third = whole['third_hourly_143_accounting']
    runway143, floor143 = original, whole.get('epoch143_installed_guard_floor') or 0
    if third['charged']:
        runway143 = third['remaining_runway']
        need(0 <= runway143 <= 60*G and third['current_tree']+runway143 == 60*G
             and not third['resource_credit_bytes'], 'different third 143 reservation')
        floor143 = max(floor143,third['minimum_sibling_floor'])
    successor = whole['successor_169_accounting']
    runway169 = successor['remaining_output'] if successor['charged'] and successor['phase'] != 'terminal' else 0
    need(all(whole[k]['phase'] == 'terminal' for k in ('adjacent_169_accounting','next_169_accounting'))
         and 0 <= runway169 <= 4*G, 'overlapping 169 claims')
    hourly = whole['after_floor170_accounting']
    runway170 = hourly['home_growth'] if hourly['replacement_selected'] else whole['after_ram170_accounting']['home_growth_bytes']
    need(runway170 in (8*G,36*G) and not whole['next_hourly170_accounting']['resident_credit']
         and whole['next_hourly170_accounting']['actor']['phase'] == 'terminal', 'changed 170 replacement')
    remaining = fifth['remaining_output'] if fifth['charged'] and fifth['phase'] != 'terminal' else 0
    need(0 <= remaining <= 3*G and fifth['additional_ram'] == fifth['additional_cpu'] == 0,
         'changed fifth 162 producer booking')
    growth = runway143+runway169+runway170+remaining
    floor = max(9_470_567_509_909,raw['guard_floor'],floor143,
                whole['guard_floor']-runway143-runway169-runway170,whole['required_home']-growth,
                sibling-runway169-runway170-remaining,*whole['observed_sibling_guard_floors'])
    required = max(whole['required_home'], whole['epoch143_protected_runway_required_home'],
                   *(v for k,v in whole.items() if k.endswith('_joint_guard_requirement')),floor+growth)
    whole['fifth162_simultaneous_runways'] = dict(epoch143=runway143,epoch162=remaining,epoch169=runway169,
                                                  epoch170=runway170,total=growth,minimum_floor=floor)
    if fifth['charged'] and fifth['phase'] != 'terminal':
        whole['fifth162_joint_guard_requirement'] = required
        whole['home_margin'] = min(whole['home_margin'],whole['available_home']-required)
        whole['fits'] = whole['fits'] and whole['home_margin'] >= 0
    return whole
