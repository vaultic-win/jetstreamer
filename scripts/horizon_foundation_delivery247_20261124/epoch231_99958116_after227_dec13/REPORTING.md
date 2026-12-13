# E231 and E229 after the E227 dispatcher switch

The producer and verifier setup is in `../epoch231_99958116_production_dec13/README.md`. The joint control builder supplies the privately compiled and restored revisions and then publishes the gate generated for its actual contract. The operator revision must contain that gate. This adapter adds reporting source only. It performs no installation, service launch, sampling or publication.

## Render the source map

Run the E227 V7 transform first. Pass the eleven resulting source strings and their SHA-256 map to the joint transform. Do this before rebinding the next cadence, or supply the new independently authenticated manifest through `adapt_rolled`. A role name is a basename. Hash the UTF-8 bytes exactly, including a trailing newline if present.

```python
import hashlib, json, runpy
from pathlib import Path

scripts = Path("scripts/horizon_foundation_delivery247_20261124")
joint = scripts / "epoch231_99958116_after227_dec13"
v7 = runpy.run_path(str(scripts / "epoch227_98265248_reporting_v7/adapt.py"))
transform = runpy.run_path(str(joint / "adapt_joint.py"))
check = runpy.run_path(str(joint / "inspect_joint_sources.py"))
# original and pins are the eleven authenticated *-joint256a.py roles.
previous = v7["adapt"](original, pins)
hashes = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in previous.items()}
assert check["manifest"](previous) == transform["V1054"]
next_roles = transform["adapt"](previous, hashes)
review = check["validate"](previous, next_roles, transform["V1054"])
assert review["manifest"] == "946b8af0de17b5597e8dc5746ae675106264e8f58bd207b1a16656c6cae40bc0"
```

The authorized V1054 input manifest file is `b9379d4db77c84c04513456fd5d630f12e2ec0af06c35e08da2f6e75c7d5f09e`. Use only its eleven named Python roles. The E227 V7 output hash is `cb3d1d56ef71e1e7b8c80f8a00d6e05dc595e393d23e6708d3b134bdc09cbb97`, computed as SHA-256 of `json.dumps(hashes, sort_keys=True).encode()`. The output names end in `-joint231229a.py`. All five imported-role digests are rebound after renaming. The static review parses eleven roles and ten internally hashed helpers.

For a later E227 V7 source generation, supply its own independently recorded SHA-256 of the sorted digest map. Preserve the E256 owner check in the donor. The transformer does not match or replace the dashboard invocation. If a source anchor changes, review that specific change before generating a new adapter.

```python
next_roles = transform["adapt_rolled"](previous, hashes, accepted_manifest_sha, "-joint227v7a.py")
review = check["validate"](previous, next_roles, accepted_manifest_sha)
```

No role is imported by the transformer. The V1054 output remains dated V1054. Apply the ordinary cadence changes before using it for a new cut and rehash every affected role.

## Attach the new activation

Keep the complete existing override, including the E227 V7 registration and original automatic installation, the verified E253 completion and status deletion, and the E256 delivery claim. Preserve all historical control selectors. Add one top-level packet using the actual references, each a dictionary with `path` and `sha256`.

```python
metadata = runpy.run_path(str(joint / "report_joint.py"))
assert metadata["KEY"] not in overrides
overrides[metadata["KEY"]] = metadata["activation"](qualified, transition, registrations)
```

- `qualified` is the actual joint `229-99001853-joint-controls-after227-dec13-v5/qualified-controls.json` under the private audit directory.
- `transition` is the new E227 `horizon227-98265248-private-verification-after231-229-dec13-v1/installation.json` under `/var/lib/jetstreamer`. It binds each original worker scope, retained dispatcher link, replacement link and original collector link.
- `registrations` starts as `{}` only after a genuine transition. Add `"231"` after both E231 receipts exist, and `"229"` after both E229 receipts exist. Each value is `dict(registration=ref(peer["REG"]), watcher=ref(peer["WATCH"]))` for `peer = metadata["PEERS"][epoch]`. An E229-only claim, a missing watcher, stale paths, a duplicated invocation and a packet that hides an existing registration are rejected.
- Before the dispatcher transition, omit this packet. Do not replace any pre-existing top-level native or fleet acceptance in the historical override. The loaded configuration selects the three new builds only after authenticating the transition and all three compiler receipts.

The normal native observer and fleet calculation use all present owners. The reporter checks each new slot boundary, invocation, process, root and evidence chain. Only the historical membership check receives a reduced list after current membership is validated. Memory, storage, the complete owner census and E256 pricing remain intact. Earlier failure metadata moves under `interrupted_checkpoint`. Verification credit requires independent evidence for the current invocation. E231 runs its full and strict checks in one verifier. E229 needs the separate strict comparison after full PoH.

## Offline checks

Run `test_report_joint.py`, `test_joint_claims.py` and `test_joint_review.py` with `/usr/bin/python3 -IB`. Their dictionaries are synthetic and rely on local metadata source only. The static review plus these fifteen tests do not imply successful operational reporting, admission or verifier execution.
