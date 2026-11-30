"""Enroll the seventh private 143 interval and preserve all accepted sibling routes."""
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import seventh143_predecessor as prefix
import sixth143_launch_members
import sixth143_writer as old
from seventh143_inputs import IID, need, read
from sixth143_parent import one

BASE=prefix.PREVIOUS.with_name("epoch143-seventh-hourly-20261130-v1")
SIXTH_READER="f7466d0f503df6b60f77d20f79dc627fa314bfeb82625ca9b74702989eb4a2dd"
SIXTH_CONTRACT="887bdbf3b63fc6db6eb786f2ad87230149521246f38959320529eac72cea8ee5"


def advance(source):
    return re.sub("sixth|fifth",lambda m:{"sixth":"seventh","fifth":"sixth"}[m[0]],source)


def reader(body,contract,acceptance):
    need(sha256(body).hexdigest()==SIXTH_READER,"different sixth 143 status source")
    source=advance(body.decode())
    for before,after in (("Bank 61,818,362","Bank 61,819,933"),
                         ("bootstrap=61_818_362, terminal=61_819_933","bootstrap=61_819_933, terminal=61_825_621"),
                         (SIXTH_CONTRACT,contract["sha256"]),(old.IID,IID),(old.FIFTH_PREFIX,acceptance["sha256"])):
        source=one(source,before,after)
    return source


def transition(version,owner,active,ready,static):
    source=advance(Path(old.__file__).with_name("sixth143_transition.py").read_text())
    source=one(source,"(61_818_362, 61_818_363, 61_819_933)","(61_819_933, 61_819_934, 61_825_621)")
    source=one(source,"import transition_v125 as prior",f"import transition_v{version} as prior")
    source=source.replace("V125_",f"V{version}_")
    for key,value in (("OWNER",owner),("PACKAGE",ready["package"]),("READY_SHA",active["ready"]["sha256"]),
                      ("CONTRACT",static["contract"]),("OPERATOR",static["operator"])):
        source=one(source,key+" = None",f"{key} = {value!r}")
    return source


def derive(files,owner,active,ready,static,revision,guard,acceptance=None):
    previous=read(prefix.PAIR)
    proof=acceptance or prefix.reference(prefix.READER.acceptance)
    need(read(owner)==active and read(active["ready"])==ready
         and active["new"]["program"]==str(Path(ready["package"]["path"]).with_name("status_cycle.py"))
         and ready["sixth_hourly143_contract"]==previous["preceding_interface"]
         and "seventh_hourly143_contract" not in ready and "seventh_hourly143.py" not in files
         and static["contract"]["path"]==str(BASE/"contract-v1/LAUNCH_PROFILE.json")
         and ("publication172" in ready)==("publication172.py" in files),"different seventh scope or sibling publisher")
    return old.derive_next(files,owner,active,ready,static,revision,guard,preceding="sixth",upcoming="seventh",
                           next_reader=lambda body,contract:reader(body,contract,proof),make_transition=transition)
