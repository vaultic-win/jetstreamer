# Enroll a replay lane

Use this guide for a fresh replay on an authorized Linux host. The examples use epoch 253. Replace each placeholder and path with approved values. An existing campaign must keep its original state and artifact root. Use the [storage guide](README-storage.md) for host and recovery prerequisites and the [publishing guide](README-publishing.md) for reader and R2 qualification.

## Start paused

Run as the operator who will own the controller and personal Google login. Keep state and artifacts in separate private directories on the designated campaign filesystem. Use canonical absolute paths, private mode `0700` directories and regular single-link inputs. Use a systemd user manager with delegated cgroup v2 resources. Keep one writer per campaign.

```text
generation-supervisor --state /srv/campaign/state init --range 253-253 --artifacts /srv/campaign/work
generation-supervisor --state /srv/campaign/state doctor
generation-supervisor template
```

Save the template locally as `/srv/campaign/config.json`. Keep credentials out of it. `doctor` shows the campaign UUID and node. The campaign range determines inventory coverage. The nonempty `assigned` array selects epochs authorized for execution.

## Optional device limits for execution lanes

The default executor runs in the systemd user manager. When a shared host needs hard device bandwidth limits and its user manager lacks I/O delegation, an operator with existing PID 1 launch authority can opt in through the reviewed configuration. For example, a single physical block device could use these fields within `limits`.

```json
{
  "max_lanes": 1,
  "cpu_per_lane": 4,
  "acquisition_runtime_secs": 14400,
  "delivery_runtime_secs": 259200,
  "system_scope": {
    "cpu_quota_percent": 200,
    "devices": [
      {"path": "/dev/nvme0n1", "major": 259, "minor": 0, "read_bps": 33554432, "write_bps": 16777216}
    ]
  }
}
```

Replace the example with the actual device paths and decimal major and minor numbers. For stacked storage include the filesystem device and each physical backing device. Inspect the block topology and effective `io.max` on the target host. Rates are bytes per second per device. A quota of 100 permits one CPU's worth of time across the selected cores. Without a separate aggregate budget, a PID 1 configuration accepts only one lane.

For concurrent historical lanes, provide `limits.system_scope_budget` in the same format as `system_scope`. Keep the same device paths, major and minor numbers and snapshot pressure policy. Each device must cover `max_lanes` times both per-lane rates and the total CPU quota must cover every scope. For four lanes with the example above, the minima are 400 percent CPU, 134217728 read bytes/s and 67108864 write bytes/s. Each guardian enforces the original per-lane limits. The budget checks the sum of those limits at configuration time. Account separately for the controller's maintenance reads and other host workloads.

Use `initial_lanes` to trial higher concurrency as real replays demonstrate progress. Every order still needs distinct CPUs, sufficient RAM and disk, a qualified producer, a reader and an exclusive assignment. This budget excludes live capture and never adds assignments. Existing single-epoch backfill approvals and images retain their original scope.

The guardian checks the signed `ram_floor` in bytes against host `MemAvailable` before execution and while it monitors the job, including final verification. A failed check stops the job and preserves the evidence for reconciliation. This check continues independently if the controller exits. Allow extra headroom for the validator's peak demand and filesystem cache.

During a local bootstrap or replay checksum scan, the monitor shows which file the guardian is reading and the bytes checked so far. These reads earn no replay or transfer credit. In a PID 1 scope the guardian also checks limits during recovery of a staged or installed snapshot. An interrupted scan must verify the file again before accepting it.

Scope limits cover the guardian and its children. In a PID 1 scope the guardian also paces snapshot checksum and diagnostic copy reads at the lowest configured device read rate, including cache hits. It can read up to 1 MiB immediately and pays for each chunk before reporting it. Time spent reading and hashing counts toward the interval. Budget a full pass for handoff and another for replay setup. At 16 MiB/s each pass over a 108 GB snapshot takes at least 107 minutes.

The scoped forecast reserves at least one snapshot read during acquisition and another during replay setup. During a local scan, only a fresh byte offset from the matching guardian reduces the reservation. Waiting for I/O pressure to clear leaves the remaining work unchanged. The estimate is for planning only. Pressure pauses can extend either pass and do not extend the worker deadline.

For a busy shared host, you can add `snapshot_io_pause_bp` inside `system_scope`. The value is the full I/O pressure threshold in basis points, from 1 to 10000. For example, 50 means 0.50%. Omitting the field preserves the original rate-only policy.

With this option, the guardian samples the host's `/proc/pressure/io` full `avg10` before snapshot checks and diagnostic copies, then at most once per 250 ms between chunks. At or above the threshold, it waits for ten consecutive seconds of lower readings before issuing another chunk. During the wait, a gap over one second restarts the quiet period. The ordinary safety checks and deadlines continue, and waiting adds no progress. Unavailable or malformed pressure data fails the operation. Budget extra time for these pauses. This setting leaves the node, network transfers, maintenance and archive reads unchanged. Keep the independent watchdog in place since previously issued I/O can still complete.

The controller separately paces maintenance reads for file manifests at the lowest configured read rate, in chunks of at most 1 MiB. Pause, shutdown or lease expiry can interrupt a scan. A later attempt rechecks the files. Budget both readers when they overlap. For a hard ceiling on the controller, including metadata and read-ahead, give its service separate kernel limits. Check combined resource use with the live validator and independent host safeguards before admission.

With either scope type you can set independent stage deadlines in seconds. Acquisition defaults to 7,200 and delivery to 86,400. Replay still uses `max_runtime_secs`. Each accepts 60 seconds through 90 days. Allow time for all local verification passes, remote transfer, readback and playback under the chosen caps. Before dispatch, the remaining ownership lease must cover the whole stage plus 125 seconds.

This requires systemd with `--expand-environment=no`, cgroup v2, and existing non-interactive authorization for the system launch. Do not grant general sudo privileges to enable this option. The controller stays unprivileged. The system scope drops to the caller's ordinary UID and GID with no new privileges before running any campaign code. The controller checks the unique scope, PID, executable, peer credentials, effective CPU set and the kernel's CPU, memory, swap, task and I/O limits before sending the job token. Delivery credentials travel on the private socket and are excluded from the launcher arguments and environment. A failed launch retains the order for normal reconciliation. There is no fallback to a user scope.

The executor walks the kernel block graph and refuses incomplete coverage. It rechecks effective limits while processing the snapshot, running the child and verifying the final archive. A recorded violation disqualifies that operation even after a restart. With this option, modern Agave replay uses the on-disk accounts index, a 512 MiB input window and a single snapshot unpack pass without the progress pre-scan. Budget space and random I/O for the index. All input, checkpoint and archive verification still applies.

Qualify on an idle host using a fresh private `TMPDIR` on the campaign filesystem, `GS_TEST_BINARY` pointing to the reviewed supervisor, `GS_TEST_CPU` naming one allowed CPU and `GS_TEST_SYSTEM_LIMITS` containing just the inner object above with a quota of at most 100. Run `cargo test --locked --offline --lib executor::system_scope::tests::pid1_guardian_drain -- --ignored --exact --nocapture`. This explicit test starts a real scope with a deliberately invalid replay input, verifies the rejection and waits for drain. Normal tests need no privileged launch.

## Bind the inputs

Keep the template's `limits` object and adjust it to measured host capacity. Set `assigned` to `[253]`. Leave `repairs.enabled` false, `existing_proofs` empty and `dashboard` null. This minimal example explicitly sets `scratch` to null. For normal automatic parking, keep the template's `"scratch": "production"` and its derived release field `scratch_cleanup_prefix`. Set `destination` to the exact object in the release below. Supply `rules` for the reviewed Horizon R2 SKILL.md, `uploader` for the qualified nonwritable `jetstreamer-r2` executable, and `ownership` for the approved release file. These three bindings use the same `path` and `sha256` fields as `node` below. Use 64 lowercase hex digits computed over the file bytes, including any final newline.

Example `replay` object

```json
{
  "root": "/srv/campaign/replay",
  "manifests": {
    "/srv/campaign/inputs/epochs-253-255.json": "sha256:<canonical-manifest-digest>"
  },
  "node": {
    "path": "/srv/campaign/bin/jetstreamer-node",
    "sha256": "<qualified-node-digest>"
  },
  "workers": {
    "solana-v1.7.15": {
      "path": "/srv/campaign/bin/jetstreamer-historical-worker-v1-7-15",
      "sha256": "<qualified-worker-digest>"
    }
  },
  "genesis": "/srv/campaign/inputs/genesis.bin",
  "reader": {
    "path": "/srv/campaign/inputs/current-reader.json",
    "sha256": "<reader-plan-digest>"
  },
  "threads": 4,
  "car_bytes": {}
}
```

* Use a reviewed `jetstreamer-gcs-snapshot-preflight-v4` report with `manifest` and `manifest_fingerprint`. Here the pin includes `sha256:` and hashes the canonical manifest inside the report. Match the separately approved fingerprint. Each singleton needs exactly one covering report, one whole cohort, its exact predecessor generation, ordered root checkpoints including a root in the epoch, and the gate `all-archives-validated-and-final-root-verified`. A raw bucket listing cannot satisfy this. Never split a joint verification cohort.
* Use the qualified historical worker matching the exact runtime key. Provide immutable executable builds and the canonical mainnet `genesis.bin` of 132,347 bytes with SHA-256 `45296998a6f8e2a784db5d9f95e18fc23f70441a1039446801089879b08c7ef0`.
* The bound `horizon-current-reader-plan-v1` must cover the assigned epoch and its independent boundary evidence. Skipped tails require the v2 epoch expectation and successor evidence. Review the qualified branch, reader binaries and input bindings before execution.
* Set `threads` from 1 through 256 and at most `limits.cpu_per_lane`. Optionally populate `car_bytes` with measured positive Old Faithful CAR sizes keyed by epoch for forecasting. The engine allocates distinct managed UUID directories for the snapshot, cache and output, plus an attempt directory in state. The template root is the base for standalone expansion.

