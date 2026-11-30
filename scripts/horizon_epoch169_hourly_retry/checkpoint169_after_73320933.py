"""Prepare the private 169 interval starting at 73,320,934 with its authenticated Bank pair."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_after_73314141 as prior
import checkpoint169_archive_guard as measured
import checkpoint169_after_73286733 as shared
import native169_after_73320933 as build
from input169_after_73320933 import ROOT, P as INPUT

FIRST, LAST = 73_320_934, 73_327_837
IID = "6e0ae861d1ef4042a404b407bf91a656"
OP = build.STAGE

common=prior.common
BASE,PREP=ROOT, ROOT/"VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
FIELD="current_private169_from_73320933"
KEY="checkpoint169_73320933"
ACCOUNT="checkpoint_169_73320933"
PAIR=common.pinned(INPUT/"CHECKPOINT_PAIR.json","d8825b8b104a4e2e60a523506e1f02bb745064b39ddb5b1f9da8787d06ea3d14")
CUSTODY=common.pinned(INPUT/"PREDECESSOR_CUSTODY.json","03043b2e4ac1e7a0fec4d0cde9f934cc5ffe3b358445acef63e6d727395c9ebf")
INPUT_SEAL=common.pinned(OP/"deployment-seal-receipt.json",build.INPUT_SEAL)
PRICING_SEAL=common.pinned(ROOT/"input-operator-v1/deployment-seal-receipt.json","35353d1c96a070485837ea22286b593b235a4af65b6144d6a921ecd06041528b")
predecessor=partial(shared.predecessor,PAIR,CUSTODY,first=FIRST,last=LAST,previous_unit=prior.Route.unit,iid=IID)
native_inputs=partial(shared.native_inputs,base=BASE,package=OP,operator=INPUT_SEAL,pair_ref=common.pinned(INPUT/"PREFETCH_PAIR.json",build.PAIR),native_base=build.REV)


class Route(prior.Route):
    first,last=FIRST,LAST
    previous_first=prior.Route.first
    previous_root,previous_pkg=prior.BASE,prior.Route.pkg
    previous_unit,previous_alias,previous_run=prior.Route.unit,prior.Route.alias,prior.Route.run
    previous_iid=IID
    base,run,pkg=BASE,common.prior.PRIVATE/BASE.name,BASE/"operator-48-v1"
    unit="horizon-qualify-169-from-73320933-20261130-v1.service"
    alias="/run/horizon-169-from-73320933-v1"
    field=FIELD
    generations=(1634787433130418,1634787437156938)
    sizes=(2_120_896_257,2_125_038_546)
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
        # The predecessor launcher already carries the inventory-based native guard.
        files = shared.Route.members(self, scope_sha)
        common.need(b'"archive_inventory": inventory' in files['layout.py']
                    and b'q["physical_disk"]["inventory"]["inventory"]' in files['launch.py'],
                    'lost the immutable inventory binding of the predecessor')
        return files


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("completion")
    cli.add_argument("sha256")
    cli.add_argument("revision")
    args=cli.parse_args()
    inp=common.pinned(Path(args.completion),args.sha256)
    print(json.dumps(shared.prepare(inp,args.revision,Route,native_inputs,INPUT_SEAL),sort_keys=True))
