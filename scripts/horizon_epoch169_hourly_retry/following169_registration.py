"""Verify custody and native identities for the checkpoint following the guarded third attempt."""
import re

import checkpoint169_after_73272879 as operator
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = operator.KEY, operator.ACCOUNT, operator.Route
OLD_KEY, OLD_ACCOUNT = operator.incumbent.op.KEY, operator.incumbent.op.ACCOUNT
SCHEMA = "horizon-private-169-checkpoint-73272879-enrollment-v1"
PRICE_SCHEMA = "horizon-169-checkpoint-73272879-fleet-price-v1"


class Contract:
    retry = False
    held_outcome = True
    following = True
    route, key, schema = ROUTE, KEY, SCHEMA
    operator = operator

    def __init__(self, interface_sha, terminal_sha):
        operator, route_type = self.operator, self.route
        need(all(re.fullmatch(r"[0-9a-f]{64}", x) for x in (interface_sha, terminal_sha)), "expected complete receipt digests")
        self.interface = frozen(route_type.base / "INTERFACE_48.json")
        self.previous = frozen(route_type.previous_root / "split-v1/TERMINAL.json")
        self.info = info = read(self.interface)
        scope = read(info["scope"])
        prep = frozen(operator.PREP)
        route = route_type(prep["sha256"], terminal_sha)
        self.old, old_scope, self.end, manifest = route.history()
        pair, self.pins, old = operator.predecessor()
        need(self.interface["sha256"] == interface_sha and self.previous == route.terminal == info["previous"] == scope["previous"]
             and info["previous_interface"] == self.pins["interface"] and info["previous_held"] == self.pins["held"]
             and info["previous_grant"] == self.pins["grant"] and info["previous_lease"] == self.pins["lease"]
             and old_scope["terminal"]["witness"] == route.banks[0] == scope["bootstrap"]["witness"]
             and scope["bootstrap"]["verified_local_custody"] == route.custody and scope["terminal"]["witness"] == route.banks[1]
             and scope["previous_bank"] == manifest["terminal"] and self.old == old and scope["previous_scope"] == old["scope"]
             and info["field"] == operator.FIELD and info["provider"] == frozen(route_type.pkg/"deployment-seal-receipt.json")
             and info["reader"] == frozen(route_type.pkg/"status169.py") and info["guard_validation"] == route.validation
             and info["unit"] == scope["unit"] == route_type.unit and (info["first_slot"],info["last_slot"],scope["position_count"]) ==
             (route_type.first, route_type.last, pair["positions"]) and scope["previous_archive_sha256"] == self.end["archive"]["sha256"]
             and scope["previous_manifest_sha256"] == self.end["archive"]["manifest_sha256"] and not scope["resource_credit_bytes"]
             and not scope["canonical_publication_authorized"], "different 169 operator, predecessor or restored checkpoint")
        baseline = read(self.pins["index_qualification"])
        access = frozen(route_type.base / "HELD_INDEX_ACCESS.json")
        tested = read(access)
        evidence = tested["actual"]
        need(tested["interface"] == self.interface and tested["predecessor_indexes"] == self.pins["index_qualification"]
             and tested["native"] == route.validation and tested["helper"] == frozen(route_type.pkg / "held169_outcome.py")
             and tested["production_unit"] == route_type.unit and tested["fixture_unit"] == evidence["unit"]
             and evidence["invocation"] == tested["pid1"]["INVOCATION_ID"] and (evidence["uid"],evidence["gid"]) == (1001,1003)
             and len({v["mount_id"] for v in evidence["indexes"]}) == 3 and
             {tuple(v["identity"]) for v in evidence["indexes"]} == {tuple(v["identity"]) for v in baseline["actual"]["indexes"]}
             and all(v["header"] == b"compiszd".hex() and v["position"] == 8 for v in evidence["indexes"])
             and not tested["production_started"] and tested["guard"]["validated"], "sealed gate did not read the three indexes")
        self.additional = {"held_index_access": access}

    def parents(self, ledger, ready):
        old = operator.incumbent.Contract(self.pins["interface"]["sha256"], operator.incumbent.op.gate.TERMINAL["sha256"])
        old.parents(ledger, ready)
        need(ledger[OLD_KEY+"_interface"] == ready[OLD_KEY+"_interface"] == self.pins["interface"]
             and ledger[OLD_KEY+"_predecessor"] == ready[OLD_KEY+"_predecessor"] == self.old["previous"]
             and ledger["third143_guard_retry"] == ready["third143_guard_retry"]
             and ledger["third143_replacement_recorder"]["sha256"] == "29a39596aa62d902ae34b5e08828938a3abf27245ef4ff28a217a2b7a3ed2f66"
             and ledger["hourly170_from_73787145_interface"] == ready["hourly170_from_73787145_interface"],
             "parent writer and price disagree about a registered owner")
