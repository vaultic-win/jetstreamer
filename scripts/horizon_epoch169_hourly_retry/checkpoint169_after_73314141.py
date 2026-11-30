"""Prepare the private 169 interval starting at 73,314,142 with its authenticated Bank pair."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_after_73307237 as prior
import checkpoint169_archive_guard as measured
import checkpoint169_after_73286733 as shared
import native169_after_73314141 as build
from input169_after_73314141 import ROOT, P as INPUT

FIRST, LAST = 73_314_142, 73_320_933
IID = "968de00434624b46af505641445ed389"
OP = build.STAGE

common=prior.common
BASE,PREP=ROOT, ROOT/"VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
FIELD="current_private169_from_73314141"
KEY="checkpoint169_73314141"
ACCOUNT="checkpoint_169_73314141"
PAIR=common.pinned(INPUT/"CHECKPOINT_PAIR.json","7d93fb8f85aa8cbd0c6f1af97d56eea5060f961c42cf36959d5fea18c6285641")
CUSTODY=common.pinned(INPUT/"PREDECESSOR_CUSTODY.json","454a0c4eaaf1d1222564087725658f8124c7372dd73e773e5fc0845936c12c91")
INPUT_SEAL=common.pinned(OP/"deployment-seal-receipt.json",build.INPUT_SEAL)
PRICING_SEAL=common.pinned(ROOT/"input-operator-v1/deployment-seal-receipt.json","2f70f1e3139c4119751e043594b89a1a0da9388a8c04f77dca7b5f02e76479e1")
predecessor=partial(shared.predecessor,PAIR,CUSTODY,first=FIRST,last=LAST,previous_unit=prior.Route.unit,iid=IID)
native_inputs=partial(shared.native_inputs,base=BASE,package=OP,operator=INPUT_SEAL,pair_ref=common.pinned(INPUT/"PREFETCH_PAIR.json",build.PAIR),native_base=build.REV)


class Route(prior.Route):
    first,last=FIRST,LAST
    previous_first=prior.Route.first
    previous_root,previous_pkg=prior.BASE,prior.Route.pkg
    previous_unit,previous_alias,previous_run=prior.Route.unit,prior.Route.alias,prior.Route.run
    previous_iid=IID
    base,run,pkg=BASE,common.prior.PRIVATE/BASE.name,BASE/"operator-48-v1"
    unit="horizon-qualify-169-from-73314141-20261130-v1.service"
    alias="/run/horizon-169-from-73314141-v1"
    field=FIELD
    generations=(1634787436801328,1634787433130418)
    sizes=(2_122_565_026,2_120_896_257)
    sources=[Path(__file__).resolve(),Path(build.__file__).resolve(),Path(measured.__file__).resolve(),Path(shared.__file__).resolve(),*prior.Route.sources]
    preparation_file=PREP
    pair,predecessor_custody=PAIR,CUSTODY
    previous_key,key=prior.KEY,KEY
    previous_account,account=prior.ACCOUNT,ACCOUNT
    previous_field=prior.FIELD
    former_parent_field=prior.Route.previous_field
    former_parent_iid=prior.Route.previous_iid
    previous_scope_depth=prior.Route.previous_scope_depth+1
    previous_evidence=staticmethod(predecessor)
    physical_budget=staticmethod(measured.latest_budget)

    def members(self, scope_sha):
        return measured.members(super().members(scope_sha))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("completion")
    cli.add_argument("sha256")
    cli.add_argument("revision")
    args=cli.parse_args()
    inp=common.pinned(Path(args.completion),args.sha256)
    print(json.dumps(shared.prepare(inp,args.revision,Route,native_inputs,INPUT_SEAL),sort_keys=True))
