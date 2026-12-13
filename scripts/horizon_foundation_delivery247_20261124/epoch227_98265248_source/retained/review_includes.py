"""Reproduce the three compiler includes from held checkpoint metadata only."""
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE/"bind_prefix.py"))
BINDING=Path("/home/ubuntu/.jetstreamer-private/epoch227-98265248-actual-prefix-v997-dec12/native-binding.json")
SUM="8a17302b45292bb2c5cda078449f5c997670dd5b9baac9a6a6ee994976b7c1c8"
CONTROLS={"launch","manifest","terminal","full","full_drain","strict","strict_drain","strict_result",
          "original_failure","comparison_plan","collector_closure"}


def validate(binding, documents, old):
    assert set(documents)==CONTROLS
    assert binding["original_unit_succeeded"] is False and binding["producer_invocation"]==B["IID"]
    assert binding["terminal_raw_next_write_version"]==112232703399
    assert binding["full_drain"]["sha256"]==B["FULL_SHA"] and binding["strict_drain"]["sha256"]==B["STRICT_SHA"]
    full=documents["full"]
    terminal=documents["terminal"]
    assert terminal["launch"]==binding["launch"] and full["terminal"]==binding["terminal"]
    assert terminal["producer_drained"] is terminal["guard_drained"] is True
    assert terminal["invocation_id"]==documents["launch"]["invocation_id"]==B["IID"]
    assert terminal["private_output"]==binding["archive"] and full["manifest"]==binding["manifest"]
    assert all(full["archive"][k]==v for k,v in binding["archive"].items())
    assert (full["positions"],full["blocks"],full["skipped_slots"])==(40250,37800,2450)
    assert full["full_poh_verified"] is full["verified"] is True and full["publication_authorized"] is False
    drain=documents["full_drain"]
    assert drain["completion"]==binding["full"] and drain["verifier_invocation"]==full["verifier_invocation"]
    assert drain["verifier_drained"] is drain["guarded_producer_closed"] is True
    assert documents["strict_drain"]["completion"]==binding["strict"]
    s=documents["strict_result"]
    assert s["strict_overlap_accepted"] is True and s["normalization_authorized"] is s["publication_authorized"] is False
    assert s["successor_invocation"]==B["IID"] and s["successor_archive"]==binding["archive"]
    assert s["successor_terminal"]==binding["terminal"] and s["successor_verification"]==binding["full"]
    assert s["successor_drain"]==binding["full_drain"]
    assert (s["positions"],s["blocks"],s["skips"])==(32214,30300,1914)
    assert s["raw_write_versions"]=={"start":112109474228,"end":112208418753}
    B["validate_recovery"](dict(completion=binding["full"],drain=binding["full_drain"]),
       documents["strict"],documents["strict_drain"],documents["original_failure"],documents["comparison_plan"],
       s,documents["collector_closure"])
    profile=dict(semantic_contract=dict(observed_retained_checkpoints=old["observed_checkpoints"]))
    rows=B["prefix_rows"](documents["manifest"],binding["archive"]["sha256"],s["retained_checkpoints"],profile)
    assert rows["98257605"]["next_write_version"]==binding["terminal_raw_next_write_version"]
    return rows


def render():
    b=B["obj"](B["ref"](BINDING,SUM), BINDING)
    payload={k:B["read"](b[k],Path(b[k]["path"]),manifest=k=="manifest") for k in CONTROLS}
    raw=(HERE/"previous-source.json").read_bytes()
    assert sha256(raw).hexdigest()=="6650b67b646311580d42c81e92cd7e164d952086cc1e1feb3b84c00d8daf76ec"
    rows=validate(b,{k:json.loads(v) for k,v in payload.items()},json.loads(raw))
    identity=('pub(super) const MANIFEST_SHA: &str = "' + b["manifest"]["sha256"] + '";\n'
              'pub(super) const ARCHIVE_SHA: &str = "' + b["archive"]["sha256"] + '";\n').encode()
    return {"retained_98265248-predecessor.json":payload["manifest"],
            "retained_98265248-checkpoints.json":B["encode"](rows),
            "retained_98265248_identity.rs":identity}


if __name__=="__main__":
    assert __debug__ and sys.argv[1:]==["--review-includes"]
    print(json.dumps({k:v.decode("utf-8") for k,v in render().items()}))
