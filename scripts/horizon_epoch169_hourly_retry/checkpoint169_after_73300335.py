"""Prepare the private 169 interval starting at 73,300,336 with its authenticated Bank pair."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_after_73293577 as prior
import checkpoint169_after_73286733 as shared
import native169_after_73300335 as build
from input169_after_73300335 import ROOT, P as INPUT

FIRST, LAST = 73_300_336, 73_307_237
IID = "ab5081beed154caab3f733312250aacd"
OP = build.STAGE

common=prior.common
BASE,PREP=ROOT, ROOT/"VERIFIED_NEXT_INPUTS_AND_NATIVE_ROUTE.json"
FIELD="current_private169_from_73300335"
KEY="checkpoint169_73300335"
ACCOUNT="checkpoint_169_73300335"
PAIR=common.pinned(INPUT/"CHECKPOINT_PAIR.json",build.PAIR)
CUSTODY=common.pinned(INPUT/"PREDECESSOR_CUSTODY.json",build.CUSTODY)
INPUT_SEAL=common.pinned(OP/"deployment-seal-receipt.json",build.INPUT_SEAL)
predecessor=partial(shared.predecessor,PAIR,CUSTODY,first=FIRST,last=LAST,previous_unit=prior.Route.unit,iid=IID)
native_inputs=partial(shared.native_inputs,base=BASE,package=OP,operator=INPUT_SEAL,pair_ref=PAIR,native_base=build.REV)


class Route(prior.Route):
    first,last=FIRST,LAST
    previous_first=prior.Route.first
    previous_root,previous_pkg=prior.BASE,prior.Route.pkg
    previous_unit,previous_alias,previous_run=prior.Route.unit,prior.Route.alias,prior.Route.run
    previous_iid=IID
    base,run,pkg=BASE,common.prior.PRIVATE/BASE.name,BASE/"operator-48-v1"
    unit="horizon-qualify-169-from-73300335-20261130-v1.service"
    alias="/run/horizon-169-from-73300335-v1"
    field=FIELD
    generations=(1634787433986566,1634787435758338)
    sizes=(2_117_944_272,2_118_417_413)
    sources=[Path(__file__).resolve(),Path(build.__file__).resolve(),*prior.Route.sources]
    preparation_file=PREP
    pair,predecessor_custody=PAIR,CUSTODY
    previous_key,key=prior.KEY,KEY
    previous_account,account=prior.ACCOUNT,ACCOUNT
    previous_field=prior.FIELD
    former_parent_field=prior.Route.previous_field
    former_parent_iid=prior.Route.previous_iid
    previous_scope_depth=prior.Route.previous_scope_depth+1
    previous_evidence=staticmethod(predecessor)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("completion")
    cli.add_argument("sha256")
    cli.add_argument("revision")
    args=cli.parse_args()
    inp=common.pinned(Path(args.completion),args.sha256)
    print(json.dumps(shared.prepare(inp,args.revision,Route,native_inputs,INPUT_SEAL),sort_keys=True))
