"""Check installed peer dispatchers. The release verifies each selected closure separately."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
EPOCHS = ("212", "231", "264", "266")
TRANSITION_SHA = "6412044e5e22f98b564cca94fef270429548b93a0f61ecc64d14ca1a393e12d4"


def receipts(epoch, digest):
    assert __debug__ and epoch in EPOCHS and re.fullmatch("[a-f0-9]{64}", digest)
    source = HERE / "transition.py"
    assert source.resolve(strict=True) == source and hashlib.sha256(source.read_bytes()).hexdigest() == TRANSITION_SHA
    t = SimpleNamespace(**runpy.run_path(str(source), init_globals=dict(EPOCH=epoch)))
    h = t.A.original()["helper"]()
    report = t.evidence(h, digest)
    assert report["schema"] == f"foundation-epoch{epoch}-after229-dispatch-report-v1"
    assert report["installed_only"] and not report["publication_authorized"] and not report["prior_custody_mapping"]
    refs = report["additive_references"]
    plan = h["bound"](refs["prepared"])
    assert plan["controls"]["compiler_plan"] == t.prepared_kits(t.PREPARED) == h["reference"](t.KITS_DOCUMENT)
    assert plan["controls"]["previous"] == t.PREVIOUS
    assert plan["scope"] == refs["scope"] and plan["registration"] == t.REGISTRATION
    assert refs["verified_installation"] == t.A.ref(t.NEW / "verified-installation.json", digest)
    return dict(epoch=epoch, refs=refs, controls=plan["controls"], boot=plan["boot_id"])


def same_release(proofs, closed):
    assert __debug__ and isinstance(closed, list) and len(set(closed)) == len(closed)
    assert closed == [e for e in EPOCHS if e not in proofs] and set(proofs) == set(EPOCHS)-set(closed)
    controls, boot = None, None
    if proofs:
        base = next(iter(proofs.values()))
        boot = base["boot"]
        assert re.fullmatch("[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", boot)
        packet = base["controls"]
        controls = dict(compiler_plan=packet["compiler_plan"], roster_release=packet["release"])
        for name in ("native", "collector", "fleet"):
            controls[name] = packet["controls"][name]["acceptance"]
        for epoch, proof in proofs.items():
            assert proof["epoch"] == epoch and proof["boot"] == boot
            assert proof["controls"] == packet
            for role in ("native", "collector", "fleet", "roster_release"):
                assert proof["refs"][role] == controls[role]
            for row in proof["refs"].values():
                assert row.keys() == {"path", "sha256"} and Path(row["path"]).is_absolute()
                assert re.fullmatch("[a-f0-9]{64}", row["sha256"])
        for key in ("registration", "watcher", "worker_scope", "verified_installation", "scope", "installation"):
            for subkey in ("path", "sha256"):
                assert len({entry["refs"][key][subkey] for entry in proofs.values()}) == len(proofs)
    return dict(schema="foundation-after229-four-dispatch-installations-v1",
                references={k:proofs[k]["refs"] for k in EPOCHS if k in proofs}, closed=closed, controls=controls,
                boot_id=boot, installation_only=True, publication_authorized=False,
                verification_admitted=False, replay_admitted=False)


def combine(choices):
    selected = dict(zip(EPOCHS, choices, strict=True))
    assert all(value == "closed" or re.fullmatch("[0-9a-f]{64}", value) for value in choices)
    closed = [e for e, value in selected.items() if value == "closed"]
    return same_release({e:receipts(e, d) for e, d in selected.items() if e not in closed}, closed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("choices", nargs=4, help="Verified installation digest or closed in order 212, 231, 264, 266")
    print(json.dumps(combine(parser.parse_args().choices), sort_keys=True))
