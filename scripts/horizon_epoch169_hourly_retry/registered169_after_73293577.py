"""Bind the 73,293,577 checkpoint and preserve the P74/V105 lineage across sibling handoffs."""
from pathlib import Path
import stat

import checkpoint169_after_73293577 as op
import following169_registration
import registered169_after_73286733 as prior
from checkpoint169_registration import frozen, need, read, reference, shared

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = prior.KEY, prior.ACCOUNT
INTERFACE_SHA = "978fdd59e4f89f387c0cf2747eb876e9df7f2e6a12862c6e884f7a4a21a70406"
TERMINAL_SHA = "38fc1fd73c656233b06b769bb3289ecbd2483ae60b554668599c9d1e7134c8e1"
PACKAGE_SHA = "4378ed30c69156473f8f3a923c57383858e6c187d9a648dcf52ff5cbf2982071"
PRICE74 = "d72fbcff69aecf51c001a962ab73f777f0e8f1b67d0b0f4140213df28f7ea8e6"
OWNER105 = "c4bcbd30388d0a5b7251803973b44637ade145df096b9e69a988b8bcf42a0e50"
PACKAGE105 = "909f04e27d808a8557bd8a22a53a74fed129b0bc496dcc03d58d61c4e538f2c4"
READY105 = "29f47c114d8b4aa69649a781348e906c44b5681a7ff9b53f600404368a9d5838"


def price_target(pin):
    directory = Path(pin["path"]).parent
    version = int(directory.name.removeprefix("issued-price-v"))
    need(version >= 74, "price predates the qualified 169 checkpoint")
    ancestor = pin
    for number in range(version, 73, -1):
        path = shared.price.PRICE_ROOT / f"issued-price-v{number}"
        need(ancestor == frozen(path/"deployment-seal-receipt.json"), "disconnected shared price lineage")
        if number != 74:
            source = frozen(path/"SOURCE.json")
            recorded, = [m for m in read(ancestor)["members"] if m["name"] == "SOURCE.json"]
            need(recorded["sha256"] == source["sha256"], "price predecessor link is outside its seal")
            ancestor = read(source)["prior_shared_price"]
    need(ancestor["sha256"] == PRICE74, "different baseline P74")
    return directory.with_name(f"issued-price-v{version+1}")


def writer_target(owner, package, active, version):
    need(version >= 105 and active == read(owner), "different actual writer")
    ref = owner
    for number in range(version, 104, -1):
        base = shared.price.WRITER_ROOT
        path = base / f"tools-cold168-retry5-failed166-v{number}-entry146"
        owner_file = base / f"FAILED166_CADENCE_V{number}_ACTIVE.json"
        st = owner_file.lstat()
        need(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and st.st_nlink == 1 and not st.st_mode & 0o077
             and ref == reference(owner_file), "disconnected shared writer lineage")
        actor = read(ref)
        ready = read(actor["ready"])
        need(actor["ready"] == frozen(base/f"FAILED166_CADENCE_V{number}_READY.json") and
             ready["package"] == frozen(path/"deployment-seal-receipt.json") and
             actor["new"]["program"] == str(path/"status_cycle.py"), "unsealed writer lineage")
        if number == version:
            need(ready["package"] == package, "different active writer package")
        if number != 105:
            ref = ready["old_owner"]
    need((ref["sha256"],ready["package"]["sha256"],actor["ready"]["sha256"]) == (OWNER105,PACKAGE105,READY105),
         "different baseline V105")
    return Path(package["path"]).parent.with_name(f"tools-cold168-retry5-failed166-v{version+1}-entry146")


class Contract(following169_registration.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73293577-enrollment-v1"
    after_73293577 = True

    def __init__(self, interface_sha=INTERFACE_SHA, terminal_sha=TERMINAL_SHA):
        need((interface_sha, terminal_sha) == (INTERFACE_SHA, TERMINAL_SHA), "different interface or terminal")
        super().__init__(interface_sha, terminal_sha)
        complete = frozen(ROUTE.base/"PRIVATE_PACKAGE_COMPLETE.json")
        need(complete["sha256"] == PACKAGE_SHA and read(complete)["interface"] == self.interface and
             self.previous == read(op.CUSTODY)["terminal"] and self.info["previous_interface"]["sha256"] == prior.INTERFACE_SHA and
             self.pins["index_qualification"]["sha256"] == prior.INDEX_SHA, "different private package or earlier custody")

    def parents(self, ledger, ready):
        predecessor = prior.Contract()
        predecessor.parents(ledger, ready)
        pins = dict(interface=predecessor.interface, predecessor=predecessor.previous, provider=predecessor.info["provider"],
                    donor=predecessor.info["previous_lease"], **predecessor.additional)
        for field, expected in pins.items():
            name = OLD_KEY + "_" + field
            need(ledger[name] == ready[name] == expected, "changed preceding 169 " + field)
        for field in ("hourly170_from_73794079_retry_interface", "hourly170_from_73794079_retry_drain"):
            if field in ledger or field in ready:
                need(ledger.get(field) == ready[field] == frozen(Path(ready[field]["path"])),
                     "price and writer disagree about " + field)
        if "publication172" in ledger or "publication172" in ready:
            need(ledger.get("publication172") == ready["publication172"], "price and writer disagree about the 172 publisher")
            for field in ("operator","serial_predecessor","verified_inputs","verified_scan"):
                item = ready["publication172"][field]
                need(item == frozen(Path(item["path"])), "unsealed 172 publisher " + field)
