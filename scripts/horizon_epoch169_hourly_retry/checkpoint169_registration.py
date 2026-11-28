"""Bind the next 169 registration to its sealed operator, predecessor and parent packages."""
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'horizon_epoch162_split_scratch')]
import checkpoint169_operator as operator
import fifth162_turnover as shared
from following_prepare import need, read, reference
from stage_adjacent_hourly170 import frozen

ROUTE = operator.Checkpoint
KEY = ROUTE.writer_key
ACCOUNT = ROUTE.accounting_key
PREPARATION = '518949885327ff5e5de2fef816d8bac27cc5b0d3ca12819b3ffa65f8902568db'
SCHEMA = 'horizon-private-169-checkpoint-73265924-enrollment-v1'
PRICE_SCHEMA = 'horizon-169-checkpoint-73265924-fleet-price-v1'


class Contract:
    retry = False
    route, key, schema = ROUTE, KEY, SCHEMA
    additional = {}

    def parents(self, ledger, ready):
        parent_registrations(ledger,ready)

    def __init__(self, interface_sha, terminal_sha):
        for digest in (interface_sha, terminal_sha):
            need(re.fullmatch('[0-9a-f]{64}', digest), 'supply the sealed interface and predecessor terminal SHA-256')
        route = ROUTE(PREPARATION, terminal_sha)
        self.old, old_scope, self.end, manifest = route.history()
        self.interface = frozen(ROUTE.base/'INTERFACE_48.json')
        self.previous = frozen(ROUTE.previous_root/'split-v1/TERMINAL.json')
        self.info = read(self.interface)
        info = self.info
        scope = read(info['scope'])
        need(self.interface['sha256'] == interface_sha and self.previous == route.terminal == info['previous'] == scope['previous']
             and info['previous_interface'] == scope['previous_interface'] == operator.PREVIOUS_INTERFACE
             and info['previous_held'] == operator.HELD and info['previous_grant'] == operator.GRANT
             and info['previous_lease'] == operator.LEASE and scope['previous_manifest_sha256'] == self.end['archive']['manifest_sha256']
             and info['provider'] == frozen(ROUTE.pkg/'deployment-seal-receipt.json')
             and info['reader'] == frozen(ROUTE.pkg/'status169.py') and info['guard_validation'] == operator.GUARD
             and info['field'] == ROUTE.field and info['unit'] == scope['unit'] == ROUTE.unit
             and (info['first_slot'],info['last_slot'],scope['position_count']) == (ROUTE.first,ROUTE.last,6955)
             and scope['bootstrap']['verified_local_custody'] == route.custody and scope['terminal']['witness'] == route.banks[1]
             and old_scope['terminal']['witness'] == scope['bootstrap']['witness']
             and scope['previous_bank'] == manifest['terminal'] and not scope['resource_credit_bytes']
             and not scope['canonical_publication_authorized'], 'different 169 checkpoint, private custody, or native operator')


def renamed(text, substitutions):
    """Replace names simultaneously, including when a new name is another inherited name."""
    for old in substitutions:
        need(old in text, 'missing inherited binding '+old)
    pattern = '|'.join(re.escape(name) for name in sorted(substitutions,key=len,reverse=True))
    return re.sub(pattern,lambda match: substitutions[match[0]],text)


def parent_registrations(ledger, ready):
    need(ledger['successor169_interface'] == ready['successor169_interface'] == operator.PREVIOUS_INTERFACE
         and ledger['fifth162_interface'] == ready['fifth162_interface'] == shared.price.INTERFACE
         and ledger['fifth162_previous'] == ready['fifth162_predecessor'] == shared.price.PREVIOUS
         and ledger['adjacent_hourly170_interface'] == ready['adjacent_hourly170_interface']
         and ledger['next_hourly170_interface'] == ready['next_hourly170_interface']
         and ledger['third143_contract_sha256'] == ready['third_hourly143_contract']['sha256']
         and ledger['private_scan_167'] and ready['publication168'] and ledger['publication168_admission'],
         'parent writer and price do not contain the same 143, 162, 167, 168, 169 and 170 owners')


def json_bytes(document):
    return (json.dumps(document,indent=2,sort_keys=True)+'\n').encode()
