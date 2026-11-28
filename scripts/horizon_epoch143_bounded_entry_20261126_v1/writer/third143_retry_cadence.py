"""Retry observer additions to the deployed third-hourly epoch 143 adapter."""
from copy import copy
from types import SimpleNamespace
import third143_guard as telemetry

RETRY_PROFILE = copy(PROFILE)
RETRY_PROFILE.base = telemetry.RETRY
RETRY_PROFILE.gate = PROFILE.base / 'tools-v1/hold-143'
RETRY_PROFILE.guard_directory = telemetry.RECEIPTS


def current_profile():
    return RETRY_PROFILE if (telemetry.RETRY/'HELD_OWNER.json').exists() else PROFILE


def census(context, parent):
    scope = telemetry.scope_data(telemetry.immutable, RETRY_SCOPE)
    if current_profile() is PROFILE:
        row = original_census(context, parent)
        need(row and row['phase'] == 'terminal' and row['held_owner'] == scope['history']['receipts']['owner']
             and row['native_terminal']['cursor'] == scope['terminal_evidence'][PROFILE.unit]['__CURSOR'],
             'different original third 143 terminal')
        return row
    actor_ref = bound(RETRY_PROFILE.base/'HELD_OWNER.json')
    actor = checked(actor_ref)
    booking = checked(actor['booking'])
    need(actor['retry_scope'] == booking['retry_scope'] == RETRY_SCOPE and actor['first_guard_inode']
         and actor['producer_invocation_id'] != telemetry.OLD_IID and actor['first_guard'] != scope['history']['first_guard']
         and actor['contract'] == booking['contract'] == PROFILE.contract
         and actor['closure'] == booking['closure'] == checked(PROFILE.contract)['prefix_acceptance'],
         'foreign epoch 143 retry actor or booking')
    old = context.fleet.get(PROFILE.field)
    if old and old['held_owner'] == actor_ref:
        need(old['retained_postguard_refusal'] == RETRY_SCOPE, 'retry lost its predecessor')
    else:
        need(not old or old['held_owner'] == scope['history']['receipts']['owner'] and old['phase'] == 'terminal'
             and old['native_terminal']['cursor'] == scope['terminal_evidence'][PROFILE.unit]['__CURSOR'],
             'foreign epoch 143 predecessor on the signed fleet')
        head = booking['fleet']
        need(checked(head) == context.fleet and getattr(context,'fleet_ref',head) == head,
             'unrecorded retry names another fleet')
        previous_fleet = dict(context.fleet)
        previous_fleet.pop(PROFILE.field, None)
        context = SimpleNamespace(fleet=previous_fleet, fleet_ref=head, sample_ref=context.sample_ref)
    row = observe(context, RETRY_PROFILE)
    predecessor(checked(PROFILE.contract), parent)
    recheck(parent, previous.PROFILE)
    return dict(row, retained_postguard_refusal=RETRY_SCOPE)
