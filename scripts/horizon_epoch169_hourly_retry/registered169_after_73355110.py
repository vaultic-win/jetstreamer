"""Register slots 73,355,111–73,361,960 after the exact tenth epoch 169 closure."""
from pathlib import Path

import checkpoint169_after_73355110 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73355110 import GRANT, IID
import registered169_after_73348190 as prior

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
TENTH_INTERFACE = "25583c7b70762b87c7330bc8893e319548eb7ae6fc33053258fafabe0930203d"
TENTH_PACKAGE = "f8e1bbe33db09c950f585da9836613e54416e4bf177e7edcb4ab6c39c90b7260"
TENTH_INDEXES = "44cbf0b45d33797b9ab57e9218615b63ab835b1f910ea1658db2481f1ef8603c"
TENTH_TERMINAL = "5bb5173e708227c68f09dab35b6f8f4b4060b252531743268db1096413b0d250"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73355110-enrollment-v1"
    after_73355110 = True

    def __init__(self, interface_sha, terminal_sha, *, package_sha, indexes_sha):
        need(terminal_sha == TENTH_TERMINAL, "different tenth terminal receipt")
        following169_registration.Contract.__init__(self, interface_sha, terminal_sha)
        package = frozen(ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json")
        grant = read(GRANT)
        need(package["sha256"] == package_sha and read(package)["interface"] == self.interface
             and self.previous["sha256"] == terminal_sha and self.previous == read(op.CUSTODY)["terminal"]
             and self.info["previous_interface"]["sha256"] == TENTH_INTERFACE
             and self.info["previous_grant"] == self.end["grant"] == GRANT
             and self.info["previous_held"] == self.end["held"] == grant["held"]
             and read(self.end["held"])["producer_invocation_id"] == grant["iid"] == IID
             and self.end["private_checkpoint_matched"] and not self.end["canonical_writes"]
             and self.end["archive"]["typed_manifest"]["terminal"]["slot"] == 73_355_110
             and self.pins["index_qualification"]["sha256"] == TENTH_INDEXES
             and self.additional["held_index_access"]["sha256"] == indexes_sha,
             "different tenth release or closure, eleventh package or held index custody")

    def parents(self, ledger, ready):
        tenth = prior.Contract(TENTH_INTERFACE, prior.NINTH_TERMINAL,
                               package_sha=TENTH_PACKAGE, indexes_sha=TENTH_INDEXES)
        tenth.parents(ledger, ready)
        pins = dict(interface=tenth.interface, predecessor=tenth.previous, provider=tenth.info["provider"],
                    donor=tenth.info["previous_lease"], **tenth.additional)
        for suffix, pin in pins.items():
            name = OLD_KEY + "_" + suffix
            need(ledger[name] == ready[name] == pin, "different tenth enrollment " + suffix)
        self.siblings(ledger, ready)

    @staticmethod
    def siblings(ledger, ready):
        for prefix in ("fifteenth162", "sixteenth162"):
            if prefix + "_interface" not in ledger and prefix + "_interface" not in ready:
                need(prefix != "fifteenth162", "missing fifteenth 162 enrollment")
                continue
            for field in ("interface", "indexes", "predecessor"):
                name = prefix + "_" + field
                pin = ready[name]
                need(ledger[name] == pin == frozen(Path(pin["path"])), "different sibling registration " + name)
            info = read(ready[prefix + "_interface"])
            need(ready[prefix + "_provider"] == info["provider"]
                 and ready[prefix + "_reader"]["sha256"] == info["reader"]["sha256"],
                 "different sibling writer enrollment " + prefix)
        for name in ("seventh_hourly143_contract", "seventh_hourly143_operator"):
            if name in ledger or name in ready:
                pin = ready[name]
                need(ledger[name] == pin == frozen(Path(pin["path"])), "different sibling registration " + name)
