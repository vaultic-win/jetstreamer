"""Bind the 73,300,335 checkpoint and preserve the P74/V105 lineage across sibling handoffs."""
from pathlib import Path

import checkpoint169_after_73300335 as op
import following169_registration
import registered169_after_73293577 as prior
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
INTERFACE_SHA = "2c760f6ce36ba2b9d5b5ea764a3575c29dc4b36593e6dd76bf350a5f9a459454"
TERMINAL_SHA = "6a6e4b4f928394ce51516b6c35ed7ec307334649de30acdba3c0b7418c993a05"
PACKAGE_SHA = "ea375d84ac393806e8522b26a413697ca3a6f932f814871e1f0aa07b3b29b322"
INDEX_SHA = "8c34cc0f9a6c891662eb17f2c1cf9d2bcb3169a6902f1bc707f0872b328b2017"
PRIOR_INDEX_SHA = "7e8a1dc2098e61333a144daacc4d7f461610c3412e9abbc8f92356c1f1bfdbbb"
price_target = prior.price_target
writer_target = prior.writer_target


class Contract(following169_registration.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73300335-enrollment-v1"
    after_73293577 = True
    after_73300335 = True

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
        for suffix in ("interface", "indexes", "predecessor"):
            field = "ninth162_" + suffix
            need(ledger[field] == ready[field] == frozen(Path(ready[field]["path"])),
                 "parent price and writer differ on " + field)
