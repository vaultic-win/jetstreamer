"""Register slots 73,361,961–73,368,852 after the exact eleventh epoch 169 closure."""
import checkpoint169_after_73361960 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73361960 import GRANT, IID
import registered169_after_73355110 as prior

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
ELEVENTH_INTERFACE = "c1078566d945dbaf6e43416f5d62678ada7f6da1bf201c878dfe32ec0707d120"
ELEVENTH_PACKAGE = "bdcb0b2fb4d00fb8ade3d78ed971c0fed294620f6c797b83e3e899337f7c34b1"
ELEVENTH_INDEXES = "1595303976f313a0183eb21a72f7b63b5854364676898b09bf8d51af10086f38"
ELEVENTH_TERMINAL = "44de0357049b8d4a9860eb2e5ead76fcfafd94d2b8fc8691e395c3ded5152417"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73361960-enrollment-v1"
    after_73361960 = True

    def __init__(self, interface_sha, terminal_sha, *, package_sha, indexes_sha):
        need(terminal_sha == ELEVENTH_TERMINAL, "different eleventh terminal receipt")
        following169_registration.Contract.__init__(self, interface_sha, terminal_sha)
        package = frozen(ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json")
        grant = read(GRANT)
        need(package["sha256"] == package_sha and read(package)["interface"] == self.interface
             and self.previous["sha256"] == terminal_sha and self.previous == read(op.CUSTODY)["terminal"]
             and self.info["previous_interface"]["sha256"] == ELEVENTH_INTERFACE
             and self.info["previous_grant"] == self.end["grant"] == GRANT
             and self.info["previous_held"] == self.end["held"] == grant["held"]
             and read(self.end["held"])["producer_invocation_id"] == grant["iid"] == IID
             and self.end["private_checkpoint_matched"] and not self.end["canonical_writes"]
             and self.end["archive"]["typed_manifest"]["terminal"]["slot"] == 73_361_960
             and self.pins["index_qualification"]["sha256"] == ELEVENTH_INDEXES
             and self.additional["held_index_access"]["sha256"] == indexes_sha,
             "different eleventh release or closure, twelfth package or held index custody")

    def parents(self, ledger, ready):
        eleventh = prior.Contract(ELEVENTH_INTERFACE, prior.TENTH_TERMINAL,
                               package_sha=ELEVENTH_PACKAGE, indexes_sha=ELEVENTH_INDEXES)
        eleventh.parents(ledger, ready)
        pins = dict(interface=eleventh.interface, predecessor=eleventh.previous, provider=eleventh.info["provider"],
                    donor=eleventh.info["previous_lease"], **eleventh.additional)
        for suffix, pin in pins.items():
            name = OLD_KEY + "_" + suffix
            need(ledger[name] == ready[name] == pin, "different eleventh enrollment " + suffix)
