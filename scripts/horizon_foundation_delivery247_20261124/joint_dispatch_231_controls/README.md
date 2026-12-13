# E231 control build and retained dispatchers

The proposed public commit descends from `c65a5d419f745ee952aadd1c79f74d1926d83172`. Its tree matches `b446ee3a562b6b70b64a0eebc0cf0784e1abe2ca`. It includes the E227 worker and parent operators, E229 worker operator, E231 production rehearsal and E256 permission checker.

Use the private checkout exclusively to build. Only publish the restored descendant including these operator files. The public branch must never point at the private checkout.

- Private build `a3e46e4c435112bcfa716f604a305508a9ce3084` has the accepted E266 private revision as its sole parent. It differs from E231 enrollment `1170b252` only in the handoff module, shared dispatch actor and one corresponding alias digest.
- Immediate restoration `b20ed5ad6b2bb61cb6864e5e7daa5c99dbfaf9b0` carries all nine E231 source mappings. Keep this value as the published restoration when constructing dispatcher scopes.
- The production contract, namespace helper and startup script supersede the earlier parent-view operators. Their original bytes are recorded under `joint_dispatch_212_264_266/history`. The historical parent-view receipts remain evidence. Repeating those already consumed parent-view operators against the current tip would fail their original tip requirement.
- An accepted rehearsal must bind the exact production startup, rehearsal, namespace and contract files, plus the expected production preflight and terminal metadata. A parent-only fixture cannot provide this evidence.
- Acceptance includes all prior selectors and runs all 20 additional selectors individually, including three ignored real-input tests. The native registry grows to 168 entries. It is a prerequisite for fleet qualification. The collector keeps its own executable and depfile schema.

## Commands for the coordinating operator

The checkout in `O` is a permanent source for this generation. Keep it clean and pinned. The review and qualification routines check every protected path against the published descendant. Do not substitute a different checkout in the emitted compiler descriptors.

```sh
O=/home/ubuntu/.jetstreamer-private/foundation212-264-266-joint-dispatch-operator-dec13
C="$O/scripts/horizon_foundation_delivery247_20261124/joint_dispatch_231_controls"
Q=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-controls-v1023-dec13-v1
sudo -n /usr/bin/python3 -IB "$C/test_prepare.py"
sudo -n /usr/bin/python3 -IB "$C/prepare.py" inspect
```

After the real production preflight is sealed, bind its receipt digest to `PREFLIGHT`. The review regenerates all 19 files in memory. Use the returned `aggregate_sha256` as `APPROVED` after checking the role descriptors and receipt. Preparing writes only to an absent, generation-specific directory. The generated scripts recheck the preflight and current source containment before sealing or running.

```sh
sudo -n /usr/bin/python3 -IB "$C/prepare.py" review --preflight-sha "$PREFLIGHT"
sudo -n /usr/bin/python3 -IB "$C/prepare.py" prepare --preflight-sha "$PREFLIGHT" --aggregate-sha "$APPROVED"
sudo -n /usr/bin/python3 -IB "$Q/seal-kits.py"
sudo -n /usr/bin/python3 -IB "$Q/qualify.py" native collector fleet
```

Each compiler needs its own fresh fit with the accepted E266 roster, the controller projection, physical cores 8–11 and excluded siblings 72–75. Limits are 6 GiB memory, zero swap, 128 MiB persistent output and 180, 180 and 240 seconds respectively. When operating one compiler at a time, use the same qualifier with that single role argument. Each successor verifies all earlier successes, identities and drains. Stop at the first refusal. Preserve any unsuccessful attempt.

| Role | Command vectors | Dependencies | Compiled paths | Exact tests |
| --- | ---: | ---: | ---: | ---: |
| native | 3 | 34 | 341 | 207 |
| collector | 5 | 56 | 151 | 330 |
| fleet | 3 | 34 | 712 | 69 |

Check the native release, three acceptances and all three physical drains. Complete the three independent dispatcher transitions and the report compatibility checks before new E231 admission. Future E227 and E229 replay owners still require matching census support. Nothing in this operator authorizes publication, replay or delivery.
