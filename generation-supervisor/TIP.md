# Run a moving range and attach over SSH

A campaign such as `1000-tip` keeps its lower bound. Its upper bound grows
with finalized mainnet. A second, independent observation tracks ready Old
Faithful CARs and their slot indexes. An observed epoch gets a row in the
schedule. Only a separately authorized epoch can run or publish.

## First run on a second Linux host

Use the ordinary service account. Start in a fresh directory with no existing
execution binding. Keep the database and artifact root on the designated
campaign filesystem. This example assumes the home directory is there.
Build from the repository root. The standalone supervisor uses its own lockfile.

```sh
umask 077
cargo build --release --locked --manifest-path generation-supervisor/Cargo.toml
install -d -m 700 "$HOME/.local/bin"
install -m 0555 "${CARGO_TARGET_DIR:-generation-supervisor/target}/release/generation-supervisor" "$HOME/.local/bin/generation-supervisor"
export PATH="$HOME/.local/bin:$PATH"
export GENERATION_SUPERVISOR_STATE="$HOME/.jetstreamer-private/generation-supervisor/mainnet"
mkdir -p "$(dirname "$GENERATION_SUPERVISOR_STATE")"
generation-supervisor init --range 1000-tip
generation-supervisor service print
generation-supervisor service install
generation-supervisor service start
generation-supervisor service status
generation-supervisor tip
```

A fresh campaign starts paused. Discovery uses public HTTPS mainnet RPC and
Old Faithful metadata, without a cloud login. Leave it paused for a smoke
test. The first pass can take several minutes. Use `tip` again to see the
current finalized slot, latest ready CAR, gaps, last sample times, active
writer, verification states and blockers. Check `routes` and `doctor` before
admitting work. No archive upload, snapshot download or node bootstrap is
part of these commands.

Each epoch's `old_faithful` field preserves the last probe. Use
`backfill_available` for the CAR and index check at the report's `as_of`
time. A successful probe counts through `car_ready_until` (Unix seconds),
five minutes after the scheduled six-hour refresh. An expired observation
returns to `awaiting_car_or_index` until a new probe succeeds. This check
alone cannot authorize a replay.

When many checks are overdue, discovery gives the first missing epoch
waiting for historical input in the active range one of the eight probe
slots if its check is due. Other probes keep their normal order and all
retry delays still apply.

The foreground equivalent for a new directory is
`generation-supervisor run --range 1000-tip --follow --listen`.
Use one controller at a time. To resume the same directory, omit `--range`.
A stored fixed range stays fixed. Use `range all` to restore automatic growth
of intake after narrowing an open campaign. An explicit numeric intake
remains bounded even if it currently spans every enrolled epoch.

In execute mode the controller takes local destination locks and checks R2
inventory across the full tracked range, even for a single assigned epoch.
When the range grows during a pending status audit, the next scheduled
inventory covers the expanded range. New admissions wait for that inventory
and its matching status audit. Restarting preserves the 30-minute interval.

At each dispatch the ownership release must have at least the phase runtime
plus 125 seconds remaining. For example, a seven-day replay limit requires
604,925 seconds left when replay starts. The same check applies again at
delivery using its own runtime limit.

## Connect from another machine

Install a matching supervisor client locally. Put the remote binary on the
noninteractive SSH PATH or in `~/.local/bin` or `~/.cargo/bin`. Use an
OpenSSH alias or `user@host`. You can omit the directory to select among
running campaigns. Quote remote home paths to prevent local expansion.

```sh
generation-supervisor connect user@server mainnet
generation-supervisor connect -p 2222 -i ~/.ssh/id_ed25519 server '~/.jetstreamer-private/generation-supervisor/mainnet'
generation-supervisor connect server --campaign "$UUID" --once
generation-supervisor connect --local --dir "$GENERATION_SUPERVISOR_STATE"
```

SSH authenticates before raw terminal mode. A dedicated multiplexed connection
discovers the running campaign, then forwards its same-user Unix socket through
a private temporary directory. The local Ratatui client draws the dashboard.
The server exposes bounded display frames and the existing navigation and
controller keys. It never sends a database or credentials. No public TCP
listener, token, remote terminal or tmux session is required.

Use **q** or **Ctrl+D** to detach. **F6** returns to an interactive SSH login.
A failed connection retries quietly with delays up to 15 seconds, pinned to
the same campaign UUID. Navigation survives a reconnect. Commands with an
unknown result are discarded. Inspect the refreshed screen before repeating
a control. `--once` prints one frame for a noninteractive check.

## Reboot, controls and upgrades

`service install` writes a user unit named
`generation-supervisor-UUID.service` and enables it for the user manager.
For startup before the first login, check `loginctl show-user "$USER" -p Linger`.
If authorized, enable it once with `loginctl enable-linger "$USER"`.
Keep the state volume and any required credential files available at startup.
The unit pins the campaign ID, absolute state path and absolute executable.
It restores pause and drain decisions. Existing workers are reconciled using
recorded ownership before scheduling replacements. A boot-bound publication
release requires fresh approval after a host reboot.

* `control pause` suppresses new work. Existing owners can keep running.
* `control drain` also asks the independent live writer to stop. Wait for
  physical drain. The daemon stays available for inspection.
* `control resume` reopens intake for the enrolled capture or valid execution
  release. A plain shadow campaign continues discovery without a release.
* `service restart` restarts only the controller. `service stop` and
  `service disable` stop the controller and disable automatic startup,
  respectively. Drain first to stop the campaign's work.
* To add persistent run options, rerun `service install -- --sudo-read` or
  supply the complete reviewed option list after `--`, then restart.
  `service install --env-file /absolute/private.env` accepts a private
  user-owned file. Keep secrets out of CLI arguments and unit text.
  Helper processes and worker executables need their own reviewed pins.