| Epochs supported by the singleton engine | Required worker key |
| --- | --- |
| 201, 202, 204, 206, 213 | `solana-v1.6.16` |
| 214–215 | `solana-v1.6.17` |
| 216–232 | `solana-v1.6.20` |
| 233–265 | `solana-v1.7.15` |
| 266–300 | `solana-v1.8.11` |

Epochs 203, 205 and 207–212 require a separately qualified route. Leave gaps and unsupported joint cohorts outside the execution assignment. A supported runtime still requires valid warmup coverage and a publication boundary that includes the epoch.

## Use a snapshot already staged on this host

For an assigned backfill, you can hand the supervisor a completed, independently
verified bootstrap on the artifact filesystem. First drain the staging writer
and release its exclusive ownership. Keep the canonical snapshot basename in a
separate private `0700` directory outside state and managed storage. The file
must have one link, mode `0400`, and the executor's user and group. Record its
identity **after** sealing. Never use a partial file or a shared snapshot.

Add an entry to `replay.bootstrap_handoffs` keyed by the decimal epoch. Its
fields are `attempt` (one-based managed attempt), `versioned_uri` (the exact
`gs://…#GENERATION` in the manifest) and `file`. Supply the absolute `path`,
integer `bytes`, lowercase `sha256` and `identity` in `file`. The identity
contains the integer stat fields `device`, `inode`, `mode` (including the file
type, 33024), `uid`, `gid`, `link_count`, `length`, `modified_seconds`,
`modified_nanoseconds`, `changed_seconds` and `changed_nanoseconds`. Each
nanosecond field is the fractional part of the corresponding timestamp.
This route excludes live capture, private tails and imported recovery.

Use `check-inputs` before the handoff. It checks the sealed file's identity,
ownership and parent permissions, and requires the same mount as managed
storage. Bind mounts with the same device number can still prevent a rename.
The controller repeats the checks for fresh attempts. After the move, use
the operation journal to check the installed file.

Keep the personal GCS login and ordinary release checks. After an authenticated
generation probe, the acquisition guardian verifies the full SHA-256, CRC32C
and any manifest MD5, records the acquisition intent, then moves the file
without replacement into the attempt's managed directory. It syncs both
directories. Keep the empty staging directory in place until the acquisition
receipt is durable. A restart after the move checks the intent and the
installed inode before reading the snapshot. The guardian hashes the
locked file from the beginning and rechecks the intent and file identity
after the scan. During this read the guardian also
hashes each 32 MiB storage part. After physical drain the controller checks the
operation, result, acquisition intent and exact installed file identity before
using these hashes for storage. Older receipts without part hashes still
require a full storage scan. Replay independently verifies the snapshot again.
The managed file is subject to normal parking, restore and retirement.

Missing or conflicting inputs fail closed. There is no automatic fallback to
an SDK copy. If a failed replay needs a new attempt, review and bind a fresh
handoff for that attempt or remove the entry in a reviewed configuration to
use ordinary GCS acquisition. Omit the map entirely for ordinary downloads.

## Refill independent lanes in epochs 201–300

Use `routes` to distinguish the already assigned `replacement_queue` from unclaimed `refill_candidates` in the active range. The first includes parked work. Dispatch still needs the current host fit, ownership and input checks. A historical disk estimate in `historical_joint_inputs` does not establish a dependency. Only `joint_inputs` identifies a shared cohort in a selected report. Check for independent snapshot coverage before considering a shared replay.

Use fresh, reviewed root and hourly inventories from the supported buckets in native gcloud JSON format. Run the planner from the repository root with a fresh private output directory.

```sh
umask 077
review=$(mktemp -d)
generation-supervisor --state /srv/campaign/state routes > "$review/routes.json"
python3 -B scripts/plan_independent_snapshots.py \
  --routes "$review/routes.json" --auto-location \
  --inventory mainnet-beta-ledger-europe-fr2 fr-root.json fr-hourly.json \
  --inventory mainnet-beta-ledger-us-ny5 ny-root.json ny-hourly.json \
  --output-dir "$review/inputs" > "$review/proposal.json"
```

`--auto-location` uses a single HTTPS request to Cloudflare's trace service. It uses the egress country as a proximity estimate and discards the trace, including the IP address. It tries Frankfurt for European locations and Singapore for supported Asia-Pacific locations, with New York as the fallback. Only supplied inventories can be selected. To stay offline, omit location flags for New York or set `--location FR2`, `NY5` or `SG1`. For a known set of unassigned targets, replace `--routes` with `--epochs 272,287,300`.

The planner proposes one complete v4 report per qualifying epoch. It lists failures separately so one missing root does not stop other epochs. Recheck the selected generations, sizes and checksums using the approved login and billing configuration. Verify independent finalized boundaries, reader evidence and the exact worker for each addition. Preserve existing assignments, holds, reader plans and manifest choices. Add only the new per-epoch inputs, matching `assigned` and `exclusive` sets, and a new ownership pin. Inspect `check-inputs`, `catalog` and `check` before an approved `bind`. Recheck the accepted digest in `routes`. A proposal alone grants no execution or publication authority.

A following controller automatically dispatches eligible replacements from the accepted release. During a temporary memory shortfall it can keep local warmup snapshots for vacant producer slots when the whole wave fits the measured rolling disk budget. This preference cannot admit an extra worker, fund a restore with expected savings or override writer pressure.

## Check a joint cohort offline

Use `generation-supervisor --state "$STATE" audit-cohort --inputs "$INPUTS" --sha256 "$DIGEST"` to check one complete group before preparing a joint replay adapter. Pin the SHA-256 of the input document itself. The document binds a replay template or full config and an [independent expectation](../docs/horizon-independent-epoch-boundaries.md) for every epoch in order.

```json
{
  "template": {"path": "/srv/campaign/config.json", "sha256": "<config-digest>"},
  "expectations": {
    "281": {"path": "/srv/inputs/epoch-281.json", "sha256": "<first-digest>"},
    "282": {"path": "/srv/inputs/epoch-282.json", "sha256": "<second-digest>"}
  }
}
```

All members must share one manifest entry, runtime and producer, with publication coverage through the final member. Multi-epoch cohorts require a root bootstrap. Only a singleton may bootstrap from an hourly snapshot. Optional slot overrides must cover the predecessor and the entire group. The check verifies the bound binaries, genesis, checkpoint ordering, evidence digests, skipped tails and adjacent terminal-to-parent slots and hashes. It accepts local draft expectations and lists absent reader bindings. It does not check reader enrollment, contact remote services, create work orders or authorize replay. General joint execution remains unsupported. Use `check-inputs` for a singleton or the private tail below.

## Private verification in epoch 260

The Foundation source for epoch 259 requires a checkpoint inside epoch 260. To opt in, assign 259 only, pin the independently reviewed 259–260 v4 report in `replay.manifests` and add `private_tails` to the replay template. Supply the measured positive byte budget for indexes and logs in place of the placeholder.

```text
"private_tails": {"259": {"through": 260, "index_and_log_bytes": <measured-bytes>}}
```

Use the pinned `solana-v1.7.15` worker, a root bootstrap in 258, one whole 259–260 verification cohort and a verified root in 260. Set both the manifest's `publication_boundary_epoch` and the cohort's `publish_through_epoch` to 259. A missing boundary, an hourly bootstrap, a truncated cohort or an assignment that includes 260 fails validation. The imported manifest check covers only the digest and source structure. The release still needs the qualified producer, an independent reader expectation for 259, login, guards and live capacity checks.

The planner reserves both outputs, a shared cache, the snapshot, indexes and logs, and staging space. The replay target covers 864,000 positions. The producer writes both pairs privately. A successful close requires the complete ordered two-member receipt, the exact state carried across the boundary and checksums of both files. On restart the controller checks the saved receipt, file identities and sidecars without blocking on another full archive read.

Only 259 enters the publisher and counts toward landings. Never sync this directory without an explicit epoch filter. The supervisor passes `--epochs 259-259`. The private copy of 260 supplies no public proof. Never use it to fill a missing R2 key or replace an independent delivery.

