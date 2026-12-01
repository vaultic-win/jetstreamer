"""Bind the private epoch 169 continuation through slot 73,410,088."""
import checkpoint169_after_73403037 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73403037 import GRANT, IID, TERMINAL as TERMINAL_PATH
import registered169_after_73396174 as prior


TERMINAL = dict(path=str(TERMINAL_PATH), sha256="e3c1f242590ce96e6d1504f336803e637bd04db8531c6bc99556a7d4542f98fd")
KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
PREVIOUS_INTERFACE = "fea8fd9ba318eeb01b72777ad87653cf72bbbd2f33628563c6316e75c137aa23"
PREVIOUS_PACKAGE = "a16e366f86020bd13757024f9712e3f062d68178e8fe9dc7fdbe43919e0e0d7f"
PREVIOUS_INDEXES = "5c21fbc824844b26686acee98437e191dcb40c2b2d3781e774ebebd42eb22ea2"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73403037-enrollment-v1"
    after_73403037 = True
    after_73396174 = False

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
