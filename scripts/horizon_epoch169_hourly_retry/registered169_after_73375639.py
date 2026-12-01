"""Register the next epoch 169 replay after its independently closed checkpoint."""
import checkpoint169_after_73375639 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73375639 import GRANT, IID, TERMINAL
import registered169_after_73368852 as prior

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
PREVIOUS_INTERFACE = "088cbd657b75b96c6ad9805d28a0a426f1de624dcdb6aa3bf4f6dda2945294fb"
PREVIOUS_PACKAGE = "8c8063c8ac3a1576325999067180f69918ddc4ecfdd507507620574ab987284c"
PREVIOUS_INDEXES = "cbd0d34fe00daee98a9b26a126066bd66b1166e14da1dabc5e10900d41ceda17"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73375639-enrollment-v1"
    after_73375639 = True
    after_73368852 = False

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
