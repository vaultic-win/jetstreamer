"""Bind the 73,307,237 checkpoint and preserve independent bookings across sibling handoffs."""
from pathlib import Path

import checkpoint169_after_73307237 as op
import following169_registration
import registered169_after_73300335 as prior
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
INTERFACE_SHA = "57de805a6165e0ca70c0759e4bc47f508c82f98f09d2db0f10c75d987fcd9bd5"
TERMINAL_SHA = "7521ee2d24d7342239e584c9063101384e78b521c0c110ac6ce36c49740109e6"
PACKAGE_SHA = "8c11a1475cc96ce9da138fe9d7a333f8dc30decabb966d8cdacb7beff02ad280"
INDEX_SHA = "b95d78dbd0506ca5bf64e91ac82e1bd0c66025c417f3e4587e4722807118e5ef"
PRIOR_INDEX_SHA = "8c34cc0f9a6c891662eb17f2c1cf9d2bcb3169a6902f1bc707f0872b328b2017"
price_target = prior.price_target
writer_target = prior.writer_target


class Contract(following169_registration.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73307237-enrollment-v1"
    after_73293577 = True
    after_73300335 = True
    after_73307237 = True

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
        for key in ("ninth162_interface", "ninth162_indexes", "ninth162_predecessor"):
            need(ledger[key] == ready[key] == frozen(Path(ready[key]["path"])),
                 "different ninth 162 enrollment")
