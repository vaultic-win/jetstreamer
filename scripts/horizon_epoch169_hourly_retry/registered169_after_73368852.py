"""Register epoch 169's next window on the original successful v2 retry."""
from pathlib import Path

import checkpoint169_after_73368852 as op
from checkpoint169_registration import frozen, need, read
import following169_registration
from input169_after_73368852 import FAILED, TERMINAL
import registered169_after_73361960 as prior
from prepare_twelfth169_retry import OLD_INTERFACE, OLD_ROUTE

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = ROUTE.previous_key, ROUTE.previous_account


class Contract(prior.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73368852-enrollment-v1"
    after_73361960 = False
    after_73368852 = True

    def __init__(self, interface_sha, terminal_sha, *, package_sha, indexes_sha):
        need(terminal_sha == TERMINAL["sha256"], "different successful v2 terminal receipt")
        following169_registration.Contract.__init__(self, interface_sha, terminal_sha)
        package = frozen(ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json")
        need(self.previous == TERMINAL == read(op.CUSTODY)["terminal"]
             and self.old["original_interface"] == OLD_INTERFACE
             and self.old["retry_predecessors"]["failed_attempt"] == FAILED
             and package["sha256"] == package_sha and read(package)["interface"] == self.interface
             and self.additional["held_index_access"]["sha256"] == indexes_sha,
             "different retry predecessor, successor package or held indexes")
        self.template_interface = OLD_INTERFACE
        self.template = read(OLD_INTERFACE)
        self.template_indexes = frozen(OLD_ROUTE.base / "HELD_INDEX_ACCESS.json")

    def parents(self, ledger, ready):
        original = prior.Contract(self.template_interface["sha256"], prior.ELEVENTH_TERMINAL,
                                  package_sha=frozen(OLD_ROUTE.base / "PRIVATE_PACKAGE_COMPLETE.json")["sha256"],
                                  indexes_sha=self.template_indexes["sha256"])
        original.parents(ledger, ready)
        for stem, pins in (
            (prior.KEY, dict(interface=original.interface, predecessor=original.previous,
                             provider=self.template["provider"], donor=self.template["previous_lease"],
                             **original.additional)),
            (OLD_KEY, dict(interface=self.pins["interface"], predecessor=self.old["previous"],
                           provider=self.old["provider"], donor=self.old["previous_lease"],
                           held_index_access=self.pins["index_qualification"],
                           unreleased_attempt=FAILED, unreleased_interface=OLD_INTERFACE)),
        ):
            for field, pin in pins.items():
                name = stem + "_" + field
                need(ledger[name] == ready[name] == pin, "changed original 169 enrollment " + name)
        reader = ready[OLD_KEY + "_reader"]
        need(reader["sha256"] == self.old["reader"]["sha256"] and reader == frozen(Path(reader["path"])),
             "different successful retry reader")
