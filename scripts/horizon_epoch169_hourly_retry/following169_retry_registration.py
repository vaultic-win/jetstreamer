"""Bind the retry to both the completed Bank and the separate unreleased guard closure."""

import following169_postguard as op
from checkpoint169_registration import frozen, need, read

OLD_KEY, OLD_ACCOUNT = op.prior.KEY, op.prior.ACCOUNT
KEY, ACCOUNT = op.KEY, op.ACCOUNT
INTERFACE=dict(path=str(op.BASE/"INTERFACE_48.json"),sha256="6a572e65337eb043cf18b571a03fd16cfadff3532fd59d013f2c420884cf5582")
INDEXES=dict(path=str(op.BASE/"HELD_INDEX_ACCESS.json"),sha256="c9069a3d861509497ed3bec645461ea10f0cc39390a05ea6bedfbbc865b2d42a")


class Route:
    base,pkg,unit,field=op.BASE,op.PKG,op.UNIT,op.FIELD
    previous_iid,previous_unit=op.IID,op.OLD.unit


class Contract:
    retry=True
    postguard=True
    held_outcome=True
    key,route=KEY,Route
    schema="horizon-private-169-checkpoint-73272879-postguard-enrollment-v1"

    def __init__(self, interface_sha, closure_sha):
        need(interface_sha==INTERFACE["sha256"] and closure_sha==op.CLOSURE["sha256"],
             "different 169 guard retry or previous closure")
        first,layout,closure=op.previous_attempt()
        self.original,self.end,self.old=first,first.end,first.info
        self.previous=first.previous
        self.interface=INTERFACE
        self.info=info=read(INTERFACE)
        need(frozen(Route.base/"INTERFACE_48.json")==INTERFACE and info["unreleased_attempt"]==op.CLOSURE
             and info["unreleased_interface"]==op.OLD_INTERFACE,"different checkpoint lineage")
        scope=read(info["scope"])
        tested=read(INDEXES)
        previous_indexes=read(first.additional["held_index_access"])
        actual=tested["actual"]
        signatures=lambda x: sorted((tuple(row["identity"]),row["header"],row["position"]) for row in x["indexes"])
        need(scope["unreleased_attempt"]==op.CLOSURE and info["unit"]==scope["unit"]==Route.unit and info["field"]==Route.field
             and scope["native_guard_validation"]==info["guard_validation"]==op.GUARD_PROOF and info["guard"]==scope["first_hourly_guard"]
             and info["gate"]==scope["first_hourly_gate"] and info["provider"]==frozen(Route.pkg/"deployment-seal-receipt.json")
             and info["reader"]==frozen(Route.pkg/"status169.py") and info["held_outcome"]==frozen(Route.pkg/"held169_outcome.py")
             and all(info[k]==first.info[k] for k in ("first_slot","last_slot","previous","previous_interface","previous_held",
                                                       "previous_grant","previous_lease","bootstrap","terminal"))
             and (scope["first_slot"],scope["last_slot"],scope["previous"])==(73_272_880,73_279_774,self.previous)
             and not scope["resource_credit_bytes"] and not scope["canonical_publication_authorized"],"changed retry route or completed Bank")
        need(tested["interface"]==INTERFACE and tested["predecessor_indexes"]==first.additional["held_index_access"]
             and tested["native"]==op.GUARD_PROOF and tested["helper"]==info["held_outcome"] and tested["production_unit"]==Route.unit
             and tested["fixture_unit"]==actual["unit"]=="horizon-169-from-73272879-retry-held-index-fixture.service"
             and actual["invocation"]==tested["pid1"]["INVOCATION_ID"] and (actual["uid"],actual["gid"])==(1001,1003)
             and len({r["mount_id"] for r in actual["indexes"]})==3 and signatures(actual)==signatures(previous_indexes["actual"])
             and all(r["header"]==b"compiszd".hex() and r["position"]==8 for r in actual["indexes"])
             and tested["guard"]["validated"] and not tested["production_started"],"unproven compact index projections")
        self.closed=closure
        self.additional=dict(held_index_access=INDEXES,unreleased_attempt=op.CLOSURE,unreleased_interface=op.OLD_INTERFACE)

    def parents(self,ledger,ready):
        self.original.parents(ledger,ready)
        for k,v in dict(interface=op.OLD_INTERFACE,predecessor=self.previous,held_index_access=self.original.additional["held_index_access"]).items():
            need(ledger[OLD_KEY+"_"+k]==ready[OLD_KEY+"_"+k]==v,"changed previous 169 registration "+k)
        need(ledger["held_guard_comparisons"] and ledger["hourly170_from_73794079_interface"]==ready["hourly170_from_73794079_interface"]
             and ledger["fourth_hourly143_contract"]==ready["fourth_hourly143_contract"],"missing shared guard or peer route")
