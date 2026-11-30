"""Bind the 73,320,933 checkpoint and preserve independent bookings across sibling handoffs."""
from pathlib import Path

import checkpoint169_after_73320933 as op
import following169_registration
import registered169_after_73314141 as prior
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
INTERFACE_SHA = "cde57a52e32f2f8c1abf7c4fbccb47b24d8e619e11f765d18eb367492729d5af"
TERMINAL_SHA = "aebf0c00bf92d063b53942610f12d61cef69114399a8501bed83027485a4d6dc"
PACKAGE_SHA = "9eaf15a47fdc1534352cd547c4a9f1fcbbfd56c68d04f6c0f21e4e0d89c803f7"
INDEX_SHA = "f5ac1759d3b9c9e13bf319664c823838b1211459c9eed627cb22e3df9a0359a5"
PRIOR_INDEX_SHA = "e4fe54870562905e72478bd5c0f18af100502a89f7e3a31f22c78551afd790a9"
price_target = prior.price_target
writer_target = prior.writer_target


class Contract(following169_registration.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73320933-enrollment-v1"
    after_73293577 = True
    after_73300335 = True
    after_73307237 = True
    after_73314141 = True
    after_73320933 = True

    def __init__(self, interface_sha=INTERFACE_SHA, terminal_sha=TERMINAL_SHA):
        need((interface_sha, terminal_sha) == (INTERFACE_SHA, TERMINAL_SHA), "different interface or terminal")
        super().__init__(interface_sha, terminal_sha)
        complete = frozen(ROUTE.base/"PRIVATE_PACKAGE_COMPLETE.json")
        need(complete["sha256"] == PACKAGE_SHA and read(complete)["interface"] == self.interface and
             self.previous == read(op.CUSTODY)["terminal"] and self.info["previous_interface"]["sha256"] == prior.INTERFACE_SHA and
             self.pins["index_qualification"]["sha256"] == PRIOR_INDEX_SHA and
             self.additional["held_index_access"]["sha256"] == INDEX_SHA, "different private package or earlier custody")

    def parents(self, ledger, ready):
        predecessor = prior.Contract()
        predecessor.parents(ledger, ready)
        pins = dict(interface=predecessor.interface, predecessor=predecessor.previous, provider=predecessor.info["provider"],
                    donor=predecessor.info["previous_lease"], **predecessor.additional)
        for field, expected in pins.items():
            name = OLD_KEY + "_" + field
            need(ledger[name] == ready[name] == expected, "changed preceding 169 " + field)
        need(ready["hourly170_from_73794079_third_interface"] and ready["hourly170_from_73794079_third_drain"],
             "missing registered 170 retry")
        if "eleventh162_interface" in ledger or "eleventh162_interface" in ready:
            for key in ("eleventh162_interface", "eleventh162_indexes", "eleventh162_predecessor"):
                need(ledger[key] == ready[key] == frozen(Path(ready[key]["path"])),
                     "different eleventh 162 enrollment")
            sibling = read(ready["eleventh162_interface"])
            need(ready["eleventh162_provider"] == sibling["provider"] and
                 ready["eleventh162_reader"]["sha256"] == sibling["reader"]["sha256"],
                 "different eleventh 162 provider or cadence reader")
