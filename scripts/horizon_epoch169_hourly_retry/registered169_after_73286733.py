"""Bind the 73,286,733 checkpoint and the P72/V104 producer and publication registrations."""
from pathlib import Path

import checkpoint169_after_73286733 as op
import following169_registration
import registered169_after_73279774 as prior
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
INTERFACE_SHA = "5a0c70659043297b0344f27c6eeea64629410801698215f57ef2ca518731f113"
INDEX_SHA = "459a0be32d454880f52a4bcde05fc6c6e41ed924c51ebba239f0228e45b1efbd"
TERMINAL_SHA = "63aa29f7fb861da9207071c305ad32391e8bd02d64980844f82ecbaca7233596"
PRICE_PARENT_SHA = "d254efe8cf046847b0fd5ea634da4e78f88ed22fdb5835620943e04c9fe0c448"
WRITER_OWNER_SHA = "9fa702f266cf54f36bde56e73a2fb97c2d936d51a0d62c011f446bd84752bb92"
WRITER_PACKAGE_SHA = "f13502a05e1d7ee7a596c20392595b619c3ba5fe62411db944012a34d2e83b5f"
WRITER_READY_SHA = "21bc541386e484571e61b70a4929aca8d26f26ae809a11a5b37f14e07b5d33ff"
EIGHTH162 = {
    "eighth162_interface": "c26a10db8c91a921c02182bb36ba5b58675d1aad459d21284f82229117fa3897",
    "eighth162_indexes": "d81cf90ff4c19f44ca792c7f5cc0116cb092876174a40e0cbc1ffbec8bf031d3",
    "eighth162_predecessor": "f18e49470e0363275998cdb4ce0cd58fcd84c55a2645012bc53e8901876be253",
}
PUBLICATION167 = {
    "operator": "c68840b4ee986aa70cc6d56998a282f26a87a52ba0d4a3a2484162ff8403fa76",
    "verified_inputs": "4b7116fbcfbcdde4e15d7d7f9e3f9a9d887a7b892c5f1c5534edfa91a31ca7ba",
    "verified_scan": "4b37d48c92f0b65ceeb9c0ae3da55c580903f525b2d278b059df432b4a7021d4",
    "status_tool": "3289519d83d90c02a283776b063f3446caaacfee6ee961fd2eb65086ae86e125",
    "status_qualification": "f3ad87e5c413f3a939e055fba1694c5200b8e16ccd210aa974f694d85defdd97",
}


class Contract(following169_registration.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73286733-enrollment-v1"
    after_73286733 = True

    def __init__(self, interface_sha=INTERFACE_SHA, terminal_sha=TERMINAL_SHA):
        need((interface_sha, terminal_sha) == (INTERFACE_SHA, TERMINAL_SHA), "different 169 interface or terminal")
        super().__init__(interface_sha, terminal_sha)
        self.confirm_package()

    def confirm_package(self):
        completed = read(frozen(ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json"))
        need(completed["interface"] == self.interface and self.additional["held_index_access"]["sha256"] == INDEX_SHA
             and self.previous == read(op.CUSTODY)["terminal"]
             and self.info["previous_interface"]["sha256"] == prior.INTERFACE_SHA
             and self.pins["index_qualification"]["sha256"] == prior.INDEX_SHA, "different private 169 package or lineage")

    def parents(self, ledger, ready):
        before = prior.Contract()
        before.parents(ledger, ready)
        for field, pin in dict(interface=before.interface, predecessor=before.previous, provider=before.info["provider"],
                               donor=before.info["previous_lease"], **before.additional).items():
            name = OLD_KEY + "_" + field
            need(ledger[name] == ready[name] == pin, "different preceding 169 " + field)
        for name, digest in EIGHTH162.items():
            pin = ready[name]
            need(ledger[name] == pin == frozen(Path(pin["path"])) and pin["sha256"] == digest,
                 "changed eighth 162 " + name)
        for name, digest in PUBLICATION167.items():
            pin = ready["publication167"][name]
            need(pin == frozen(Path(pin["path"])) and pin["sha256"] == digest, "changed 167 " + name)
            if name in ("operator", "verified_inputs", "verified_scan"):
                need(ledger["publication167"][name] == pin, "different price and writer publisher " + name)
