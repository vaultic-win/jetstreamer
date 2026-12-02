"""Read the first guarded block or transaction advance for a registered epoch 162 interval."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from checkpoint162_registration import REGISTRATIONS
from fourth162_price import INTERFACE_SHA
from fourth_interval import BASE, OLD, OLD_INTERFACE_SHA, exact, need
from derive_fifth162 import INTERFACE as FIFTH_INTERFACE
from fifth_interval import BASE as FIFTH_BASE, SLOTS as FIFTH_SLOTS
from fifth162_retry_operator import NEW as RETRY_BASE

SOURCE = HERE/"third162_first_progress.py"
SOURCE_SHA = "99003e3cf8b83948832bbf960697293ae4c65800c332fbbb236226df292151c7"


COMPACT_INTERFACE_SHA = "d0aeddbde2ebef0a6a015dfd06e8917c0842cd7701f1b559fdb3887acd88d396"
RETRY_INTERFACE = dict(path=str(RETRY_BASE/"INTERFACE_54.json"),sha256="5dc9ca624fc5d19397d73cdc6e400f0b3c131e3914c905d07885e87e8dfda2d7")


THIRD_INTERFACE_SHA = "f19919608e702dac163656f5f47be4955118e93cd6a7baa52f3c77d405280cd9"


def checkpoint_registration(name):
    from second_interval import bind, reference
    from eleventh162_scope import replay_name
    from eleventh162_source import RT
    need(name in REGISTRATIONS, "unknown successor progress enrollment")
    root = RT / replay_name(name)
    registration = REGISTRATIONS[name]
    enrollment = bind(reference(root / "SPLIT162_ENROLLMENT.json"))
    c = registration(enrollment["interface"]["sha256"], enrollment["held_indexes"]["sha256"])
    need(enrollment["interface"] == c.interface and enrollment["held_indexes"] == c.indexes
         and enrollment["operator"] == c.info["provider"], "foreign checkpoint progress enrollment")
    return c


def event_reader(compact=False, *, interval="fourth"):
    if interval in REGISTRATIONS:
        c = checkpoint_registration(interval)
        need(compact, "the checkpoint interval uses the compact operator")
        root, pin, first, last = c.base, c.interface["sha256"], c.start, c.last
    elif interval == "twelfth":
        from qualify_twelfth162_indexes import BASE as root, INTERFACE, TWELFTH
        need(compact, "the twelfth interval uses the compact operator")
        pin, first, last = INTERFACE["sha256"], TWELFTH.boot+1, TWELFTH.last
    elif interval == "ninth":
        from ninth162_packages import INTERFACE
        from ninth162_scope import BASE as ninth_base, SLOTS
        need(compact, "the ninth interval uses the compact operator")
        root, pin = ninth_base, INTERFACE["sha256"]
        first, last = SLOTS[0]+1, SLOTS[1]
    elif interval == "seventh":
        from seventh162_packages import INTERFACE
        from seventh162_scope import BASE as seventh_base, SLOTS
        need(compact, "the seventh interval uses the compact operator")
        root, pin = seventh_base, INTERFACE["sha256"]
        first, last = SLOTS[0]+1, SLOTS[1]
    elif interval == "sixth":
        from sixth162_packages import INTERFACE, op
        need(compact, "the sixth interval uses the compact operator")
        root, pin = op.BASE, INTERFACE["sha256"]
        first, last = op.SLOTS[0] + 1, op.SLOTS[1]
    elif interval in ("fifth","fifth-retry","fifth-third"):
        need(compact, "the fifth interval uses the compact operator")
        root = RETRY_BASE if interval == "fifth-retry" else FIFTH_BASE
        pin = (RETRY_INTERFACE if interval == "fifth-retry" else FIFTH_INTERFACE)["sha256"]
        if interval == "fifth-third":
            root = RETRY_BASE.with_name("epoch162-fifth-replay-20261128-v3")
            pin = THIRD_INTERFACE_SHA
        first, last = FIFTH_SLOTS[0] + 1, FIFTH_SLOTS[1]
    else:
        need(interval == "fourth", "unknown epoch 162 interval")
        root = BASE
        pin = COMPACT_INTERFACE_SHA if compact else INTERFACE_SHA
        first, last = 70_004_938, 70_011_988
    raw = SOURCE.read_bytes()
    need(sha256(raw).hexdigest()==SOURCE_SHA,"previous event reader changed")
    text = raw.decode()
    prefix = interval.upper().replace("-","_") + "162_"
    root_marker = "__HORIZON_162_EVENT_ROOT__"
    need(root_marker not in text, "ambiguous event root marker")
    for old,new in ((str(OLD),root_marker),(OLD_INTERFACE_SHA,pin),
                    ("69_998_120 <= slot <= 70_004_937",f"{first:_} <= slot <= {last:_}"),
                    ("THIRD162_",prefix),("third",interval),
                    ("worker_executable=str(name)","worker_executable=str(exe.readlink())")):
        need(old in text,"missing source binding "+old)
        text=text.replace(old,new)
    # Rewrite the legacy labels without changing a root such as "twentythird".
    text = exact(text, root_marker, str(root))
    if compact:
        for before, after in (('ROOT/"SCOPE.json"', 'ROOT/"SCOPE_54.json"'),
                              ('ROOT/"INTERFACE.json"', 'ROOT/"INTERFACE_54.json"'),
                              ('ROOT/"operator-v1/status162.py"', 'ROOT/"operator-54-v1/status162.py"')):
            text = exact(text, before, after)
    if interval in ("fifth-third", "sixth"):
        text = exact(text,'ROOT/"operator-54-v1/status162.py"','ROOT/"operator-54-v3/status162.py"')
    if interval == "sixth":
        text = exact(text,'ROOT/"INTERFACE_54.json"','ROOT/"INTERFACE_54_v3.json"')
    if interval in REGISTRATIONS:
        interface = Path(c.interface["path"]).relative_to(root).as_posix()
        status = Path(c.info["reader"]["path"]).relative_to(root).as_posix()
        text = exact(text, 'ROOT/"INTERFACE_54.json"', f'ROOT/{interface!r}')
        text = exact(text, 'ROOT/"operator-54-v1/status162.py"', f'ROOT/{status!r}')
        # A stopped reader can leave journalctl blocked writing a full pipe. Close
        # our read end before reaping this child so a saved receipt can return.
        before = "        proc.terminate()\n        proc.wait(timeout=10)\n        proc.stdout.close()"
        after = ("        proc.stdout.close()\n        proc.terminate()\n        try:\n            proc.wait(timeout=10)\n"
                 "        except subprocess.TimeoutExpired:\n            proc.kill()\n            proc.wait(timeout=10)")
        text = exact(text, before, after)
    module = {"__name__":interval+"162_event_reader","__file__":str(__file__)}
    exec(compile(text,str(SOURCE),"exec"),module)
    need(module["ROOT"]==root and module["PIN"]==pin and module["NAME"]==prefix+"FIRST_PROTECTED_BLOCK.json"
         and module["TRANSACTIONS"]==prefix+"FIRST_PROTECTED_TRANSACTIONS.json","foreign event receiver")
    return module["first"]


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("invocation")
    p.add_argument("--interval",choices=("fourth","fifth","fifth-retry","fifth-third","sixth","seventh","ninth","twelfth",*REGISTRATIONS),default="fourth")
    p.add_argument("--transactions",action="store_true")
    args=p.parse_args()
    if args.interval in REGISTRATIONS:
        c = checkpoint_registration(args.interval)
        root, receivers = c.base, [(c.interface, True)]
    elif args.interval == "twelfth":
        from qualify_twelfth162_indexes import BASE as root, INTERFACE
        receivers = [(INTERFACE, True)]
    elif args.interval == "ninth":
        from ninth162_packages import INTERFACE
        root, receivers = Path(INTERFACE["path"]).parent, [(INTERFACE, True)]
    elif args.interval == "seventh":
        from seventh162_packages import INTERFACE
        root, receivers = Path(INTERFACE["path"]).parent, [(INTERFACE, True)]
    elif args.interval == "sixth":
        from sixth162_packages import INTERFACE, op
        root, receivers = op.BASE, [(INTERFACE,True)]
    elif args.interval == "fifth-third":
        root = RETRY_BASE.with_name("epoch162-fifth-replay-20261128-v3")
        receivers = [(dict(path=str(root/"INTERFACE_54.json"),sha256=THIRD_INTERFACE_SHA),True)]
    elif args.interval == "fifth-retry":
        root = RETRY_BASE
        receivers = [(RETRY_INTERFACE,True)]
    elif args.interval == "fifth":
        root = FIFTH_BASE
        receivers = [(FIFTH_INTERFACE, True)]
    else:
        root = BASE
        receivers = [(dict(path=str(BASE/"INTERFACE.json"), sha256=INTERFACE_SHA), False),
                     (dict(path=str(BASE/"INTERFACE_54.json"), sha256=COMPACT_INTERFACE_SHA), True)]
    registered = json.loads((root/"SPLIT162_ENROLLMENT.json").read_bytes())["interface"]
    compact, = [reduced for binding, reduced in receivers if binding == registered]
    print(json.dumps(event_reader(compact,interval=args.interval)(args.invocation,args.transactions),sort_keys=True),flush=True)
