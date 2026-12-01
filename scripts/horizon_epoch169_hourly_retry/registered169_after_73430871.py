"""Bind the private epoch 169 continuation through slot 73,437,750."""
import checkpoint169_after_73430871 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73430871 import GRANT, IID, TERMINAL as TERMINAL_PATH
import registered169_after_73423877 as prior


TERMINAL = dict(path=str(TERMINAL_PATH), sha256="49b6ce1e4ae140f0824094e82e9dac7e4b23e7351bcdecda2a44fbc53cde5cc1")
KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
PREVIOUS_INTERFACE = "5f216a48380fc569b136d25ad63d6892e1b0458591e59aaeb990dbce0573576b"
PREVIOUS_PACKAGE = "0f6c1353e00e36afb44933ee011c5ad5cfad6e2362b7e3b3b284eaba09c6433c"
PREVIOUS_INDEXES = "25a3f62037d2054dd03fa2b55df5f5b700a194dd8517822072c2c9464ceb8a85"
# The bounded writer rehearsal starts after acquisition of the shared operation lock.
QUALIFICATION_RUNTIME = "16min"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73430871-enrollment-v1"
    after_73430871 = True
    after_73423877 = False

    def __init__(self, interface_sha, terminal_sha, *, package_sha, indexes_sha):
        need(terminal_sha == TERMINAL["sha256"], "different predecessor terminal receipt")
        following169_registration.Contract.__init__(self, interface_sha, terminal_sha)
        package = frozen(ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json")
        grant = read(GRANT)
        need(package["sha256"] == package_sha and read(package)["interface"] == self.interface
             and self.previous == TERMINAL == read(op.CUSTODY)["terminal"]
             and self.info["previous_interface"]["sha256"] == PREVIOUS_INTERFACE
             and self.info["previous_grant"] == self.end["grant"] == GRANT
             and self.info["previous_held"] == self.end["held"] == grant["held"]
             and read(self.end["held"])["producer_invocation_id"] == grant["iid"] == IID
             and self.end["private_checkpoint_matched"] and not self.end["canonical_writes"]
             and self.end["archive"]["typed_manifest"]["terminal"]["slot"] == ROUTE.first - 1
             and self.pins["index_qualification"]["sha256"] == PREVIOUS_INDEXES
             and self.additional["held_index_access"]["sha256"] == indexes_sha,
             "different predecessor custody or successor package")

    def parents(self, ledger, ready):
        previous = prior.Contract(PREVIOUS_INTERFACE, prior.TERMINAL["sha256"],
                                  package_sha=PREVIOUS_PACKAGE, indexes_sha=PREVIOUS_INDEXES)
        previous.parents(ledger, ready)
        pins = dict(interface=previous.interface, predecessor=previous.previous,
                    provider=previous.info["provider"], donor=previous.info["previous_lease"],
                    **previous.additional)
        for field, pin in pins.items():
            name = OLD_KEY + "_" + field
            need(ledger[name] == ready[name] == pin, "different previous enrollment " + name)
