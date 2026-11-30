"""Bind the 73,334,571 checkpoint and preserve independent bookings across sibling handoffs."""
from pathlib import Path

import checkpoint169_after_73334571 as op
import following169_registration
import registered169_after_73327837 as prior
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
PRIOR_INDEX_SHA = prior.INDEX_SHA
price_target = prior.price_target
writer_target = prior.writer_target


class Contract(following169_registration.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73334571-enrollment-v1"
    after_73293577 = True
    after_73300335 = True
    after_73307237 = True
    after_73314141 = True
    after_73320933 = True
    after_73327837 = True
    after_73334571 = True

    def __init__(self, interface_sha, terminal_sha, *, package_sha, indexes_sha):
        super().__init__(interface_sha, terminal_sha)
        complete = frozen(ROUTE.base/"PRIVATE_PACKAGE_COMPLETE.json")
        need(complete["sha256"] == package_sha and read(complete)["interface"] == self.interface and
             self.previous == read(op.CUSTODY)["terminal"] and self.info["previous_interface"]["sha256"] == prior.INTERFACE_SHA and
             self.pins["index_qualification"]["sha256"] == PRIOR_INDEX_SHA and
             self.additional["held_index_access"]["sha256"] == indexes_sha, "different private package or earlier custody")

    def parents(self, ledger, ready):
        predecessor = prior.Contract()
        from thirteenth162_turnover import siblings
        siblings(ledger, ready)
        # The preceding operator registered the original publisher. Its successor
        # carries that original bundle alongside the currently qualified reader.
        historic = dict(ready, publication167=ready.get("publication167_original",ready["publication167"]))
        predecessor.parents(ledger, historic)
        pins = dict(interface=predecessor.interface, predecessor=predecessor.previous, provider=predecessor.info["provider"],
                    donor=predecessor.info["previous_lease"], **predecessor.additional)
        for field, expected in pins.items():
            name = OLD_KEY + "_" + field
            need(ledger[name] == ready[name] == expected, "changed preceding 169 " + field)
        need(ready["hourly170_from_73794079_third_interface"] and ready["hourly170_from_73794079_third_drain"],
             "missing registered 170 retry")
        for ordinal in ("twelfth", "thirteenth"):
            prefix = ordinal+"162_"
            if prefix+"interface" not in ledger and prefix+"interface" not in ready:
                continue
            for field in ("interface","indexes","predecessor"):
                pin = ready[prefix+field]
                need(ledger[prefix+field] == pin == frozen(Path(pin["path"])), "changed registered 162 "+field)
            sibling = read(ready[prefix+"interface"])
            need(ready[prefix+"provider"] == sibling["provider"] and
                 ready[prefix+"reader"]["sha256"] == sibling["reader"]["sha256"], "changed registered 162 provider or reader")
