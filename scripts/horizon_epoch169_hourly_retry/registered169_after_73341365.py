"""Register the 73,341,366–73,348,190 checkpoint on the current shared price and writer."""
from pathlib import Path

import checkpoint169_after_73341365 as op
import following169_registration
import registered169_after_73334571 as prior
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
EIGHTH_INTERFACE = "8ebef792ec564e16ad2cf59115de63975ad954ee8704dbcce3e3a9296e5442cb"
EIGHTH_TERMINAL = "df19653326d48ae163cca4f17c69fa49eaefb2f21f937dd8c1f78115ed6074c5"
EIGHTH_PRIOR_TERMINAL = "e1223d5a8bc8f241fc9ff981e6adcbf03cdbb7356a8295dea2112aa573cfd4e9"
EIGHTH_PACKAGE = "d294c9c820f46b1f9e12438049b8412c115a0be95645647036d00f89f7d769e2"
EIGHTH_INDEXES = "679c4aba0e54b6e23f5eedb823e1778a280d15bb3741c674819cd7e44d99416c"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73341365-enrollment-v1"
    after_73341365 = True

    def __init__(self, interface_sha, terminal_sha, *, package_sha, indexes_sha):
        need(terminal_sha == EIGHTH_TERMINAL, "different eighth terminal receipt")
        following169_registration.Contract.__init__(self, interface_sha, terminal_sha)
        package = frozen(ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json")
        need(package["sha256"] == package_sha and read(package)["interface"] == self.interface
             and self.previous == read(op.CUSTODY)["terminal"] and self.info["previous_interface"]["sha256"] == EIGHTH_INTERFACE
             and self.pins["index_qualification"]["sha256"] == EIGHTH_INDEXES
             and self.additional["held_index_access"]["sha256"] == indexes_sha, "different checkpoint package or index custody")

    def parents(self, ledger, ready):
        eighth = prior.Contract(EIGHTH_INTERFACE, EIGHTH_PRIOR_TERMINAL, package_sha=EIGHTH_PACKAGE, indexes_sha=EIGHTH_INDEXES)
        eighth.parents(ledger, ready)
        pins = dict(interface=eighth.interface, predecessor=eighth.previous, provider=eighth.info["provider"],
                    donor=eighth.info["previous_lease"], **eighth.additional)
        for suffix, pin in pins.items():
            key = OLD_KEY + "_" + suffix
            need(ledger[key] == ready[key] == pin, "different eighth registration " + suffix)
        for prefix in ("thirteenth162", "fourteenth162"):
            if prefix + "_interface" not in ledger and prefix + "_interface" not in ready:
                continue
            for field in ("interface", "indexes", "predecessor"):
                key = prefix+"_"+field
                pin = ready[key]
                need(ledger[key] == pin == frozen(Path(pin["path"])), "different 162 registration " + key)
            info = read(ready[prefix+"_interface"])
            need(ready[prefix+"_provider"] == info["provider"] and ready[prefix+"_reader"]["sha256"] == info["reader"]["sha256"],
                 "different 162 writer enrollment")
