"""Bind the private epoch 169 continuation through slot 73,403,037."""
import checkpoint169_after_73396174 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73396174 import GRANT, IID, TERMINAL
import registered169_after_73389294 as prior


KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
PREVIOUS_INTERFACE = "592638c3edec64e42b5a54a25d6b462e46c77e0019725a562baf5e3eaeadbfaf"
PREVIOUS_PACKAGE = "467939fdbb18b1b56da3e631cf18f7818311e24f26b7c2ad227dd23f2708ae3a"
PREVIOUS_INDEXES = "f5125b38cc70b28809563d7c4c8277a3aa67202e65cbafe57c66c6c9255bd256"


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73396174-enrollment-v1"
    after_73396174 = True
    after_73389294 = False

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
