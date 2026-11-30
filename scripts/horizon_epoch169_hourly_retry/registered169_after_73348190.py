"""Register the checkpoint from slot 73,348,191 through 73,355,110 after the ninth guarded replay."""
from pathlib import Path

import checkpoint169_after_73348190 as op
import following169_registration
import registered169_after_73341365 as prior
from checkpoint169_registration import frozen, need, read
from input169_after_73348190 import GRANT, IID

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
NINTH_TERMINAL = "b4031ec4ab073a26b9538a7f36146b8b351b59d1ab523021edb554fee6c7c4d6"
NINTH_INTERFACE = "5925feb8a81eb3786eee68c7141cb44bf83e7b0568d484af676e8279ae79e22f"
NINTH_PACKAGE = "5b13e43f63092c2376e8b923fe634b05be4706f8249080f7e5654e641835a478"
NINTH_INDEXES = "95e24a279bbc949a49ffc50a11b790c7d0d1bc30ed4715625223e2031db6dfef"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73348190-enrollment-v1"
    after_73348190 = True

    def __init__(self, interface_sha, terminal_sha, *, package_sha, indexes_sha):
        need(terminal_sha == NINTH_TERMINAL, "different ninth terminal receipt")
        following169_registration.Contract.__init__(self, interface_sha, terminal_sha)
        package = frozen(ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json")
        need(package["sha256"] == package_sha and read(package)["interface"] == self.interface
             and self.previous["sha256"] == terminal_sha and self.previous == read(op.CUSTODY)["terminal"]
             and self.info["previous_interface"]["sha256"] == NINTH_INTERFACE
             and self.info["previous_grant"] == self.end["grant"] == GRANT
             and self.info["previous_held"] == self.end["held"] == read(GRANT)["held"]
             and read(self.end["held"])["producer_invocation_id"] == read(GRANT)["iid"] == IID
             and self.end["private_checkpoint_matched"] and not self.end["canonical_writes"]
             and self.end["archive"]["typed_manifest"]["terminal"]["slot"] == 73_348_190
             and self.pins["index_qualification"]["sha256"] == NINTH_INDEXES
             and self.additional["held_index_access"]["sha256"] == indexes_sha,
             "different ninth release, closure, tenth package or index custody")

    def parents(self, ledger, ready):
        ninth = prior.Contract(NINTH_INTERFACE, prior.EIGHTH_TERMINAL, package_sha=NINTH_PACKAGE, indexes_sha=NINTH_INDEXES)
        ninth.parents(ledger, ready)
        pins = dict(interface=ninth.interface, predecessor=ninth.previous, provider=ninth.info["provider"],
                    donor=ninth.info["previous_lease"], **ninth.additional)
        for suffix, pin in pins.items():
            name = OLD_KEY + "_" + suffix
            need(ledger[name] == ready[name] == pin, "different ninth enrollment " + suffix)
        # A sixth 143 or another 170 window may have enrolled since the ninth release.
        names = {name for name in ledger.keys() | ready.keys()
                 if name in ("sixth_hourly143_contract", "sixth_hourly143_operator")
                 or name.startswith("hourly170_from_") and name.endswith("_interface")}
        for name in names:
            pin = ready[name]
            need(ledger[name] == pin == frozen(Path(pin["path"])), "different sibling registration " + name)
