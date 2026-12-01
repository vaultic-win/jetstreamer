"""Bind the first private block and transaction advance to the next guarded 169 invocation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import adjacent_progress as prior
ROUTES = {
    73_430_871: (None, "CHECKPOINT169_73430871", "checkpoint-73430871", "20261201"),
    73_423_877: (None, "CHECKPOINT169_73423877", "checkpoint-73423877", "20261201"),
    73_417_069: (None, "CHECKPOINT169_73417069", "checkpoint-73417069", "20261201"),
    73_410_088: (None, "CHECKPOINT169_73410088", "checkpoint-73410088", "20261201"),
    73_403_037: (None, "CHECKPOINT169_73403037", "checkpoint-73403037", "20261201"),
    73_396_174: (None, "CHECKPOINT169_73396174", "checkpoint-73396174", "20261201"),
    73_389_294: (None, "CHECKPOINT169_73389294", "checkpoint-73389294", "20261201"),
    73_382_400: (None, "CHECKPOINT169_73382400", "checkpoint-73382400", "20261201"),
    73_375_639: (None, "CHECKPOINT169_73375639", "checkpoint-73375639", "20261130"),
    73_368_852: (None, "CHECKPOINT169_73368852", "checkpoint-73368852", "20261130"),
    73_252_243: ("31e0ea5a8ade106a209c2ecd2bf2ba9b684903f691aed956f369f201cf766bb2", "NEXT169", "next", "20261128"),
    73_259_077: ("6e0f373ff218e09660f615f00ae3711c1de6620d64d6af5762a90862ed473486", "SUCCESSOR169", "successor", "20261128"),
    73_265_924: ("6e9dba41a66b83ac3fb9e6f52e1a58a4e7afe6391e4caec1651d167fe6b0e45a", "CHECKPOINT169", "checkpoint-73265924", "20261128"),
    73_279_774: ("f3de21a475caca1de1ee2db0c18006a9f5bae9e65fca440879bb50d203f3cb47", "CHECKPOINT169_73279774", "checkpoint-73279774", "20261129"),
    73_286_733: ("5a0c70659043297b0344f27c6eeea64629410801698215f57ef2ca518731f113", "CHECKPOINT169_73286733", "checkpoint-73286733", "20261129"),
    73_361_960: (None, "CHECKPOINT169_73361960", "checkpoint-73361960", "20261130"),
    73_355_110: (None, "CHECKPOINT169_73355110", "checkpoint-73355110", "20261130"),
    73_348_190: (None, "CHECKPOINT169_73348190", "checkpoint-73348190", "20261130"),
    73_341_365: (None, "CHECKPOINT169_73341365", "checkpoint-73341365", "20261130"),
    73_334_571: (None, "CHECKPOINT169_73334571", "checkpoint-73334571", "20261130"),
    73_327_837: ("c106bf35642ba09f720b4d1ed52a1856772479f6435e19fa8646a509ca31087a", "CHECKPOINT169_73327837", "checkpoint-73327837", "20261130"),
    73_320_933: ("cde57a52e32f2f8c1abf7c4fbccb47b24d8e619e11f765d18eb367492729d5af", "CHECKPOINT169_73320933", "checkpoint-73320933", "20261130"),
    73_314_141: ("a14f0e9adb524ffc900c34ed17e03431aec708f559011cd7cee730547ecb8474", "CHECKPOINT169_73314141", "checkpoint-73314141", "20261130"),
    73_307_237: ("57de805a6165e0ca70c0759e4bc47f508c82f98f09d2db0f10c75d987fcd9bd5", "CHECKPOINT169_73307237", "checkpoint-73307237", "20261130"),
    73_300_335: ("2c760f6ce36ba2b9d5b5ea764a3575c29dc4b36593e6dd76bf350a5f9a459454", "CHECKPOINT169_73300335", "checkpoint-73300335", "20261130"),
    73_293_577: ("978fdd59e4f89f387c0cf2747eb876e9df7f2e6a12862c6e884f7a4a21a70406", "CHECKPOINT169_73293577", "checkpoint-73293577", "20261129"),
    73_272_879: ("97968706fcc5b48f9baf48ea879c4bb7da5d11e76acb0976abe5f7c8c9e29a22", "CHECKPOINT169_73272879", "checkpoint-73272879", "20261128"),
}


def first(iid, transactions=False, *, bootstrap_slot=73_252_243, retry=False, third=False, interface_sha256=None):
    if retry and third:
        raise ValueError("select one checkpoint attempt")
    if third and bootstrap_slot != 73_265_924 or retry and bootstrap_slot not in (73_265_924,73_272_879,73_361_960):
        raise ValueError("no retry is registered for this checkpoint")
    pin, prefix, label, day = ROUTES[bootstrap_slot]
    supplied_pin = pin is None
    if supplied_pin:
        import re
        if not interface_sha256 or not re.fullmatch("[0-9a-f]{64}",interface_sha256):
            raise ValueError("supply the sealed interface SHA-256 for this checkpoint")
        pin = interface_sha256
    elif interface_sha256 is not None and interface_sha256 != pin:
        raise ValueError("different progress interface")
    attempt = "v2" if retry else "v1"
    if retry and bootstrap_slot == 73_272_879:
        pin = "6a572e65337eb043cf18b571a03fd16cfadff3532fd59d013f2c420884cf5582"
        prefix, label = "CHECKPOINT169_73272879_POSTGUARD", "checkpoint-73272879-postguard"
    elif retry and bootstrap_slot == 73_361_960:
        prefix, label = "CHECKPOINT169_73361960_RETRY", "checkpoint-73361960-retry"
    elif retry:
        pin = "eb5a064188cd74f45872f9dc50bda1fa5a56dad4d89cea477d59b0de2edcb302"
        prefix, label = "CHECKPOINT169_RETRY", "checkpoint-73265924-retry"
    if third:
        pin = "6966e8bf713da1b96b11b38479794adf4910f3ef2bd67bcc5ec08433b493f645"
        prefix,label,attempt = "CHECKPOINT169_THIRD","checkpoint-73265924-third","v3"
    root = prior.BASE.with_name(f"epoch169-from-{bootstrap_slot}-{day}-{attempt}")
    interface_name="INTERFACE_48_HELD.json" if third else "INTERFACE_48.json"
    raw = (root / interface_name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("changed registered epoch 169 interval")
    info = json.loads(raw)
    first_slot, last_slot = info["first_slot"], info["last_slot"]
    if first_slot != bootstrap_slot + 1 or last_slot < first_slot:
        raise ValueError("invalid registered epoch 169 slots")
    source = prior.ORIGINAL.read_bytes()
    if hashlib.sha256(source).hexdigest()!=prior.PIN:
        raise ValueError("different original progress reader")
    text = source.decode()
    bindings = (("epoch162-third-replay-20261128-v1",root.name),
                ("0489c223b03c5bbc889a1cd28b4907fa237c11dd05e10c52bee3ba78615afdb3",pin),
                ("69_998_120 <= slot <= 70_004_937",f"{first_slot:_} <= slot <= {last_slot:_}"),
                ("THIRD162_",prefix + "_"),("private-162-third","private-169-" + label),
                ("INTERFACE.json",interface_name),("SCOPE.json","SCOPE_48.json"),
                ("operator-v1/status162.py","operator-48-v3/status169.py" if third else "operator-48-v1/status169.py"),("third-162",label + "-169"),
                ("worker_start_ticks=ticks,worker_executable=str(name)","worker_start_ticks=ticks,worker_executable=str(exe.readlink())"))
    for old,new in bindings:
        if old not in text:
            raise ValueError("changed progress binding "+old)
        text = text.replace(old,new)
    if supplied_pin:
        old = "        proc.terminate()\n        proc.wait(timeout=10)\n        proc.stdout.close()"
        new = ("        proc.stdout.close()\n        proc.terminate()\n        try:\n            proc.wait(timeout=10)\n"
               "        except subprocess.TimeoutExpired:\n            proc.kill()\n            proc.wait(timeout=10)")
        if text.count(old) != 1:
            raise ValueError("unrecognized journal reader cleanup")
        text = text.replace(old,new)
    api = {"__name__":"next169_progress_event","__file__":str(__file__)}
    exec(compile(text,str(prior.ORIGINAL),"exec"),api)
    return api["first"](iid,transactions)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iid")
    parser.add_argument("--transactions",action="store_true")
    parser.add_argument("--bootstrap-slot", type=int, choices=tuple(ROUTES), default=73_252_243)
    parser.add_argument("--interface-sha256")
    parser.add_argument("--retry",action="store_true")
    parser.add_argument("--third",action="store_true")
    args=parser.parse_args()
    print(json.dumps(first(args.iid, args.transactions, bootstrap_slot=args.bootstrap_slot,retry=args.retry,third=args.third,interface_sha256=args.interface_sha256),sort_keys=True),flush=True)
