"""Bind the 73,327,837 checkpoint and preserve independent bookings across sibling handoffs."""
from pathlib import Path

import checkpoint169_after_73327837 as op
import following169_registration
import registered169_after_73320933 as prior
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
INTERFACE_SHA = "c106bf35642ba09f720b4d1ed52a1856772479f6435e19fa8646a509ca31087a"
TERMINAL_SHA = "ab777ac4b156165ee26e4f2b1e81948c5319497c8ed56687b0caad3b89d6b432"
PACKAGE_SHA = "3516d4220e9d09acad659462770b2353861e79f653428526a4d67c87acda894e"
INDEX_SHA = "509812451ea8d5b60b3602d4767cb32a0d5a9c394ada8abc40d38833bbc5d479"
PRIOR_INDEX_SHA = prior.INDEX_SHA
price_target = prior.price_target
writer_target = prior.writer_target


class Contract(following169_registration.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73327837-enrollment-v1"
    after_73293577 = True
    after_73300335 = True
    after_73307237 = True
    after_73314141 = True
    after_73320933 = True
    after_73327837 = True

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
        if "twelfth162_interface" in ledger or "twelfth162_interface" in ready:
            for key in ("twelfth162_interface", "twelfth162_indexes", "twelfth162_predecessor"):
                need(ledger[key] == ready[key] == frozen(Path(ready[key]["path"])),
                     "different twelfth 162 enrollment")
            sibling = read(ready["twelfth162_interface"])
            need(ready["twelfth162_provider"] == sibling["provider"] and
                 ready["twelfth162_reader"]["sha256"] == sibling["reader"]["sha256"],
                 "different twelfth 162 provider or cadence reader")
