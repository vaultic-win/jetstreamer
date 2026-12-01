"""Bind the private epoch 169 continuation through slot 73,423,877."""
import checkpoint169_after_73417069 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73417069 import GRANT, IID, TERMINAL as TERMINAL_PATH
import registered169_after_73410088 as prior


TERMINAL = dict(path=str(TERMINAL_PATH), sha256="2fb5f7e93682ea971cef0a51a715d9e5cc72324bdf0d666ae6a2cd8bcd0043a9")
KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
PREVIOUS_INTERFACE = "aadd5cc1e20cb189798eef5d8f32c79292bb3d8b1ff46b6f60b46f90469261d1"
PREVIOUS_PACKAGE = "8a9d964a3a8a0e65c477e7a4c222a6d8df890ac5e53f8b712c3b66b88ba8d152"
PREVIOUS_INDEXES = "3da27bd72034b152f0b3a4ff65816c8070821d2c89f42527e6376354e75a811e"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73417069-enrollment-v1"
    after_73417069 = True
    after_73410088 = False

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
