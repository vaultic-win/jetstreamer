"""Prepare the epoch 264 same-cutoff qualification from the verified 231 procedure."""

from hashlib import sha256
import os
from pathlib import Path


BASE = Path("/var/lib/jetstreamer")
TEMPLATE = BASE / "horizon231-99934488-retained-linked-controls-v3/qualify.py"
KIT = BASE / "horizon264-114079612-retained-linked-controls-v2"
SCOPE = "264-114079612"


def rewrite(raw, before, after):
    assert raw.count(before) == 1, before
    return raw.replace(before, after)


def render(raw):
    assert sha256(raw).hexdigest() == "e785023b14e1784d0aa41fc044b30ab95f17466afe32b71b9f9525b109e65084"
    text = raw.decode().replace("231-99934488", SCOPE).replace("controls-v3", "controls-v2")
    text = text.replace("compiled epoch 231", "compiled epoch 264")
    text = rewrite(text, 'RECOVERY = BASE / "horizon264-v846-fleet-validation-recovery-v1"\n', "")
    begin = text.index('        recovered = bound(ref(RECOVERY / "recovered.json"))')
    end = text.index('        census_root = ', begin)
    text = text[:begin] + '''        baseline = release["fleet"]
        assert baseline == ref(baseline["path"])
        assert release["binding"] == ref(release["binding"]["path"])
        assert release["schema"] == "foundation-epoch231-99934488-retained-fleet-release-v1"
''' + text[end:]
    text = rewrite(text, '''            support = {}
            if VERIFY230''', '''            support = {}
            watcher = "epoch231-99934488-retained-terminal-v1.service"
            if watcher in running - catalogued.keys():
                state231 = BASE / "horizon231-99934488-retained-runtime-v1"
                watcher_ref = ref(state231 / "terminal-watcher.json")
                proof = bound(watcher_ref)
                owner = props(watcher)
                if owner["ActiveState"] != "active" or any(owner[k] != v for k, v in proof["watcher"].items()):
                    print("epoch 231 terminal watcher changed during the census", flush=True)
                    return
                assert proof["unit"] == watcher and proof["registration"] == ref(state231 / "cadence-registration.json")
                assert proof["publication_authorized"] is False
                assert (owner["AllowedCPUs"], owner["MemoryMax"], owner["MemorySwapMax"]) == ("9", str(2 << 30), "0")
                support[watcher] = {"owner": owner, "receipt": watcher_ref, "home_bytes": 64 << 20}
            if VERIFY230''')
    text = rewrite(text, 'foundation-epoch264-114079612-retained-controls-shadow-v1',
                         'foundation-epoch264-114079612-retained-split-fleet-shadow-v1')
    text = rewrite(text, '                **snapshots, "same_cutoff_equivalent": True, "admission_issued": False,',
                         '''                "previous_fleet": baseline, "profile": build["profile"],
                "fleet": artifacts["jetstreamer-r2"], "roster": artifacts["horizon-native262-foundation-roster"],
                "collector": artifacts["horizon266-overlap-compare"],
                **snapshots, "same_cutoff_equivalent": True, "admission_issued": False,''')
    compile(text, str(KIT / "qualify.py"), "exec")
    return text.encode()


if __name__ == "__main__":
    raw = render(TEMPLATE.read_bytes())
    assert os.geteuid() == 0
    output = KIT / "qualify.py"
    with output.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o400)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(KIT, os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    print(sha256(raw).hexdigest())
