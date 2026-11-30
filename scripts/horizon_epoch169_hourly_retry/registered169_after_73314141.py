"""Bind the 73,314,141 checkpoint and preserve independent bookings across sibling handoffs."""
from pathlib import Path

import checkpoint169_after_73314141 as op
import following169_registration
import registered169_after_73307237 as prior
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
INTERFACE_SHA = "a14f0e9adb524ffc900c34ed17e03431aec708f559011cd7cee730547ecb8474"
TERMINAL_SHA = "c183619ab8b2201d29254e587b8cd155591a1c5dac947c0fee2c43fcc287bc51"
PACKAGE_SHA = "3687cc123c595bc700070b5008679f2867ffce01a500ecc29b6f94c41c00dce4"
INDEX_SHA = "e4fe54870562905e72478bd5c0f18af100502a89f7e3a31f22c78551afd790a9"
PRIOR_INDEX_SHA = "b95d78dbd0506ca5bf64e91ac82e1bd0c66025c417f3e4587e4722807118e5ef"
price_target = prior.price_target
writer_target = prior.writer_target


class Contract(following169_registration.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73314141-enrollment-v1"
    after_73293577 = True
    after_73300335 = True
    after_73307237 = True
    after_73314141 = True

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
        for key in ("tenth162_interface", "tenth162_indexes", "tenth162_predecessor"):
            need(ledger[key] == ready[key] == frozen(Path(ready[key]["path"])),
                 "different tenth 162 enrollment")
