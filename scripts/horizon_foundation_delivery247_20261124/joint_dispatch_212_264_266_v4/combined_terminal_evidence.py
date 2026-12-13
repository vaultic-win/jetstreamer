"""Combine original verifier launches and unused dispatchers replaced for E231."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import runpy

HERE = Path(__file__).resolve().parent
EPOCHS = ("212", "264", "266")


def reader(name, digest):
    path = HERE / name
    assert __debug__ and path.resolve(strict=True) == path
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    return runpy.run_path(str(path))


T = reader("terminal_dispatch.py", "ae7ceba77ab60cd30d0f7d66505a8a4717ec324ff5edd328d0971ab689ad0fd1")
I = reader("combined_evidence.py", "495bedafa153d242560d80c0e8af033c59a6e0f40b4170079491f59ca449ba7d")


def combine(proofs, terminal):
    assert set(proofs).isdisjoint(terminal) and set(proofs) | set(terminal) == set(EPOCHS)
    if not terminal:
        return I["same_release"](proofs)
    controls = None
    for epoch, proof in proofs.items():
        assert epoch == proof["epoch"] and proof["boot"].replace("-", "") == T["BOOT"]
        controls = controls or proof["controls"]
        assert proof["controls"] == controls
        for key in ("native", "collector", "fleet", "roster_release"):
            assert proof["refs"][key] == next(iter(proofs.values()))["refs"][key]
    for epoch, refs in terminal.items():
        assert refs["launch"] == T["launch_ref"](epoch, refs["launch"]["sha256"])
        assert T["_lineage"](epoch).items() <= refs.items()
    refs = {e: v["refs"] for e, v in proofs.items()} | terminal
    for key in ("registration", "watcher", "worker_scope", "scope", "installation"):
        for subkey in ("path", "sha256"):
            assert len({v[key][subkey] for v in refs.values()}) == 3
    return dict(schema="foundation-after231-terminal-dispatch-coverage-v1",
                references={k: v["refs"] for k, v in proofs.items()}, terminal_dispatches=terminal,
                controls=controls, boot_id=T["BOOT"], installation_only=True,
                publication_authorized=False, verification_admitted=False, replay_admitted=False)


def resolve(values):
    proofs, terminal = {}, {}
    for epoch, text in zip(EPOCHS, values, strict=True):
        assert re.fullmatch("(?:terminal:)?[0-9a-f]{64}", text)
        if text.startswith("terminal:"):
            terminal[epoch] = T["evidence"](epoch, T["launch_ref"](epoch, text.split(":")[1]))
        else:
            proofs[epoch] = I["receipts"](epoch, text)
    return combine(proofs, terminal)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", nargs=3, help="Ordered 212, 264, 266 installation digest or terminal:LAUNCH_SHA")
    print(json.dumps(resolve(parser.parse_args().proof), sort_keys=True))
