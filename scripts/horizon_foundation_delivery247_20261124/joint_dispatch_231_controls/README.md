# E231 control build and retained dispatchers

The proposed public commit descends from `c65a5d419f745ee952aadd1c79f74d1926d83172`. That ancestor's tree matches `b446ee3a562b6b70b64a0eebc0cf0784e1abe2ca`. It includes the E227 worker and parent operators, E229 worker operator, E231 production rehearsal and E256 permission checker.

Use the private checkout exclusively to build. Only publish the restored descendant including these operator files. The public branch must never point at the private checkout.

- Private build `a3e46e4c435112bcfa716f604a305508a9ce3084` has the accepted E266 private revision as its sole parent. It differs from E231 enrollment `1170b252` only in the handoff module, shared dispatch actor and one corresponding alias digest.
- Immediate restoration `b20ed5ad6b2bb61cb6864e5e7daa5c99dbfaf9b0` carries all nine E231 source mappings. Keep this value as the published restoration when constructing dispatcher scopes.
- The production contract, namespace helper and startup script supersede the earlier parent-view operators. Their original bytes are recorded under `joint_dispatch_212_264_266/history`. The historical parent-view receipts remain evidence. Repeating those already consumed parent-view operators against the current tip would fail their original tip requirement.
- An accepted rehearsal must bind the exact production startup, rehearsal, namespace and contract files, plus the expected production preflight and terminal metadata. A parent-only fixture cannot provide this evidence.
- Acceptance includes all prior selectors and runs all 20 additional selectors individually, including three ignored real-input tests. The native registry grows to 168 entries. It is a prerequisite for fleet qualification. The collector keeps its own executable and depfile schema.

## Verify the third startup rehearsal

The first service exited while reading the parent-view receipt after dropping privileges. Preserve its control files and the failure record with digest `0750a29c`. The second service reached the expected parser exit. A guard fired after the producer had exited and produced no sample. Keep its refusal with digest `e2e834df` and all prior evidence. Require a fresh third attempt, a distinct producer invocation and a complete new guard invocation set. Every invocation must still have a genuine sample identifying the producer PID. The third attempt uses the same production code. Only the seven named metadata references inside the private mount namespace are mapped to their physical files. Each mapping must preserve the original digest. The two new parent-view mirrors must be distinct immutable regular files. The host retains its original parent-only proof. The accepted receipt itself must be readable by the dropped process.

Use the reviewed operator checkout below. Publish the restored branch with this operator, the matching V3 rehearsal helper, the launcher and E227 seed correction `b549d8f2781f32a9727435d89d367cae5db8f9b3`. Each of the two E227 revisions must match its predecessor and its exact six changed files. All other original E227 and E229 worker and parent paths retain their prior digests.

```bash
O=/home/ubuntu/.jetstreamer-private/foundation212-264-266-joint-dispatch-recovery-v3-dec13
C="$O/scripts/horizon_foundation_delivery247_20261124/joint_dispatch_231_controls"
sudo -n /usr/bin/python3 -IB "$C/test_recovery.py"
sudo -n /usr/bin/python3 -IB "$C/stage_preflight.py" \
  --actor-acceptance /var/lib/jetstreamer/horizon231-99958116-production-actor-qualification-dec13-v3/accepted-actor.json "$ACCEPTANCE_SHA" \
  --source-revision "$PUBLISHED_V3" --stage "$NEW_STAGE"
```

Supply the actual V3 acceptance digest and the published revision containing that rehearsal. Use an absent private directory for the two inert documents. The launcher operator installs these exact preflight bytes with its independent V3 reader and the Rust sealer. Use the resulting `production-preflight.json` digest below. Each of the three compiler phases revalidates the same complete V3 record.


## Commands for the coordinating operator

The checkout in `O` is a permanent source for this generation. Keep it clean and pinned. The review and qualification routines check every protected path against the published descendant. Do not substitute a different checkout in the emitted compiler descriptors.

```sh
O=/home/ubuntu/.jetstreamer-private/foundation212-264-266-joint-dispatch-recovery-v3-dec13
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
