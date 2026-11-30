"""Enroll the guarded eighth private 143 interval in the existing cadence."""
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eighth143_predecessor as prefix
import seventh143_writer as prior
from eighth143_inputs import IID, need, read
from sixth143_parent import one

BASE=prefix.PREVIOUS.with_name("epoch143-eighth-hourly-20261130-v1")
SEVENTH_READER="68ec461c63daaa240ac89875cc40244d00bd142fe68289f7ffbf1327d0e97b9f"
SEVENTH_PREFIX="c679aeae8a71cea0b0d627929916cd26fe529361a58f9fd8014ba49d33c28faf"
SEVENTH_CONTRACT="b9b2408485af0865274ba53e9934952a8b47ccdd916be8ced59de3a27aeab86b"


def advance(source):
    return re.sub("seventh|sixth", lambda m:{"seventh":"eighth","sixth":"seventh"}[m[0]],source)


def reader(body,contract,acceptance):
    need(sha256(body).hexdigest()==SEVENTH_READER,"different seventh cadence reader")
    source=advance(body.decode())
    for before,after in (("Bank 61,819,933","Bank 61,825,621"),
                         ("bootstrap=61_819_933, terminal=61_825_621","bootstrap=61_825_621, terminal=61_827_172"),
                         (SEVENTH_CONTRACT,contract["sha256"]),(prior.IID,IID),(SEVENTH_PREFIX,acceptance["sha256"])):
        source=one(source,before,after)
    return source


def transition(version,owner,active,ready,static):
    source=prior.advance(Path(prior.old.__file__).with_name("sixth143_transition.py").read_text())
    source=advance(source)
    source=one(source,"(61_818_362, 61_818_363, 61_819_933)","(61_825_621, 61_825_622, 61_827_172)")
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
         and ready["seventh_hourly143_contract"]==previous["preceding_interface"]
         and "eighth_hourly143_contract" not in ready and "eighth_hourly143.py" not in files
         and static["contract"]["path"]==str(BASE/"contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready)==("publication172.py" in files),"unexpected 143 interval or sibling publisher")
    return prior.old.derive_next(files,owner,active,ready,static,revision,guard,preceding="seventh",upcoming="eighth",
                                 next_reader=lambda body,contract:reader(body,contract,proof),make_transition=transition)
