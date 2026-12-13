# Epoch 264: retained successor through 114156709

This additive source replaces the unbuilt `c9f50b70c94e` proposal's failed V1 predecessor with actual V3 producer `b89da0d1590444719e8a5f9fd574f6a4`. It changes no running profile, asset, worker, roster or receipt. Base: `8c3ebd0ba`.

## Separate preparation and closure

The Rust binary has two commands:

- `prepare NEW_OUTPUT` validates original entry ranges, finalized RPC census, five exact checkpoint names, the immutable historical prospect, actual V3 profile and registration, the prior Bank/custody metadata, and fresh GCS metadata `64114d71`. Its static output explicitly leaves predecessor full-PoH, strict-overlap, physical closure and current held-input identity gates false. It does not stat held payloads, open archives, contact a service, or admit a successor.
- `close PREPARED SHA256 CLOSURE_REFERENCES SHA256 NEW_OUTPUT` revalidates preparation and requires genuine V3 terminal, full PoH, strict overlap, completion, verifier launch/drain/admission, producer PID1 exit, terminal watcher and physical closure references. It then rechecks held-input and closed-output filesystem identities. The resulting candidate still authorizes neither replay nor publication.

Preparation can be qualified before predecessor closure. Synthetic Rust tests never read real closure receipts. The old source's `real_closure_and_mutations` test unnecessarily gated compilation on an unfinished producer; that dependency is removed. No passing fixture substitutes for production evidence.

Full successor: **114128537–114156709**, 28,173 positions, 26,800 blocks, 1,373 skips, 30,951,839,983 indexed bytes. Retained overlap: 20,740 positions through 114149276, 19,700 blocks, 1,040 skips. New tail: 7,433 positions, 7,100 blocks, 333 skips, 8,071,111,948 indexed bytes. The eventual successor comparison must preserve every record field and all ten checkpoint fields with **no raw-write-version translation**.

The actual predecessor's gates are distinct: full PoH covers 20,740 positions through 114149276; its strict overlap covers 13,316 positions through 114141852 and raw cursor range 182944945730–183010474163. The successor's future strict endpoint is the actual V3 terminal Bank's cursor, still unknown at source preparation time.

## Exact late closure references

Root supplies a new immutable JSON document:

```
{
  "schema": "foundation-264-114156709-v3-closure-references-v1",
  "prepared": {"path": "ACTUAL_STATIC_OUTPUT", "sha256": "ACTUAL_SHA256"},
  "receipts": {
    "terminal": {"path": ".../horizon264-114149276-retained-disk-v3/terminal.json", "sha256": "ACTUAL_SHA256"},
    "full_poh": {"path": ".../horizon264-114149276-retained-private-verification-v3/poh-completion.json", "sha256": "ACTUAL_SHA256"},
    "strict_overlap": {"path": ".../horizon264-114149276-retained-private-verification-v3/strict-overlap.json", "sha256": "ACTUAL_SHA256"},
    "completion": {"path": ".../horizon264-114149276-retained-private-verification-v3/completion.json", "sha256": "ACTUAL_SHA256"},
    "launch": {"path": ".../horizon264-114149276-retained-private-verification-v3/launch.json", "sha256": "ACTUAL_SHA256"},
    "drain": {"path": ".../horizon264-114149276-retained-private-verification-v3/verified-drain.json", "sha256": "ACTUAL_SHA256"},
    "admission": {"path": ".../horizon264-114149276-retained-private-verification-v3/admission.json", "sha256": "ACTUAL_SHA256"},
    "pid1_exit": {"path": "EXACT_TERMINAL_PID1_EXIT_REFERENCE", "sha256": "ACTUAL_SHA256"},
    "watcher": {"path": ".../horizon264-114149276-retained-disk-v3/terminal-watcher.json", "sha256": "ACTUAL_SHA256"},
    "physical_closure": {"path": "ACTUAL_ROOT_OBSERVATION", "sha256": "ACTUAL_SHA256"},
    "guard_late_event": null
  },
  "publication_authorized": false
}
```

