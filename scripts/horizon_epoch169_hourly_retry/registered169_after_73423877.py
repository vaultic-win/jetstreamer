"""Bind the private epoch 169 continuation through slot 73,430,871."""
import checkpoint169_after_73423877 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73423877 import GRANT, IID, TERMINAL as TERMINAL_PATH
import registered169_after_73417069 as prior


TERMINAL = dict(path=str(TERMINAL_PATH), sha256="96b1bddbc9c600dc304c289635bf0da40229e0c6f3d71a5f6a9ca3bdef7cfc11")
KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
PREVIOUS_INTERFACE = "0a35ccb1f9a1a0582fdcc69db4b4d32004531f1b3a2331b5271fa9c1b07ce42f"
PREVIOUS_PACKAGE = "ed8a790e8ff9d049bbde4dd65d7af8ae9db201e8face10315c931d326fec7e44"
PREVIOUS_INDEXES = "121dab1de5aa0c94ca4fe82854d7371d83833e62744a9925d2f48f687654fcb1"
# The bounded writer rehearsal starts after acquisition of the shared operation lock.
QUALIFICATION_RUNTIME = "16min"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73423877-enrollment-v1"
    after_73423877 = True
    after_73417069 = False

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
