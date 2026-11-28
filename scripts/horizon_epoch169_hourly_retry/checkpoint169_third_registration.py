"""Match the third epoch 169 operator, the two distinct failures and the sole 49 GiB compute loan."""
import checkpoint169_third_operator as op
from checkpoint169_registration import frozen,need,read

INTERFACE = dict(path=str(op.NEW/'INTERFACE_48.json'),sha256='27b2e52c968a16bc2f7f79a2313a01b1a94d236de5197bdacdda61183b6441c8')


class Route:
    base,pkg,unit=op.NEW,op.OP,op.UNIT
    previous_iid,previous_unit=op.gate.IID,op.gate.UNIT


class Contract:
    retry=True
    third=True
    key,route=op.KEY,Route
    schema='horizon-private-169-checkpoint-73265924-third-enrollment-v1'

    def __init__(self,interface_sha,predecessor_sha):
        need(interface_sha==INTERFACE['sha256'] and predecessor_sha==op.gate.TERMINAL['sha256'],'different third checkpoint or previous gate')
        second=op.history()
        self.original=second.original
        self.previous,self.old=second.previous,second.info
        self.interface=INTERFACE
        self.info=info=read(INTERFACE)
        scope=read(info['scope'])
        need(frozen(op.NEW/'INTERFACE_48.json')==INTERFACE and info['provider']==frozen(op.OP/'deployment-seal-receipt.json')
             and info['reader']==frozen(op.OP/'status169.py') and info['guard_validation']==op.GUARD_PROOF
             and info['gate']==scope['first_hourly_gate'] and info['guard']==scope['first_hourly_guard']
             and info['unit']==scope['unit']==op.UNIT and info['field']==op.FIELD and info['previous']==scope['previous']==self.previous
             and info['failed_terminal']==op.first.CLOSED and info['closed_retry']==scope['closed_retry']==op.CLOSURE
             and info['retry_terminal']==scope['retry_terminal']==op.gate.TERMINAL and info['retry_interface']==scope['retry_interface']==op.second.INTERFACE
             and info['held_outcome']==frozen(op.OP/'held169_outcome.py') and scope['mounted_seed']==info['mounted_seed']==op.SOURCE2
             and [info[k] for k in ('bootstrap','terminal','first_slot','last_slot','previous_lease')]==
                 [second.info[k] for k in ('bootstrap','terminal','first_slot','last_slot','previous_lease')]
             and not scope['resource_credit_bytes'] and not scope['canonical_publication_authorized'],'third attempt lost a custody binding')
        self.additional=second.additional | dict(closed_retry=op.CLOSURE,retry_terminal=op.gate.TERMINAL,retry_interface=op.second.INTERFACE)

    def parents(self,ledger,ready):
        op.second.Contract.parents(self,ledger,ready)
        need(ledger[op.first.KEY+'_interface']==ready[op.first.KEY+'_interface']==op.second.INTERFACE
             and ledger['closed169_retry']==ready['closed169_retry']==op.CLOSURE,'unregistered preceding gate closure')