Ellipses mean `/var/lib/jetstreamer`; this example is documentation, not executable input. The physical export is root-generated **after real closure**, schema `foundation-264-114149276-v3-physical-closure-v1`. Required fields are enforced in `physical_policy`:

- exact terminal and verifier-drain refs; current boot ID; producer and verifier IIDs;
- complete producer, watcher, verifier, guard and timer property snapshots; producer PID 252497 no longer alive; exact V3 run root; empty `remaining_cgroup_members` and `remaining_mounts`;
- `pid1_success`, keyed by the exact producer/watcher/verifier unit, with normalized `{unit, invocation_id, cursor, boot_id, pid: 1, result: "success"}` from actual PID1 journal evidence. Cursors must equal the accepted admission/drain cursors;
- `publication_authorized: false`.

The ordinary guard branch requires inactive/success/zero status. A failed guard is allowed only for the existing V3 verifier's exact post-success branch: exit-code 1, exact `guarded producer disappeared without a stop intent` event, same guard IID and boot, and `producer_exit < guard_start <= event <= guard_exit`. Root supplies that actual journal JSON as `guard_late_event`. Other guard failures, absent evidence and failures while the producer was alive are rejected.

This export protocol is source-only and has not been run against future closure. Parent must review/bind its physical collector to actual V3 receipts; a startup receipt or populated JSON fixture is not sufficient evidence.

## Reuse and qualification plan

Reuse the **unchanged** parent executable `4e33c2fc`, stock v1.7.15 worker `88581898`, held cold bootstrap `a56c5903`, Bank witness `11ce6c2e`, and seven held input identities. No bootstrap download is needed. Do not clone or restore another copy of those held inputs.

The actual V3 profile confirms only destination relocation from the historical V1 input bindings. Existing workerless namespace `6736057a` and copied-worker EOF `f910a36d` receipts are donor evidence, not exact successor qualification. Prefer reusing their reviewed helpers and executable hashes with a new target/profile/namespace binding. Qualify the changed destination root, endpoint, five-checkpoint list and EOF behavior with bounded fixtures. No parent/worker recompilation is indicated merely by the new slot; compiled control/collector routes still require their exact source and feature union qualification. Preserve all running lanes.

`prospective-budget.json` extends historical post-restore growth to the new endpoint. Anchored estimates reach **669,820,864,013 bytes (623.82 GiB)**; the proportional stress estimate is **722,661,688,999 bytes (673.03 GiB)**. Proposed tree cap: **704 GiB**, plus 10 GiB guard sampling and 128 MiB evidence, totaling **766,785,880,064 bytes**. This exceeds the operator's 384+100 GiB minimum. The predecessor's 484 GiB cap is not a successor estimate. The later V4 wrapper's `../epoch264_114156709_compiler_v4/growth-budget-v2.json` adds the actual V3 checkpoint, latest measured slope and separate 640/672/688/704 GiB alternatives with retained-output overlap; it does not change this historical 704 GiB proposal or the running 484 GiB cap. Refine the forecast with actual V3 closure measurements when provided. No inactive future growth is reserved; count retained predecessor files through actual occupancy until qualified retirement.

`qualification-recipe.json` retains donor rustc, three exact dependencies and commands. It is inert. Source tests and static execution can use a bounded 1 GiB, 128 MiB evidence, 120-second compiler job after root's fresh fit. CPU selection and exact latest full roster, **including E231**, remain unbound because that control qualification was in progress. Do not run the recipe until root binds source publication, actual executable/dependency identities, full current roster, fit, timing and real PID1 compiler drain. The late `close` command is a separate operation after genuine closure.

## Validation performed

- Twelve offline source/metadata/recipe contract tests passed using only the five explicitly named small metadata files and source text.
- `rustfmt --edition 2024` parsed and formatted the Rust source.
- Eleven pure Rust tests are prepared for native qualification, including wrong V1/V2 registrations, input drift, GCS drift, zero/overflow/noncontiguous extents, normal/late guard branches, independent full/strict/PID1 gates, missing checkpoint fields and physical closure mutations. **They have not been compiled or executed.**
- No build, resource probe, host census, payload read, staging, service, transfer, cleanup, remote action or push was performed.
