"""Bind the new epoch 169 attempt to the failed booking and its retained successful bootstrap."""
import checkpoint169_registration as original
import checkpoint169_retry_operator as failed
from checkpoint169_registration import frozen, need, read
from fifth162_retry_packages import INTERFACE as RETRY162
from fifth162_retry_operator import CLOSED as CLOSED162

INTERFACE = dict(path=str(failed.NEW/'INTERFACE_48.json'),sha256='eb5a064188cd74f45872f9dc50bda1fa5a56dad4d89cea477d59b0de2edcb302')


class Route:
    base, pkg, unit = failed.NEW, failed.OP, failed.UNIT
    previous_iid, previous_unit = failed.IID, original.ROUTE.unit


class Contract:
    retry = True
    key, route = failed.KEY, Route
    schema = 'horizon-private-169-checkpoint-73265924-retry-enrollment-v1'

    def __init__(self, interface_sha, failed_sha):
        need(interface_sha==INTERFACE['sha256'] and failed_sha==failed.CLOSED['sha256'],
             'different retry interface or failed terminal')
        self.original, closure = failed.closure()
        self.previous, self.old = self.original.previous, self.original.info
        self.interface = frozen(Route.base/'INTERFACE_48.json')
        self.info = info = read(self.interface)
        scope = read(info['scope'])
        need(self.interface==INTERFACE and info['failed_terminal']==failed.CLOSED and info['prior_interface']==failed.OLD_INTERFACE
             and read(info['failed_attempt'])==closure and scope['failed_attempt']==info['failed_attempt']
             and info['unit']==scope['unit']==Route.unit and info['field']==failed.FIELD
             and info['provider']==frozen(Route.pkg/'deployment-seal-receipt.json')
             and info['reader']==frozen(Route.pkg/'status169.py') and info['previous']==scope['previous']==self.previous
             and info['bootstrap']==self.old['bootstrap'] and info['terminal']==self.old['terminal']
             and info['previous_lease']==self.old['previous_lease'] and info['previous_interface']==self.old['previous_interface']
             and (info['first_slot'],info['last_slot'])==(73_265_925,73_272_879)
             and info['guard']==scope['first_hourly_guard'] and info['gate']==scope['first_hourly_gate']
             and not scope['resource_credit_bytes'] and not scope['canonical_publication_authorized'],
             'different failed checkpoint, replay scope, successful Bank or output custody')
        self.additional = dict(failed=failed.CLOSED,failed_attempt=info['failed_attempt'],prior_interface=failed.OLD_INTERFACE)

    def parents(self, ledger, ready):
        original.parent_registrations(ledger,ready)
        for name, ref in (('fifth162_retry_interface',RETRY162),('fifth162_retry_closed',CLOSED162),
                          (original.KEY+'_interface',failed.OLD_INTERFACE),('third143_guard_retry',ledger['third143_guard_retry'])):
            need(ledger[name]==ready[name]==ref,'different incumbent enrollment '+name)