For [local retirement of the shared output](README-storage.md#retire-the-private-epoch-260-copy), the campaign inventory must cover 259 through 261. Keep 260 outside `assigned` and `exclusive`. The collector uses verified campaign landings or the destination's independent delivery bundles in `existing_proofs`. The original unclaimed imports can also use the sealed historical receipts described in the storage guide.

Cleanup is automatic once the independent deliveries, links, local identities and remaining claims all check out. A difference in length or digest also requires matching account update totals. An owner can optionally restrict disposal to the exact `assessment.obsolete_review_sha256` by setting `private_tail_obsolete_sha256` on the owner release. This can only block a disposition. A running renewal must preserve the restriction.

## Authorize a release

Prepare `/srv/campaign/release.json` separately under operator control. Use `generation-supervisor --state /srv/campaign/state release-template --config /srv/campaign/config.json --revision <full-commit>` for a disabled scaffold. Example structure follows. The zero expiry intentionally fails validation. Set `valid_until` to the approved future Unix time in seconds. Use the current `/proc/sys/kernel/random/boot_id` and the exact reviewed Git revision. `exclusive` must equal `assigned`. Confirm physical drain of prior writers and independent qualification of conditional writes **before** attesting either fact. Host locks cannot exclude a remote writer. A transferred legacy owner needs its own bound terminal and drain handoff in `transfers`.

```json
{
  "schema": "generation-supervisor-owner-v1",
  "campaign": "<campaign-uuid>",
  "node": "<node-from-doctor>",
  "boot": "<current-boot-id>",
  "destination": {
    "account": "<32-lowercase-hex-account-id>",
    "bucket": "solana-archive-with-accounts-data",
    "public_origin": "https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/"
  },
  "exclusive": [253],
  "rules_sha256": "<rules-file-digest>",
  "uploader_sha256": "<qualified-uploader-digest>",
  "source_revision": "<40-lowercase-hex-commit>",
  "prior_writer_drained": true,
  "conditional_writes_verified": true,
  "valid_until": 0,
  "transfers": {}
}
```

Bind the finished release's path and digest under `ownership`. Review and hash the final config. Run the following checks as sole writer. The shadow run can update local scheduling state. Offline enrollment checks cannot establish host limits, network access or runtime integrity of all execution-time inputs.

```text
generation-supervisor --state /srv/campaign/state check --config /srv/campaign/config.json --sha256 <config-digest>
generation-supervisor --state /srv/campaign/state run --once
```

### Enable crash telemetry for new replay orders

A controller can enroll an instrumented node while existing workers finish on their original executables. Use a separate immutable, reviewed node build compatible with the existing workers and manifests. Run the qualification against the approved configuration.

```text
generation-supervisor --state /srv/campaign/state qualify-trace --config /srv/campaign/config.json --config-sha256 <current-config-digest> --node /srv/campaign/bin/traced-node --sha256 <node-digest> --revision <full-node-commit>
```

The command clears the child environment and runs a synthetic two-entry probe. It checks nine ordered messages on the private socket and the matching failure line on stderr. It opens no snapshot and starts no replay. Both the probe and traced replay execute the file descriptor used to verify the node digest. The guardian repeats this check after snapshot setup. The probe tests the diagnostic channel only. Verify normal replay compatibility independently.

For the original Solana v1.8.11 trace observer, build the historical worker from its reviewed revision with the pinned toolchain and its original feature flags. The current default build is a replay worker and rejects diagnostic probes. Install it at a separate read-only path. Append `--worker <path> --worker-sha256 <digest> --worker-revision <full-commit>` to the same qualification command. This adds a second, independent test of a bounded datagram from the worker. The issuer supplies the worker source revision and verifies the build provenance. The probe checks the executable digest and wire format. An existing trace enrollment can add the first observer without changing its parent or production worker pins. Only new isolated diagnostics on that runtime use this replacement worker.

To add epoch boundary evidence, retain the original worker flags and append
`--boundary-worker <new-path> --boundary-worker-sha256 <new-digest> --boundary-worker-revision <new-commit>`.
Use a separate v1.8.11 worker build. Qualification checks the original observer, the new observer's ordinary failure packet and its synthetic epoch transition on the inherited socket. Both observers stay pinned. Only new v1.8.11 diagnostics select the newer worker.

For an opening Bank mismatch, keep both previous worker argument groups and append
`--freeze-worker <new-path> --freeze-worker-sha256 <new-digest> --freeze-worker-revision <new-commit>`.
The additional probe checks the frozen Bank hash inputs. An eligible prior diagnostic that recorded the opening vote mismatch with only the boundary observer may acquire the new evidence once, subject to the ordinary admission and cleanup checks. This does not authorize a production retry.

For interpreter errors, keep the three earlier observer groups and append
`--elf-worker <new-path> --elf-worker-sha256 <new-digest> --elf-worker-revision <new-commit>`.
The new worker must pass all previous probes and the ELF probe. After a matched `ProgramFailedToComplete` with a previously undifferentiated interpreter `ElfError`, the coordinator can admit one isolated replay with this worker. A missing packet from this worker does not trigger another replay.

`worker_execution.matched.vm.elf` identifies the ELF error variant. For an unresolved symbol it also gives the instruction number in the ELF dump, the byte offset in the file and a digest of the reported symbol label. The interpreter can report the fallback label `Unknown`. The worker never forwards symbol text. When available, `finalized_position.instruction_comparison` compares the top-level program and instruction data from the same signature-matched finalized transaction. It does not compare all message fields or identify an inner invocation.

For upgradeable loader failures before VM execution, build the v1.8.11 worker from its historical workspace with `cargo build --locked --release --manifest-path worker/Cargo.toml --features passive-loader-observer`. Retain the four observer groups through ELF and any existing turbine enrollment. Add `--loader-worker <path> --loader-worker-sha256 <digest> --loader-worker-revision <commit>`. Qualification includes `--probe-worker-loader-v1`. This build leaves the historical feature set unchanged. A diagnostic selects a single worker image. The standalone loader image cannot reproduce the E294 turbine experiment.

A drained diagnostic with a matching top-level `InvalidAccountData` can qualify for one additional diagnostic when the finalized transaction succeeded. The coordinator checks the signed position, program, parent slot, ordered account keys and instruction digest, and decodes the exact `DeployWithMaxDataLen` instruction. It saves the comparison separately, preserving the original receipt. Reservation consumes the opportunity even if dispatch or evidence capture fails. Under `worker_execution.matched.loader`, the sidecar records the rejection stage and deployment limit. For ELF or verifier failures it also records the input length and digest, validation flags and a bounded reason. It never saves program bytes. A missing observation leaves the cause unresolved.

After the signed predecessor, PoH linkage and complete reward records agree for an opening vote mismatch, the controller requests finalized feature accounts whose encoded activation slot equals the opening Bank. It saves the surviving public keys and response digest under `finalized_position.feature_activations`. An empty result cannot rule out historical activations. A current feature account does not supply the historical balance or account hash.

The v1.8.11 SDK omits `turbine_peers_shuffle`, which mainnet activated at slot 127008000. Build the isolated turbine comparison with `--features turbine-only-observer`. This diagnostic worker registers the key as inactive on mainnet and lets the native Bank process the feature account. It never supplies account data or an expected Bank hash. To enroll it, retain the previous four observers and append `--turbine-worker <path> --turbine-worker-sha256 <digest> --turbine-worker-revision <commit>`. The new image must pass every earlier probe and `--probe-worker-turbine-v1`.

Only a drained E294 diagnostic with the exact frozen opening vote mismatch and a matching finalized activation can select this worker. The coordinator spends that opportunity on reservation, including a lost dispatch. Initial diagnostics and other evidence upgrades retain their prior observer selection. Production worker selection and retry requirements remain unchanged.

If that E294 comparison passes the opening Bank and then fails on a signed, finalized deployment, a separate worker can observe the loader with the same turbine activation. From `historical-runtime/v1_8_11/worker`, build with `cargo build --locked --release --features turbine-loader-observer`. Retain every prior pin and append `--turbine-loader-worker <path> --turbine-loader-worker-sha256 <digest> --turbine-loader-worker-revision <commit>` to `qualify-trace`. The combined image answers `--probe-worker-turbine-loader-v1` and retains the historical return-data and Ed25519 keys. Its one reservation requires the drained turbine run and a matching successful finalized `DeployWithMaxDataLen` instruction. It grants no production retry.

If that loader reports an unresolved `sol_set_return_data` or `sol_get_return_data` during the same E294 deployment, build with `--features turbine-return-data-observer`. Keep every pin above and add `--turbine-return-data-worker <path> --turbine-return-data-worker-sha256 <digest> --turbine-return-data-worker-revision <commit>`. The image answers `--probe-worker-turbine-return-data-v1`. It retains turbine activation and loader tracing, applies the mainnet return-data mapping described below, and leaves Ed25519 unchanged. One isolated reservation requires the previous two comparisons to agree on the signed deployment and the prior opening Bank evidence to match. This comparison cannot authorize a production retry.

If the E294 return-data worker advances past deployment and stops at slot 127265982, entry 130, transaction 781, build a separate worker with `--features turbine-ed25519-observer`. Keep every previous pin and append `--turbine-ed25519-worker <path> --turbine-ed25519-worker-sha256 <digest> --turbine-ed25519-worker-revision <commit>` to `qualify-trace`. This worker answers `--probe-worker-turbine-ed25519-v1`. It retains turbine, loader tracing and return data. Only the mainnet Ed25519 account lookup changes. The restored Bank determines activation.

E294 attempt 1 permits one isolated comparison after the prior worker drains. Instruction 0 must be a zero-account Ed25519 instruction that failed locally with `UnsupportedProgramId` and succeeded in the matching signed finalized transaction. The supervisor rechecks the opening vote and both observations of the earlier deployment. Reservation spends the comparison even if dispatch fails. Before binding, qualify the controller and status readers for `turbine_ed25519_worker`. Older readers reject the added field. Production keeps the original worker and retry requirements.

For an unresolved symbol during deployment or VM execution, the repair agent compares the checked digest against the public syscall names in the pinned loader and the literal fallback `Unknown`. It receives a matching name and registration condition when available. This comparison cannot establish whether the feature was active in the failing Bank.

The v1.8.11 SDK looks for return data at `BJVXq6NdLC7jCDGjfqJv7M1XHD4Y13VrpDqRF2U7UBcC`. Mainnet activated `DwScAzPUjuv65TMbDnFY7AgwmotzWy3xpEJMXM3hZFaB` at slot 117936008. Build a distinct worker in `historical-runtime/v1_8_11/worker` with `cargo build --locked --release --features return-data-observer`. Keep the existing flags, including the passive loader, and append `--return-data-worker <path> --return-data-worker-sha256 <digest> --return-data-worker-revision <commit>`. The dedicated probe checks the account selection. The restored Bank still controls activation, and the loader still uses the original SDK key.

The coordinator permits one isolated return-data diagnostic per failed attempt after the prior observer has drained. E295 requires a direct VM call to unresolved `sol_set_return_data` or `sol_get_return_data`. E281, E290 and E298 require the passive loader to report one of those symbols while loading a deployment ELF with unresolved syscalls rejected. All comparisons require a successful signed finalized transaction matching the local program, instruction digest and parent slot. Deployment also requires the same ordered accounts and `DeployWithMaxDataLen` size. For E281, the controller rechecks that the diagnostic reproduced the original production failure on the same signed transaction. The restored Bank still determines actual activation. A lost dispatch spends the reservation. Production retries and publication keep their existing checks.

E295 can encounter a second mismatch after resolving the return-data calls. The v1.8.11 SDK uses `E1TvTNipX8TKNHrhRC8SMuAwQmGY58TZ4drdztP3Gxwc` for Ed25519. Mainnet records activation at slot 117936008 under `6ppMXNYLhVd7GcsZ5uV11wQEW7spppiMVfqQv5SXhDpX`. To compare against the restored Bank, build a separate worker with `cargo build --locked --release --features ed25519-observer` in the same worker directory. Retain every earlier pin and add `--ed25519-worker <path> --ed25519-worker-sha256 <digest> --ed25519-worker-revision <commit>` to `qualify-trace`. The new image includes the return-data mapping. Only the restored feature account determines whether the native Ed25519 processor is active.

This comparison is available once after the E295 return-data observer drains with `UnsupportedProgramId` on a zero-account Ed25519 instruction at index 0. The coordinator rechecks both closed results and their signed finalized positions before reserving the diagnostic. The original production failure remains open even if the comparison succeeds.

E281 requires a separate `--ed25519-281` permission on `qualify-trace`. Keep the existing return-data and Ed25519 worker pins. Qualify the controller and evidence readers for the new optional field before binding. An earlier release without that permission cannot select this comparison.

On E281 attempt 1, the passive loader must reproduce the original signed deployment failure. The return-data worker must then reach slot 121519373, entry 615, transaction 1229 and reject the zero-account Ed25519 instruction at index 0 with `UnsupportedProgramId`. The supervisor reopens both drained diagnostics and verifies the finalized deployment and signed transaction. Reservation spends the comparison even if dispatch fails. The restored Bank controls activation. Production keeps its original worker and retry requirements.

E282 needs a separate comparison because its passive loader stopped at an Ed25519 instruction before any return-data experiment. Build with `cargo build --locked --release --features ed25519-only-observer` in the same worker directory. Keep the passive loader and every prior pin. Add `--ed25519-only-worker <path> --ed25519-only-worker-sha256 <digest> --ed25519-only-worker-revision <commit>` to `qualify-trace`. The new worker answers `--probe-worker-ed25519-only-v1`. Only the Ed25519 account lookup changes on mainnet. The restored Bank determines activation.

The supervisor permits one isolated comparison on E282 attempt 1. Production and the retired passive loader must agree on the signed failure at slot 121898426, entry 898, transaction 3227, instruction 0. The finalized transaction must have succeeded and match the zero-account Ed25519 instruction. Reservation spends the comparison even if launch fails. The E273 and E295 combined worker remains separate. Production keeps its original worker and retry requirements.

Before binding the E282 pin, qualify a controller and status readers that understand `ed25519_only_worker`. Older readers reject that field. Production orders retain the observer pins and select only their own epoch’s production worker. Keep the original binaries and releases for already running jobs.

For E273, retain the exact passive loader, return-data and Ed25519 pins and add `--opening-273` to `qualify-trace` only after independent review. This enables one private comparison against the combined worker. The pinned first-block census must show eight skipped slots before 117936008. The closed production and loader runs must agree on the signed vote failure at 117936009. The supervisor rechecks the predecessor Bank at 117935999, the opening freeze and reward records, and the exact three surviving feature accounts for Ed25519, log data and return data.

The passive loader already recognizes the log-data account. The comparison changes both other mappings together, so success alone cannot identify which one mattered. Reservation spends the comparison even on a lost dispatch. The ordinary replay worker, retry and publication requirements stay unchanged.

Add the returned object as `trace_sender` to a new copy of the ownership release. Update only the `ownership` path and digest in a new config. With a following controller, use `bind --config <new-config-path> --sha256 <new-config-digest>` after review. Check `routes` for the accepted trace revision and digest. Binding and controller adoption repeat the probe. Active orders, including the second member of a private cohort, keep their original node. A pending replay retry remains tied to the approved image. Tracing alone never authorizes a retry.

## Open files for Agave replay

Agave can keep a descriptor open for every file-backed account storage. An archive with 400,000 storages can unpack successfully and still fail while the Bank opens those files. Leave room for new storages during replay.

For a modern campaign, `setup`, `check` and `run` report the current soft and hard open-file limits and the host's per-process ceiling from `/proc/sys/fs/nr_open`. These are local readings. Setup never invokes sudo. A low parent limit is expected on some installations.

With `system_scope`, each Agave production or diagnostic replay uses the existing noninteractive system launcher. Immediately inside the scope it runs `/usr/bin/prlimit --nofile=N:N --` before `setpriv`, using that host's ceiling for N. After dropping privileges, the guardian checks both effective limits again before connecting for its job token. A missing tool, denied command or mismatch stops the launch. Check the approved sudo command shape if authorization is restricted. This changes only the scope's new processes. Downloads, delivery, historical legacy workers, global sysctls and the user manager keep their limits.

For an inherited-limit launch only, run the following in the same shell before starting the controller if its hard limit is too low.

```sh
n=$(cat /proc/sys/fs/nr_open) &&
  sudo /usr/bin/prlimit --pid "$$" --nofile="$n:$n"
/usr/bin/prlimit --pid "$$" --nofile
```

For a managed service, configure `LimitNOFILE=N:N` using the measured number where its manager allows this. A running controller has its own limits. Recheck campaign, invocation, PID, start time and lock ownership before using the process-specific fallback printed by `run`. Never reuse a saved PID after a restart. Check `Max open files` in `/proc/<worker-pid>/limits` after launch.

The Linux replay node raises its own soft limit within its inherited hard limit before snapshot work. It checks the actual count of snapshot storages plus open descriptors and startup headroom before Bank restore. A warning about a low limit alone cannot explain a prior crash or authorize a retry.

## Set up Google Cloud

Before stopping a paused shadow for its first enrollment, add `--check-only` to the command below. This makes the same authenticated request for the pinned generation while the shadow keeps its writer lock. The SDK may refresh its own login. The check opens the campaign read-only, leaves the generation unchanged and saves no enrollment. It requires a paused shadow with no operations or enrolled GCS account. Keep other setup and binding changes out of this window.

If the check fails, leave the shadow running while you resolve the failure. After a successful check, stop the shadow, verify its exit and run setup again without `--check-only`. Setup repeats the request under the writer lock before saving the binding.

Use the actual download user's canonical, writable `0700` SDK directory. Keep the SDK configuration private. Avoid impersonation, credential overrides, custom storage endpoints and Application Default Credentials. The following command accepts the config or its `replay` object. It makes a **real metadata request** against the exact snapshot generation. A successful check saves the binding locally.

```text
generation-supervisor --state /srv/campaign/state setup --template /srv/campaign/config.json --epoch 253 --account <approved-personal-email> --gcloud /home/linuxbrew/.linuxbrew/bin/gcloud --sdk-config /home/ubuntu/.config/gcloud
```

For Requester Pays add `--billing-project <approved-project>`. Without that option the supervisor uses the normal personal login without a billing override. Both generation checks and downloads use the same selection. A denial never changes it.

If you omit `--account`, a single personal login is selected automatically. With multiple accounts, choose explicitly. With no usable login, run the suggested command in **your own terminal**, for example

```sh
CLOUDSDK_CONFIG="$HOME/.config/gcloud" /home/linuxbrew/.linuxbrew/bin/gcloud auth login --no-launch-browser
```

For reauthentication, put the approved email after `login`. Open the URL printed by gcloud, finish sign-in and MFA, and return any verification code only to that same gcloud prompt. Never send it to the supervisor, an agent or a log. Leave a live downloader's SDK configuration alone. Rerun setup with the controller stopped and existing SDK users drained if you need to change the binding.

Normal noninteractive requests allow silent renewal. The controller schedules a check after 45 minutes while relevant work remains and defers it during active SDK operations. It rechecks once a minute while sign-in is required, with no time limit. Other failures retain the one-to-fifteen-minute backoff. Use `generation-supervisor --state /srv/campaign/state control recheck` to request a fresh check of the saved binding in execute mode. A required browser challenge still needs the login owner.

Billing denial requires `serviceusage.services.use` on the approved billing project. A denied object read requires `storage.objects.get` on the source. Contact the appropriate administrator. A missing or changed generation requires renewed source review. Do not substitute another snapshot or silently change projects.

## Execute and inspect

Supply the approved R2 endpoint and credentials only through the protected controller environment described in [Publishing](README-publishing.md). **Execute mode can publish production objects**, including reconciliation and status changes while admissions are paused. Use it only with a current release and confirmed exclusive ownership.

```text
generation-supervisor --state /srv/campaign/state run --execute /srv/campaign/config.json --sha256 <config-digest> --resume
```

In another terminal use `status`, `tui`, `doctor` or `explain --epoch 253 --evidence` with the same state path. Keep evidence private. Use `control pause` to suspend admissions or `control drain` for an orderly stop. Check for outstanding operations before changes. Controller exit alone does not prove a worker has drained.

The executor rechecks the pinned generation. It verifies size, CRC32C and available MD5, records SHA-256 and installs without replacement. Under the same epoch lock after drain, a retry can rehash an installed snapshot or finish an exactly claimed download. The controller retires proven short staging writes and reproducibly corrupt fresh downloads as described in the [storage guide](README-storage.md). Unrecognized files, ambiguous staging or integrity conflicts require reconciliation. A fresh replay uses `--verify --root-checkpoint-cohort`, isolated state and a full checkpoint receipt. Progress and local output alone cannot establish a landing. The qualified sync path enforces local verification, readback and public playback.

## Investigate a stopped replay

For the specific E1000 second failure after migrating the first diagnostic,
follow [E1000 snapshot recovery](E1000-restore.md). It covers the spent diagnostic,
the scoped historical loader, independent reader expectations and approval for
one fresh GCS attempt.

Inspect saved evidence and any advisory finding in a private terminal with `generation-supervisor --state /srv/campaign/state diagnose --epoch 253`. Reading the diagnosis does not start an investigation.

The guardian keeps four recent pre-exit samples in memory, including the latest parent cursor, memory and process counts, CPU throttling, pressure totals and free space. A failed run retains the available samples in `recent`. Compare cumulative counters with elapsed time. A missing sample is unknown. A hard kill of both the guardian and the node can lose this window.

A compatible worker sends its pre-execution wave cursor and bounded failure facts on a second private, nonblocking socket. `worker_execution.last_wave` can run ahead of verification. The guardian keeps at most 4,096 instruction failures in memory and reports a single `matched` record only when slot, entry, transaction position, signature digest, instruction index and actual error agree with the parent. This record can include Bank ancestry, program and account keys, instruction and account digests, voted slots versus SlotHashes, VM trap, invocation depth and compute units. No program log text or transaction payload is sent. Unrelated failures, dropped messages and ambiguous matches cannot establish a cause.

On failure, newer guardians can save a private `ops/<operation-id>/replay-failure.json` v2 record. The result and physical drain receipts bind the evidence to that attempt. It includes up to 4,096 bytes of filtered, redacted stderr diagnostics when available, plus numeric counters for memory and PID limits, peaks and events, CPU, memory and I/O pressure, and disk free space and floor. Pressure totals cover the scope’s lifetime. Missing counters are unknown. Restarting the controller cannot replace an existing guardian’s pipes or recover earlier stderr.

If the ready-entry channel closes, check the excerpt for a transaction conversion failure. The recorder can be writing an earlier slot while the producer advances. For recognized instruction capacity failures the guardian keeps the recorder’s slot, transaction index, field, length and limit, and removes the signature. Use those coordinates to check the signed transaction independently. A capacity error alone cannot authorize a retry.

With a compatible node and guardian, an anonymous datagram socket carries entry coordinates, execution stage, last applied entry and atomic notification counts to the guardian process. A handled failure also prints a structured counter line to private stderr. On abrupt exit the guardian drains the socket and records the last valid frame, sequence gaps and rejected frame count. Input notifications can be ahead of executed work. A sampled entry identifies the last observed activity and cannot establish the exact cause of a crash. Older pinned nodes supply only their available progress lines.

To request advice, add `--investigate-replay` to the controller’s [`run --repair-source` command](README.md#run-import-checks-alongside-scheduling), keeping `--revision` and `--codex`. This permits paid model calls with selected private evidence and pinned source. Only pending tickets for stopped local replay failures with valid receipts qualify. An isolated agent without tools reviews each ticket once. If the provider is unavailable, the controller limits retries of the model call. Advice cannot approve a fix or trigger a replay retry. The repair broker below has separate controls.

## Dedicated repair goals

For ongoing repairs, replace `--investigate-replay` with `--repair-lanes` on the same controller. **This enables [direct repair merges](#direct-repair-merges).** Keep `--repair-source`, `--revision` and `--codex`. Each eligible stopped epoch gets a private Codex thread, a native goal and a durable conversation. This mode uses paid Astra Ultra calls via the enrolled Codex provider. The server checks the model and effort on thread creation and resume. The agent receives filtered diagnostics, selected source excerpts and prior observations. It has no shell tools, GitHub credentials, worker controls or R2 access. Never paste credentials into a chat.

**Agent activity** shows the latest update for each open ticket in **Lanes → Waiting & repair** and **Repairs**. During a diagnostic replay, the worker’s metrics stay under **On server** and the update appears on a separate **Agent** row. Press Enter on the repair or agent row to see the full message on a narrow screen.

Agents can send a short message such as `Status: Investigating account discrepancy` during an investigation or update `activity` when returning a decision. Use a few words when the work changes, up to 64 plain ASCII characters. An empty update keeps the previous message across turns and controller restarts. Updates have no effect on retries, replay progress or stall detection.

A second asynchronous messaging call during one investigation blocks that goal after the controller checks its identity. If the same diagnostic is still running, the agent waits for its result and frees its agent slot. Slot progress alone does not start another agent. Other messaging loops follow the regular retry backoff. These calls cannot supply a repair decision.

An invalid input request can fail before the controller sees a message. During a running diagnostic, if four consecutive turns return final answers without closing the goal, the controller checks the goal on the next automatic turn and parks the agent until the diagnostic changes. The replay keeps running. Commentary, elapsed time and replay duration do not trigger this check.

After a diagnostic completes or fails, four consecutive identical final answers without closing the goal trigger the same identity check and the ordinary messaging retry delay. A different final answer resets the count. If a previous decision on that ticket still needs evidence, the coordinator can assign the next independent check when the delay expires. Collection preserves the original failure count and the specialist's retry budget. The primary agent must still evaluate the finding before requesting a retry.

### What survives a repair round

Managed Codex processes run with a Linux Landlock filesystem policy (ABI 3 or newer). They can execute the enrolled CLI, read the public files needed for DNS, TLS and time, and access their own epoch home. The advisor gets only its disposable subdirectory. Startup fails closed if the policy cannot be installed. The app server exposes goal updates directly to the model so the agent can report a blocked or completed investigation without launching a separate code mode process. The provider needs network access. Landlock alone does not isolate networking or every metadata operation. Manual operator sessions use the session lock and a read-only CLI.

The controller creates each job under `lane-agents/epoch-N/scratch` and sets private temporary and cache paths. The managed thread has a read-only workspace, receives filtered evidence and cannot run shell commands. The controller clears the workspace and removes temporary files, logs and caches on entry, exit and idle reconciliation. A live session lock or job lease protects active work. Conversation history, the thread and goal databases, resume markers, locks and provider configuration survive. The controller creates independent shallow repositories for Git review and patch tests only when needed. See [repair repository cleanup](README-storage.md#repair-repository-lifetime).

On start and resume, agents learn that their work area will be cleared. The controller can save one optional `handover.md` from the final JSON `handover` string. It accepts at most 2,048 ASCII characters of plain text. An empty string clears it. An invalid or missing field leaves the prior note alone. The note is untrusted context and grants no permission to retry, delete or publish.

### Reproduce a failure in its lane

Append `--repair-lanes --diagnostic-replays` to the existing `run --follow --repair-source … --revision …` command. Use the same campaign state. The controller handles failures on its own polling cycle, independently of external health checks.

After a confirmed drain, an unexplained local replay failure gets first choice of its previous cores for three hours from the ticket time. If those cores are already in use, the scheduler can assign other idle cores. Older tickets can use spare capacity after ordinary admissions. Every start requires a current execution release, the original pinned inputs and images, a verified local snapshot, and a fresh fit for CPU, memory and disk. A pause, drain, disputed owner or unresolved handoff prevents a start.

The three hours above govern scheduling priority only. A new diagnostic runs as long as work advances. Its guardian uses a monotonic 30-minute inactivity timer that survives controller restarts. Copying and rehashing the private snapshot, increasing slot, transaction or account counters and newly applied entries count as progress. Repeated samples, elapsed time, reported rates and agent messages cannot extend the timer. A GCS login wait occurs before source work and has no expiry. A GCS outage cannot extend a local replay’s stall timer.

The guardian runs the original replay under the same account in `diagnostics/epoch-<epoch>/<operation-id>`. Each failed attempt normally gets one diagnostic. Older live guardians keep their original signed deadlines. After confirmed drain, one new diagnostic may start from the retained snapshot if a checked receipt proves the old three-hour cap stopped an advancing run, the original ticket remains eligible and the normal admission checks pass. It uses a fresh directory and preserves the old evidence. Pressure makes diagnostic work yield first. Stopping a run grants no disk credit.

When the release adds a qualified trace sender, the controller can run one instrumented diagnostic for an earlier untraced failure. This applies to a masked historical execution mismatch missing both outcomes or the old masked entry-channel closure missing its execution cursor. The previous diagnostic must have drained with a checked exit 1 and no resource limit. The controller rechecks the ticket, original inputs, custody and capacity. A restored snapshot needs its accepted return and matching content. A previous timeout replacement must already have retired the timed-out copy. Reserving the traced run spends the opportunity even if dispatch fails. The earlier results remain available. The new trace can narrow down a queue closure but cannot establish its cause on its own.

A later observer enrollment permits one more isolated diagnostic for an existing checked execution mismatch where the archive expected success and the worker returned an instruction error without worker evidence. It requires the same replay inputs and snapshot, checked physical drain, a verified chain of preceding replacements and the usual resource checks. Reservation consumes this upgrade even on dispatch failure. No epoch numbers or particular instruction errors are special-cased.

A newly enrolled boundary observer can replace one drained worker diagnostic if it lacks the opening Bank evidence. The matched instruction must be a Vote program `Custom(2)` where the archive expected success, the vote ends at the immediate parent, and local SlotHashes agrees with that parent's frozen hash but disagrees with the vote. The parent must open the epoch. Leading skips require pinned first-block evidence within the first 512 slots. The controller rechecks the entire replacement chain, physical drain, workspace retirement, snapshot and admission limits. A reservation spends this opportunity even if the new packet is lost.

The TUI counts a running diagnostic separately. An early exit, timeout or failed comparison stays in repair. A timer does not authorize offload. Parking a managed repair requires a current request from its agent, critical disk pressure confirmed by both the plan and the filesystem, and normal storage authorization.

### Reusing a complete diagnostic archive

A successful full diagnostic can go straight to ordinary delivery. The coordinator holds the scoped workspace on exit and checks that the guardian and its descendants have stopped. It ties the operation to its original failure, ticket, assigned snapshot, actual node and worker, checked reader, and exclusive release. A historical diagnostic already running during the upgrade can qualify. An Agave diagnostic requires a recorded full-run reservation. Restore probes, targeted Agave investigations, private tails, live handoffs, and already retired workspaces cannot qualify.

While the epoch is in `ValidateFix`, the maintenance worker checks the original batch, root checkpoints, committed file identities, checksum and archive contents. It saves the checked result before attempting a transfer. The controller moves the ledger directory without replacing another path. The original batch stays with its operation. Restart recovery checks both locations and resumes from the recorded intent. No second snapshot download, replay, or archive copy is required. A failed check leaves the candidate held for inspection. Look for `gate:diagnostic_archive:N` and the recorded candidate, verification, transfer and adoption events. Never remove the held workspace by hand.

The controller closes the original ticket only when it accepts the archive into a new delivery attempt. The failed attempt remains independently traceable. Local checks, conditional upload, authenticated R2 readback, full public Jetstreamer plugin playback, marker commit, boundary checks and landing still apply. Repair authority for a new production replay is separate. See the [state machine audit](docs/state-audit/README.md) for the work that can be reused and the checks that must run again.

### Investigation evidence

An unexplained crash deserves investigation. A signal or coincident exit time alone proves neither exhaustion nor a code defect. When a guardian proves a memory, runtime or disk limit, the coordinator checks for a real resource correction and a fresh fit. The source agent investigates unsupported behavior in `account-updates`. Transport retries retain their separate policy.

After a blocked answer without an edit, the controller can schedule read-only checks in the same repair queue. The ticket must be local, idle and eligible for a source change, with no pending retry, merge review or capacity pressure. Each check concerns one epoch. The controller keeps other agents' conversations and proposals private.

| Check | Evidence |
| --- | --- |
| `trace_history` | For a completed or failed diagnostic, compare the production stop with up to twelve closed diagnostics. Verify the replacement chain, selected observers, signed transaction positions and outcomes where available. |
| `source_comparison` | Compare the selected and related source excerpts with the ordered and observer revisions where known. An identical excerpt does not establish that two files match. |
| `release_check` | Check assignment, worker enrollment and diagnostic closure. A missing observation stays unknown. |

Each check allows up to three starts per evidence set and four minutes per advisor call. The controller records `lane_evidence_assigned` and `lane_evidence_checked`. It checks the ticket, incident, diagnostic, replay inputs, runtime and revision pins again before accepting a finding. The original agent reviews each finding or unavailable check before the next assignment. Only that agent can propose an edit or request a retry.

If a local review rejects an edit before a push is prepared, a blocked lane can still request the remaining checks. The controller retains the rejection and verifies the same proposal when the specialist and original agent answer. Another rejection on unchanged evidence grants no extra checks. Active reviews, pending pushes, shared receipts and prior merges stay on their existing review paths.

The replay incident's `capture` section distinguishes an absent or null embedded failure report from a validated v2 report. A v2 report can contain resource counters without a retained stderr excerpt. The exit code and signal belong to the replay node. The last memory sample can follow worker teardown. Goal and disposition prompts carry the same evidence limits, including on resume. The coordinator records the planned runtime, warmup and root checkpoints with a new repair request when it can verify the order’s pinned manifest and bootstrap. These fields describe the plan. They cannot tell you which checkpoint the worker reached.

A resumed repair review receives the same planned ranges when the pinned manifest is still available. The supervisor compares the two base plans after excluding the workspace root and storage paths. The diagnostic can select different executables through tracing even when those plans match. Each order reports whether it requested a local slot-range override. A missing override digest alone says nothing about slot coverage. A clean diagnostic exit cannot certify a production archive or authorize a retry.

For the reviewed Solana v1.8.11 image pair, the coordinator matches both ordered image digests and the verified runtime before adding read-only excerpts from the deployment revisions. The node and worker have distinct source and seal identifiers under `read_only_references.ordered_build`. Missing local Git history, an unavailable manifest or a full prompt can limit these excerpts. Only the current reference revision supplies the editable target. Historical evidence grants no retry or release authority.

After the first repair decision, a replay investigation can compare the ordered worker’s execution results and error encoding with the node’s status verification and the matching protocol schema. A response investigation can trace account writes from bank transitions and storage through the worker to the node’s slot checks. A reader investigation can distinguish a missing fragment from an empty frame or a metadata decoding failure. Each comparison is read-only and supplied as a complete set in `ordered_build.comparison`. If a required excerpt is unavailable, fails screening or exceeds the prompt budget, the coordinator omits the comparison and preserves the existing evidence. A provider retry alone does not advance the investigation.

Follow-ups can also trace transaction counts through entry assembly and legacy encoding (`reader` or `replay`), the final checkpoint refresh and evidence checks (`replay`), and slot emission through archive flush and sync (`response` or `replay`). The coordinator adds each group only if it fits after the earlier evidence. Source limits cannot establish the size of an actual entry, the last present slot, or how far a failed attempt progressed.

For a failed diagnostic tied to the same epoch and original operation, replay and response follow-ups can receive `ordered_build.instruction_context` alongside the comparison. When the archive expected success and the worker reported `ProgramFailedToComplete`, the group shows the Bank recording flags and BPF loader error paths. For `Custom(2)` with a successful finalized vote instruction at the same slot, transaction and instruction index, it shows child Bank creation and the SlotHashes update. A positional match alone cannot establish transaction identity. These excerpts describe possible paths and cannot recover missing VM logs or actual Bank state.

Two comparisons can supplement a pinned finalized position. The coordinator rechecks the public block, unique signature and signed legacy message. For E232's vote `Custom(2)`, `finalized_position.signed_vote` reports the last voted slot and Bank hash, plus agreement with a distinct vote when available. It cannot recover the local Bank hash. For E300's `MissingAccount` versus `PrivilegeEscalation`, `finalized_position.account_privileges` reports ordered and repeated account indices and declared signer and write permissions. Optional inner instruction indices come from RPC metadata. They cannot establish runtime permissions or identify the failing invocation.

When present, `worker_execution.matched.vote.boundary` records the opening Bank at freeze, its predecessor slot and Bank hash, capitalization, signature count and last blockhash. The transition covers child construction only. It includes write versions, the SlotHashes write and optional staking and voting reward totals. An unavailable reward lock or oversized list leaves totals unknown. The worker never rescans account storage. When a matching finalized transaction succeeds, the coordinator can check signed votes for that predecessor in the same block and, if needed, one linked parent block. A matching vote is supporting evidence only. The last blockhash cannot stand in for a Bank hash. Missing or conflicting votes leave the original comparison intact.

For a corroborated vote mismatch, `finalized_position.worker_link` also reports the exact instruction data SHA-256 and the previous PoH blockhash checked against the worker. If the worker captured opening reward totals, a background request asks the public finalized RPC for that opening slot without transactions. The coordinator checks the slot, parent and blockhash, streams up to 128 MiB of reward data and saves only the counts, lamport sums, hashes and receipt linkage. A valid comparison adds `finalized_position.opening_rewards` to the original diagnostic and wakes the repair thread once. This works for previously recorded matching votes too. Failed probes back off for an hour. Missing or partitioned rewards leave the comparison unknown. Matching totals cannot establish agreement on individual accounts or authorize another replay.

When the freeze observer is available, the worker copies the accounts delta hash and optional hard-fork bytes as the opening Bank computes its hash. It consumes the observation once on the same thread and checks the Bank identity. The supervisor recomputes the local Bank hash before accepting this evidence. The worker and finalized RPC reader independently sort staking and voting records by their encoded reward type, account key, signed lamports and post-balance. Only a digest of these records leaves each comparison. `matches_local_records` reports whether the two digests agree. It excludes commission, rent, fees and other account writes. An absent comparison is unknown. Even matching reward records do not prove agreement on the full Bank state.

On resume, the coordinator sends the current request and conversation records since the last input that Codex acknowledged in that thread. If it cannot match a local acknowledgment, it sends the usual bounded history. The coordinator selects optional source excerpts after this step so already delivered history does not crowd out diagnostic evidence. The complete input still has a 240 KiB limit. A provider retry can reuse identical source excerpts within the same goal. Changed evidence, newly available excerpts, a new goal or a new revision gets fresh excerpts. The full conversation stays in the epoch journal for handoff.

The coordinator waits for the matching terminal goal and completed turn before asking for a JSON disposition. An advancing goal has no elapsed-time cutoff. Invalid output receives a specific correction in the same thread. A failed provider call for overload, high demand, rate limiting or disconnection resumes that thread with backoff, up to one hour between attempts. Provider retries consume no replay attempts. Only completed decisions increase the delay before the next investigation. The controller rechecks ownership, failure and drain receipts before acting.

After three blocked answers on the same evidence without an edit, the next eligible investigation gets an independent second opinion. The controller reserves one review per set of evidence and at most three per ticket. A controller restart preserves these limits. The reviewer uses the same agent slot, reads a different source excerpt and has up to four minutes. It can suggest a correction, a regression test or a missing observation. Only the original agent can propose the edit or request a retry. If the reviewer is unavailable, the investigation continues. Active diagnostics, capacity pressure and merge checks take precedence.

Run `diagnose --epoch N` with the campaign state to see `repair_agent.escalation`. For `inspect_evidence`, compare the proposed next check with the retained failure and diagnostic. For `inspect_agent`, follow the operator intervention steps below. For `qualify_release`, check whether the [preapproved worker policy](#preapprove-a-v1811-worker-repair) covers the merge. Otherwise verify and bind the release manually. The controller checks again every five minutes while it awaits a release. The private event log records `lane_opinion_reserved`, `lane_opinion_returned` and `lane_escalated`. Advice cannot grant a retry, authorize a release or change an assignment.

After twelve blocked answers without an edit on unchanged evidence, revisiting a source focus waits one hour, then two, then at most four. The controller still checks this ticket’s evidence at the ordinary review interval (at most 30 minutes) without starting a model turn. New evidence, a new source focus, a retry basis or measured capacity pressure bypasses the extra wait. Diagnostic transitions and operator rechecks can wake the thread sooner. Provider cooldowns, active diagnostics, merge checks and retry requirements still apply.

| Outcome | Controller action |
|---|---|
| `request_more_time` | Continue with the next source focus or submit an exact edit for review. |
| `reset_goal` | Reissue a stalled goal in this thread, keeping the conversation and failed attempt. The first reset is scheduled after five seconds. Consecutive resets use the investigation delay capped at five minutes. |
| `offload_for_capacity` | Allow a limited parking window only under measured pressure and the ordinary storage checks. |
| `resolved_retry` | Require the completed goal, exact current one-use retry basis, matching stage policy, and fresh admission checks. |

The reply includes `outcome`, `focus`, `advice`, `basis` and the boolean `restart_stage`. Only a retry can supply a basis. A fresh replay uses `true`. After physical drain, only the verified superseded numeric accounts cache can retire through the storage collector. Preserve partial archives, inputs, prior attempts and diagnostics. Verification uses `false`, a fresh operation directory and the sealed archive. Preserve prior upload intents, receipts and remote objects. Other outcomes use an empty basis and `false`. No answer can supply a removal path, command or permission to weaken verification.

### Direct repair merges

**Enabling `--repair-lanes` permits the controller to push tested fixes directly to `vaultic-win/jetstreamer:account-updates`.** Use `--investigate-replay` for advice only. New reviews start for assigned local tickets during active execution with a valid `--execute` or `--follow` release, resolved worker claims and admissions open. Pause and drain stop new checks. A push already in flight may finish.

Keep `account-updates` limited to permanent production fixes and focused regression tests. Epoch-specific logic belongs there only when a fresh installation needs it to read or replay that historical range. Keep probes, debug logging, temporary workarounds, generated copies and run-specific scripts or receipts out of the branch, including existing files in `tools/` and `scripts/`. Use the private repair conversation or handover for findings that need no permanent change.

The coordinator gives this policy to new and resumed repair agents. The independent reviewer must explicitly confirm that the entire edit is permanent, including after a correction. An older tested proposal without this confirmation cannot be pushed. The controller can still reconcile an earlier successful push.

Before enabling this on each server, check the following.

* Configure the source repository’s Git identity, the SSH alias in `git@github-matt-vaultic:vaultic-win/jetstreamer.git`, trusted host keys and an operator-owned `SSH_AUTH_SOCK` with a loaded identity. The remote must allow ordinary pushes to the branch. This workflow needs no GitHub CLI, API token, pull request or hosted CI job. A pre-upgrade **legacy PR needs review** ticket stays with the operator.
* Install the Rust toolchain and cache frozen dependencies in `/home/ubuntu/.cargo/registry`. The non-root controller uses `sudo -n` to launch and stop isolated systemd check units. Verify namespace support and permissions on this host. Each unit runs as the controller user with private networking, read-only inputs, an eight-CPU quota, 24 GiB RAM, zero swap and 16 GiB of temporary storage.
* Keep authenticated R2 archive and status inventories current for the same destination. They must share a timestamp less than 30 minutes old. Sampling needs at least three verified archive and checksum pairs without a hold, owner or active operation.

For a historical worker patch, [prepare the offline dependencies](src/recovery/agent/merge_tests/README.md) for each pinned compiler. A lane can request excerpts of its actual worker, Bank, message processor, loader and syscall registration code. It can also inspect the recorder. The controller skips unrelated runtimes and tries relevant excerpts it has not yet shown when the same incident keeps returning without an edit. An agent can submit a patch for review while its replay is blocked.

#### What the controller checks

1. A stopped lane can submit one syntax-checked, unambiguous replacement in its selected Rust excerpt. Capacity, access, transport and conflict incidents are ineligible. The pinned revision must be an ancestor of the current tip and the production rules must match. An independent merge agent reviews the current source, resolves overlaps and corrects defects. It receives filtered context and has no shell, Git or R2 access.
2. The controller sorts eligible epochs and randomly picks one from each third. It reads real public R2 ranges pinned by ETag for the header, index, footer and one random eligible bucket per epoch, up to 128 MiB per bucket. Each request covers at most 4 MiB. The controller checks each piece against the original ETag, archive length and exact byte range before reassembling the sample. It checks framing and checksums, then saves sparse samples. These checks cover only the selected ranges.
3. The controller builds the affected target with frozen offline Cargo, runs the relevant tests and archive examples, then exercises the candidate reader with chain verification and checks slot order across each sampled bucket. Review, reads, tests and up to two corrections share **one 30-minute budget per proposal**. Each correction must change the edit and pass the checks again using the same samples. A restart or concurrent push does not reset the timer.
4. At **tested, ready to push**, the controller has saved the tested tree, receipts and exact commits. On the next poll, the controller rechecks the ticket, branch tip and sampled archive identities before pushing the two-parent merge without force. Each controller runs one merge job at a time. Servers with separate state and disjoint campaign ownership can share the branch. If another server advances it, the controller fetches the new tip and retests any outstanding change. It checks remote ancestry after a lost reply or restart to avoid duplicate merges.

#### Merge failures and release

Missing access, stale inventory and unavailable checks can delay the merge until its validation window expires. After expiry, the controller can still check whether an earlier push succeeded. Rejected changes or exhausted correction attempts return to the repair thread. A reader failure, changed object or network error alone cannot establish corruption.

**R2 CORRUPTION** requires an index or bucket checksum mismatch, matching bytes from independent authenticated range reads and an unchanged authenticated archive and sidecar pair. The controller records `confirmed_r2_corruption` against the sampled epoch and blocks further repair merges in that state directory. Press **h** on any tab, select the affected archive with the arrow keys and press **y** to copy the investigation prompt. This uses the tmux buffer and requests the client clipboard where supported. To paste into another tmux pane, use the tmux prefix followed by `]`. You can also select the text or run `"$GS" r2-handoff --epoch <affected-epoch>` with the same state directory.

Give the prompt to the investigating chat. It includes the affected archive and triggering repair, UTC time, exact byte ranges and hashes, evidence identifier and read-only checks. New bucket alerts also include slot coverage. The prompt is generated locally from the active alert and its matching saved receipt. If those disagree, inspect the originals privately and keep merges blocked. Never paste raw `explain --evidence` output into a chat. The alert survives restart. The merge workflow never rewrites R2 objects.

**Merged, awaiting release** means the controller still needs proof that the active release includes the repair. By default the issuer qualifies and binds that release manually. Keep the required Git history available for the three-way comparison against later edits. An eligible preapproved worker can instead use its own enrollment receipt and subsequent `release_bound` event. Either route still requires a completed goal, a current one-use retry basis, physical drain and fresh admission checks.

#### Share a tested worker merge

The controller compares independent proposals from open local tickets. A vote requires a failed diagnostic tied to the original attempt and a matching finalized signature and instruction index. The controller groups votes by runtime, parent and worker digests, top-level program and expected and actual outcomes. Consensus requires two or more epochs with distinct threads, tickets, evidence contexts and failures. Every current vote in the group must match the same base revision, source focus, original file digest and proposed file digest. Dissent prevents sharing. Individual reviews can still proceed.

For v1.8.11, the first proposal opens a 30-second window. Later proposals in the group share the same deadline. If two to four lanes propose different changes to the exact same lines and the queue has room, each gets one private comparison. The controller checks the Rust again and shuffles the choices separately for each advisor. Each advisor sees its own discrepancy, the source excerpt and anonymous edits. It receives no peer messages, instructions, vote counts or identities. It can choose one edit or abstain.

A comparison has 120 seconds including parsing, with at most 90 seconds for the advisor. The controller must confirm unanimous replies from distinct fresh threads and recheck the original evidence, voters and release. It records all votes in one transaction. Dissent, abstention, timeout, a changed group or an interrupted comparison leaves each ticket with its original proposal. The controller allows one comparison per evidence context. Check the `lane_comparison_started`, `lane_comparison_agreed`, `lane_comparison_finished` and `lane_comparison_interrupted` events.

The controller collects finished votes before assigning the first check, including votes received on the first poll after the deadline. A ticket running a check or comparison keeps its right to object within its own group. It cannot supply consent, receive a shared build or join another comparison while busy. When several agreeing tickets are ready together, a ticket covered by the current build policy goes first within that group. Unrelated tickets keep their places.

The first runnable review performs the mandatory checks and push. If confirmation fails, agreeing tickets can wait for the original writer to reconcile the push within its validation window. Only tickets that have yet to start checks can adopt the confirmed merge. The controller checks the exact edit, test receipt and all three sampled R2 pairs again. Tickets covered by an active build policy also require a qualified build under that policy. Look for `lane_patch_vote`, `lane_consensus` and `lane_shared_merge`. Adoption grants no push or retry. An adopted review cannot supply a merge to another ticket.

#### Preapprove a v1.8.11 worker repair

**Optional.** To let a continuous `run --follow --repair-lanes` controller bind a tested worker, the issuer adds `worker_policy` to the ownership release alongside `trace_sender`. Use `--diagnostic-replays` to acquire new diagnostic evidence. Omit the policy for manual releases. The placeholders and zero expiry deliberately fail validation.

```json
{
  "worker_policy": {
    "first": 274,
    "last": 280,
    "base_revision": "<40-lowercase-hex-repair-commit>",
    "base_worker_sha256": "<64-lowercase-hex-original-worker-digest>",
    "valid_until": 0
  }
}
```

By default the grant covers every epoch from `first` through `last`. To approve only specific epochs, add `"only_epochs": [274, 277, 280]` inside the example policy. The list must be strictly increasing, start at `first` and end at `last`. Null and empty lists are invalid. Omitted epochs stay excluded even if the controller acquires them later. Changing the selection requires fresh qualification.

Every selected epoch must already be assigned and exclusive, use `solana-v1.8.11` and have no transfer or private tail. Pin the original production worker. Set the expiry to a future Unix timestamp in seconds no later than the ownership expiry. Refresh the config's ownership digest and use the ordinary `check` and `bind` procedure. Wait for `release_bound` before adding worker entries.

By default, automatic builds require a signed failure at a verified position. A full diagnostic can also finish successfully and leave an open production failure after the controller removes the diagnostic workspace. To allow a separate repair for such a ticket, the issuer can add `"allow_retired_comparisons": true` to `worker_policy`. Enabling this option changes the policy digest. Omission preserves existing grants.

The controller checks the original production failure, every diagnostic replacement, the final exit and drain, and the workspace removal record. Restore-only runs and pending promotions are ineligible. Each ticket needs its own proposed change, review, mandatory tests and sample playback. Even identical proposals on these tickets stay independent. They cannot enter a comparison panel or adopt another ticket’s build. A completed diagnostic alone grants no retry or delivery credit.

Set `base_revision` to the repair source `--revision`. The first build requires that exact branch tip. A later build can use a previously enrolled merge at the tip under the same policy if the target file still matches the original. The controller waits for the earlier binding to take effect before using that merge. Overlapping edits require fresh qualification.

Only an unchanged proposal with a current vote can add the [isolated release build](src/recovery/agent/merge_tests/README.md#build-an-ordinary-release-worker) after mandatory tests and sample playback. If this build fails or the policy expires during it, the controller cannot seal that test result. Automatic enrollment requires a changed worker digest and a confirmed merge recorded as the remote tip. A revised edit, an already-present change without a tested receipt or a policy mismatch requires separate qualification.

Between maintenance batches the controller checks the active binding and fresh inventories. The artifact and worker filesystems must allow writes and execution. Pause, drain, pending reports or control requests, an existing `approved_runtime` pin and publication, binding or recovery errors block enrollment. Each target needs its own open local repair, matching failed plan and drained diagnostic, local inputs, absent archive and marker, and settled status. Holds, active owners and pending retries exclude a target.

The controller may enroll the originating ticket alone. It allows up to a minute for agreeing proposals to adopt the tested merge. The controller retains a compact build receipt with a `worker_build_checked` event. A later `release_bound` event for the same config proves adoption. A new ticket can then join even after the original epoch's detailed records have been retired. It needs an independent vote, agreement with the original and all current votes in the group, and matching evidence for the enrolled image, tests and sampled pairs. Both epochs must remain within the unexpired policy.

The controller seals a new ownership file and config under `$STATE/qualified-workers`, adding matching entries to `trace_sender.worker_repairs` and `replay.worker_repairs`. It probes the executables and rechecks the evidence before publishing the binding. Check `gate:worker_release` for errors. Each ticket needs its own `qualified_worker_release` receipt followed by `release_bound` for the same config digest. If a merged fix lacks automatic qualification, use the manual route below. Never replace a sealed executable in place.

A late enrollment can change the release while another agent is returning its decision. The controller rejects the old retry ID. If the ticket, correction, controller generation and dispatch still match, it asks that agent to review a fresh ID as soon as the queue permits. Committed retries retain their original dispatch checks.

Each selected epoch can enroll one worker under this policy. A later proposal for a different worker edit leaves the enrolled receipt intact and blocks sharing within that failure group. The agent can still assess the existing worker. A second fix needs a new release. The controller can check whether an earlier push landed, but cannot push another worker change for that epoch under this policy.

#### Offer a worker that delivered a historical epoch

Set `"allow_landed_workers": true` in `worker_policy` to let the coordinator offer a proven worker to the selected repair agents without asking the issuer about each ticket. The option defaults to false. It applies only to historical `solana-v1.8.11` epochs below 1000. It leaves E1000+ and live capture unchanged. Use `allow_retired_comparisons` separately to authorize proposals for new builds.

Before pruning the production records, the controller checks the retry grant, the worker used for replay, the archive and the successful delivery. When they match, it retains a digest receipt and records `worker_landing_verified`. If it cannot verify the enrollment or production records, it records `worker_landing_unavailable` and leaves the delivery intact.

The source epoch may fall outside `only_epochs`, but must remain in the same exclusive assignment with the same original worker hash. The controller checks the current authenticated archive and marker against the compact landing and requires status retirement. If different builds qualify, select one manually.

Each recipient needs an open local repair and its own completed diagnostic with a verified drain and workspace removal. A hold, competing review or exhausted retry budget blocks the offer. The controller checks the proposed release and probes the worker before binding it. Look for `landed_worker_offer` followed by `release_bound` with the same config digest. Each agent must still approve its own one-use retry. If an agent declines, its ticket stays open with the worker pinned. Switching workers requires a new release. The controller checks capacity and ownership before dispatch.

#### Qualify a v1.8.11 worker for related failures

Build the ordinary package with its pinned toolchain from `historical-runtime/v1_8_11` using `cargo build --release --locked --offline -p jetstreamer-historical-worker-v1-8-11`. Verify the reviewed commit and install a separate, immutable executable. The default profile resolves the mainnet feature accounts at Bank restore and activation. It reads activation state from the accounts. It does not force success or set a slot by epoch number.

Keep the shared worker, all observer pins, ownership scope and policies unchanged. For each approved epoch, the release issuer adds a matching entry to both `replay.worker_repairs` in the execution config and `trace_sender.worker_repairs` in the ownership file. Use the decimal epoch as the map key and refresh the config’s ownership pin.

| Field | Required value |
| --- | --- |
| `worker` | Separate absolute `path` and lowercase `sha256` of the ordinary executable |
| `base_worker_sha256` | Digest of the original production worker |
| `source_revision` | Full 40-character Git commit of the qualified build |
| `ticket_sha256` | SHA-256 of the exact stored `tickets.request` bytes, checked against the original failure turn |
| `failure_sha256` | The same ticket’s repair failure evidence digest |
| `diagnostic_drain_sha256` | Digest of the latest physically drained diagnostic on that ticket |

Use a controller and monitor that understand these fields. Check the release before binding it. Both release paths verify the original assignment and physical drain. Manual enrollment accepts a completed or failed diagnostic. Automatic enrollment follows the evidence rules in the active worker policy. Binding and adoption require a valid `--probe-worker-mainnet-features-v1` response and rejection of all twelve diagnostic probes. Existing operations keep their original plans.

**Expanding after a trial.** For manual selection, check the retained production records against the enrolled worker. Older compact landings prove the archive, marker and boundaries but omit the producing executable. Without a separate worker receipt the coordinator cannot offer that worker automatically. Identify related failures from each ticket’s evidence. Sharing a runtime alone is insufficient.

To draft one release for several related failures, give the planner the adopted config digest, the trial epoch, its compact landing digest and a comma-separated list of reviewed epochs.

```sh
"$GS" --state "$STATE" plan-worker-repairs \
  --config-sha256 "$CURRENT_CONFIG_SHA" --source-epoch "$TRIAL" \
  --landing-sha256 "$LANDING_DIGEST" --epochs "$RELATED_EPOCHS"
```

The planner reads the current authenticated inventory and checks local retirement, matching archive and marker, and absence of trial status. It builds the new entries from each ticket’s own failure and diagnostic drain. The output contains the complete proposed `worker_repairs` map and `approved: false`. An ineligible target stops the draft. If one diagnostic is still running, leave that epoch out until it drains.

Keep previous entries intact. All additions in a release must use the same original worker hash, replacement executable and Git revision. Have the issuer review the proposed map, put it in both files and refresh the ownership digest. Run `check` and `bind` once for the approved group. Wait for `release_bound` with the new config digest before another change.

With `--repair-lanes`, adoption automatically queues each eligible waiting ticket for review. A temporary status write or busy repair queue leaves its early review pending. Each agent receives its own retry basis, including the worker hashes, source revision and evidence digests. It must independently approve that exact basis. The controller schedules each approved replay as capacity permits and rechecks ownership, files and runtime limits. A grant covers one retry. Other epochs retain their previous workers and pending grants.

Count delivery only after authenticated readback, canonical marker verification and durable landing.

#### Manual checks without publication

From `generation-supervisor`, point `GS_R2_SAMPLE_INVENTORY` to a JSON array of authenticated `r2::Observation` records for eligible epochs in a private, writable directory. All three ignored tests make real range requests. The two merge rehearsals need a loaded SSH identity, `/home/ubuntu/.local/bin/codex` and the isolated runner. The reader rehearsal fetches `account-updates` and requires it to contain local HEAD. The worker rehearsal uses local HEAD and the prepared 1.8.11 dependencies. Both apply disposable edits. Neither invokes a model, pushes a commit or enrolls an executable.

```sh
export GS_R2_SAMPLE_INVENTORY=/absolute/private/verified-observations.json
cargo test --locked --lib live_r2_spot_check -- --ignored --nocapture
cargo test --locked --lib live_merge_checks_without_publication -- --ignored --nocapture
cargo test --locked --lib live_worker_checks_without_publication -- --ignored --nocapture
```

### Inspect a repair session

Use `diagnose` in a private terminal to inspect the session and decision history. Encrypted scratch carries the approved conversation with its epoch. Imported text cannot authorize actions. For the exceptional **operator intervention** state, print and copy the locked resume command. Close that chat before requesting a recheck.

```sh
"$GS" --state "$STATE" diagnose --epoch 290 --resume-command
# After the resumed session closes
"$GS" --state "$STATE" control recheck
```

## Optional repair broker

The default keeps tickets queued. Enabling repairs authorizes external disclosure of structured diagnostics, prior repair turns, pinned rule sections and the explicitly selected source blobs. Review the exact pinned revision and source files before enabling this. Use an absolute canonical `repairs.repository` and set `repairs.revision` to the release's full commit. Its Horizon R2 skill must match the approved rules digest. Set `enabled` to true and keep `model` exactly `gpt-astra-ultra`. Default `concurrency` is 1, `max_failures` 3 and `timeout_secs` 300. Provide `OPENAI_API_KEY` only to the trusted controller. The broker checks the official model endpoint and each Responses API model ID. An unavailable or unconfirmed model leaves the ticket queued. There is no alternate model or custom proxy.

Use `allowed_files: []` for diagnosis only. A narrow automatic retry requires independent transient transport evidence, a matching transfer diagnosis, no patch, and fresh controller checks. A cold replay retry preserves the prior attempt and requires fresh private state. Generic timeouts, integrity errors and ambiguous failures do not qualify.

For source proposals, select individual paths from `repair::EDITABLE`. Configure `sandbox_root` as a separate, root-owned, read-only tools image with the Rust toolchain, linker, libraries, `/usr/bin/cargo`, an offline dependency cache under `/cargo` and empty `/src`, `/dev`, `/tmp` and `/proc` mountpoints. Exclude home directories, credential files, sockets and campaign data. The unprivileged controller requires user systemd, bubblewrap and user namespaces. An isolated checkout tests one proposed file with frozen offline library tests, a single CPU quota, 8 GiB RAM, zero swap, 128 tasks and 4 GiB temporary storage. Budget for checkout space and the [storage census helper](README-storage.md). Back up the durable journal and evidence outside the disposable checkout.

Review the latest ticket with `explain --epoch 253 --evidence`. A passing sandbox result still requires human review, a separately integrated and qualified rebuild, and a new config and ownership release. Pause admissions, drain the affected work, stop the controller and confirm the epoch is in `Attention`. Use the digests printed for the **repair_patch and repair_tests evidence records**. The patch record contains a separate digest of the raw diff.

```text
generation-supervisor --state /srv/campaign/state approve --config /srv/campaign/new-config.json --sha256 <new-config-digest> --epoch 253 --ticket <latest-ticket-id> --patch <patch-record-digest> --proof <test-record-digest>
```

Approval checks the tested postimage, Git ancestry, receipt and drain. Resume with the newly qualified config. The broker cannot commit, deploy or grant deletion rights.

## Offline checks

Run from the supervisor crate with cached dependencies and the repository's test fixtures.

```text
cargo test --offline --lib auth::
cargo test --offline --lib replay::
cargo test --offline --lib repair::
```

These tests exercise local fixtures and rejection paths. Live Google permissions, model availability, actual host isolation, historical replay, reader qualification and publication all require separate deployment validation.