For an existing tmux campaign, first record the exact invocation, recovery
settings, worker identities, deployment path and state. Retain the matching
binary until existing orders have drained. Stop the old controller under the
operator's handoff procedure before starting its replacement. Never start a
second writer to test adoption. Check status and the saved owners again
before enabling more work.

## What the two tips mean

Every minute the controller validates mainnet genesis, epoch schedule and a
monotonic finalized slot. It probes up to eight due completed epochs per pass.
A CAR needs a positive length and its 432,000-entry slot index. A missing
near-tip CAR is retried after five minutes, a lagging index after two minutes,
and transport errors with backoff. Old holes are revisited independently.
These are scheduling hints. Actual replay still checks archive contents.

For historical singleton replay, follow [TIP-replay.md](TIP-replay.md).
For the live end, first supply an independently managed non-voting Agave
validator with sufficient rooted transaction history and a retained full
snapshot. Follow [the live source guide](../jetstreamer-node/LIVE_ROOTED.md).
A fresh node starting mid-epoch usually cannot reconstruct that entire epoch.
Use the earliest fully covered boundary for capture. Backfill earlier epochs
from Old Faithful. Missing history or a failed block check stops the writer
at its last durable prefix. Preserve partial files and recover the missing
source before attempting to continue that prefix.

The campaign lower bound and the live writer's first epoch can differ.
Do not set the live start to 1000 unless the ledger and bootstrap reach it.
Leave `last_epoch` out of the node plan to rotate continuously. Keep output,
spool and scratch separate. Budget for the validator, replay Bank, private
archive copy, optional early spool, independent CAR replay, and delayed
retirement. Check both CPU affinity and memory controller delegation.
The live follower is pinned to Agave 3.1.12. Before enrollment, run
`jetstreamer-node --probe-live-snapshot "$SNAPSHOT"` on the retained full
archive. Agave 4.5.0 omits storage metadata this follower needs, despite
using the same archive version. Keep capture paused on a failed probe.
Passing the header check alone cannot qualify a different ledger version.

With the reviewed capture configuration from [TIP-replay.md](TIP-replay.md),
enroll it while paused. Resume only when ready to spend the reserved resources.

```sh
CAPTURE_SHA=$(sha256sum "$CAPTURE" | cut -d' ' -f1)
generation-supervisor service install -- --live-plan "$CAPTURE" --live-sha256 "$CAPTURE_SHA"
generation-supervisor service restart
generation-supervisor tip
generation-supervisor control resume
```

The enrolled plan and executable are immutable bindings. Restart with the
same plan. A capture-only campaign writes local data. The normal release,
R2 credentials and distinct tip permissions are required for remote writes.

## Verification, early data and independent replay

| `tip` trust | Meaning |
| --- | --- |
| `pending` | Awaiting a usable source or a first rooted progress sample. |
| `live` | Rooted replay is recording. Only complete, flushed buckets are eligible for preview. |
| `complete` | Producer closure exists. Independent reader evidence is pending. |
| `verified` | Local full PoH and plugin verification with approved boundaries has passed. Old Faithful can still be outstanding. |
| `corroborated` | An independent Old Faithful replay agrees with the verified live archive. |
| `disputed` | A comparison disagrees. Further promotion and retirement are blocked for review. |

`landed` is a separate fact. It requires the durable delivery record after
authenticated object readback, public playback, and the exact canonical
`.jet.sha256`. A remote pair found during inventory does not assert local
verification. The continuous writer never issues those proofs.

In the owner release, add a `tip` object alongside `exclusive`. Start with
permissions disabled and enable them individually under review.

```json
{
  "capture_sha256": "<exact supervisor capture JSON digest>",
  "early_access": false,
  "live_delivery": false,
  "retire": false,
  "audit_readers": {}
}
```

A release only covers its explicit assignments. Discovery never extends it.
With a configured spool and `early_access`, an exclusively assigned live epoch
can have a preview before its terminal expectation exists. Omit its reader
and any global fallback reader. This cannot authorize canonical delivery.
Once finalized, bind the new per-epoch reader and reviewed source inputs.
Use `live_delivery` for the canonical path. Add a distinct CAR reader under
`audit_readers` when ready. A running renewal preserves prior bindings and
permissions. Review new assignments as the campaign grows.

Previews use `early-access/v1/epoch-N/manifest.json` and immutable
`<sha256>.bin` objects. Verify chunk hashes, lengths and manifest continuity.
Read the header, full pages of 256 bucket references, inline bucket tail and
optional closed index/footer in order. An open prefix has no final JET index.
Each bucket covers eight slots. The manifest explicitly reports unverified
data. Updates use conditional writes and readback. They never create a
canonical checksum. Clients need a preview-aware reader. Automatic consumer
handoff to a local node is outside this rollout.

Build the comparator from the repository root with
`cargo build --locked --release --manifest-path tools/compare-tip/Cargo.toml`.
Pin its exact executable as `comparator` before capture. The later CAR pass
uses its own snapshot, reader, workspace and durable execution orders.
It compares semantic events, PoH and account notifications while checking
write-version continuity. It cannot overwrite a live publication. On a
mismatch keep both inputs and investigate the first divergent slot.

Retirement needs explicit `retire`, successful comparison, fresh authenticated
pair and status checks, both neighboring boundaries and an open-file census.
Use the matching `generation-supervisor-census` build for privileged checks.
Preserve compact completion and statistics, live restart markers, still-needed
audit evidence, shared snapshots and scratch. Monitor outstanding audits,
retirement and free space with `tip`, `routes` and `explain-storage`. A slow
or unavailable archive source can leave substantial local work pending.
