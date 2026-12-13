"""Read all three confirmed installations as immutable historical evidence."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
EPOCHS=("212","264","266")
TRANSITION_SHA="8d4fe7952d06548dd7690229a33c33c1ffcc34b4813eddcd60dc06e81ff1479f"

def receipts(epoch, digest):
    assert __debug__ and epoch in EPOCHS and re.fullmatch("[a-f0-9]{64}",digest)
    source=HERE/"transition.py"
    assert hashlib.sha256(source.read_bytes()).hexdigest()==TRANSITION_SHA
    t=SimpleNamespace(**runpy.run_path(str(source),init_globals=dict(EPOCH=epoch)))
    h=t.A.original()["helper"]()
    report=t.evidence(h,digest)
    assert report["schema"]==f"foundation-epoch{epoch}-after231-dispatch-report-v1"
    assert report["installed_only"] and not report["publication_authorized"] and not report["prior_custody_mapping"]
    refs=report["additive_references"]
    plan=h["bound"](refs["prepared"])
    assert plan["controls"]["compiler_plan"]==h["reference"](t.KITS_DOCUMENT)
    assert plan["controls"]["previous"]==t.PREVIOUS
    assert plan["scope"]==refs["scope"] and plan["registration"]==t.REGISTRATION
    return dict(epoch=epoch,refs=refs,controls=plan["controls"],boot=plan["boot_id"])

def same_release(proofs):
    assert set(proofs)==set(EPOCHS)
    base=proofs["212"]
    for epoch,proof in proofs.items():
        assert proof["epoch"]==epoch and proof["boot"]==base["boot"] and proof["boot"]
        assert proof["controls"]==base["controls"]
        for role in ("native","collector","fleet","roster_release"):
            assert proof["refs"][role]==base["refs"][role]
    for key in ("registration","watcher","worker_scope","verified_installation","scope","installation"):
        for subkey in ("path","sha256"):
            assert len({entry["refs"][key][subkey] for entry in proofs.values()})==3
    return dict(schema="foundation-after231-three-dispatch-installations-v1",
                references={k:v["refs"] for k,v in proofs.items()},controls=base["controls"],
                boot_id=base["boot"],installation_only=True,publication_authorized=False,
                verification_admitted=False,replay_admitted=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_sha",nargs=3,help="Verified digests in epoch order 212, 264 and 266")
    print(json.dumps(same_release({e:receipts(e,h) for e,h in zip(EPOCHS,p.parse_args().verified_sha,strict=True)}),sort_keys=True))

if __name__=="__main__":
    main()
