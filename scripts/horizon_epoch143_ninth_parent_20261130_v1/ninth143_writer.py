"""Enroll the guarded ninth private 143 interval in the existing cadence."""
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import ninth143_predecessor as prefix
import eighth143_writer as prior
from ninth143_inputs import IID, need, read
from sixth143_parent import one
import sixth143_writer as shared_writer

BASE=prefix.PREVIOUS.with_name("epoch143-ninth-hourly-20261130-v1")
EIGHTH_READER="64401c2e52390c4a9acd85bef1d655af8d4a5c2eb9c58b56cf99d5ad32b37d5d"
EIGHTH_PREFIX="2156672f1cf0128b482ad6ae5e0e2866fe8bf17324f10737277019246c4cbcd0"
EIGHTH_CONTRACT="87156118dcdac3079ec790cbdeb00378db487e1ac6aba4ef20d5d786434de3d4"


def advance(source):
    return re.sub("eighth|seventh", lambda m:{"eighth":"ninth","seventh":"eighth"}[m[0]],source)


def reader(body,contract,acceptance):
    need(sha256(body).hexdigest()==EIGHTH_READER,"different eighth cadence reader")
    source=advance(body.decode())
    for before,after in (("Bank 61,825,621","Bank 61,827,172"),
                         ("bootstrap=61_825_621, terminal=61_827_172","bootstrap=61_827_172, terminal=61_832_751"),
                         (EIGHTH_CONTRACT,contract["sha256"]),(prior.IID,IID),(EIGHTH_PREFIX,acceptance["sha256"])):
        source=one(source,before,after)
    return source


def transition(version,owner,active,ready,static):
    template = Path(shared_writer.__file__).with_name("sixth143_transition.py").read_text()
    source = prior.advance(prior.prior.advance(template))
    source=advance(source)
    source=one(source,"(61_818_362, 61_818_363, 61_819_933)","(61_827_172, 61_827_173, 61_832_751)")
    source=one(source,"import transition_v125 as prior",f"import transition_v{version} as prior").replace("V125_",f"V{version}_")
    for key,value in (("OWNER",owner),("PACKAGE",ready["package"]),("READY_SHA",active["ready"]["sha256"]),
                      ("CONTRACT",static["contract"]),("OPERATOR",static["operator"])):
        source=one(source,key+" = None",f"{key} = {value!r}")
    return source


def derive(files,owner,active,ready,static,revision,guard,acceptance=None):
    previous=read(prefix.PAIR)
    proof=acceptance or prefix.reference(prefix.READER.acceptance)
    need(read(owner)==active and read(active["ready"])==ready
         and active["new"]["program"]==str(Path(ready["package"]["path"]).with_name("status_cycle.py"))
         and ready["eighth_hourly143_contract"]==previous["preceding_interface"]
         and "ninth_hourly143_contract" not in ready and "ninth_hourly143.py" not in files
         and static["contract"]["path"]==str(BASE/"contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready)==("publication172.py" in files),"unexpected 143 interval or sibling publisher")
    return shared_writer.derive_next(files,owner,active,ready,static,revision,guard,preceding="eighth",upcoming="ninth",
                                 next_reader=lambda body,contract:reader(body,contract,proof),make_transition=transition)
