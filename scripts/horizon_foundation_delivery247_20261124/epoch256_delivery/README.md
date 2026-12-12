# Epoch 256 ordinary publication

Use only the private build revision and a published descendant that restores
the original registry. The private revision adds publication256.rs and the
modified registry. Its foundation_roster_delivery256.rs copy is byte-identical.
The descendant restores foundation_roster.rs to 1ce451386. Publish only the
descendant or a merge retaining its parents. Keep that build revision in a
separate detached worktree. The accepted canonical paths must stay unchanged
for existing E212 and E230 controls. The companion epoch256_delivery_controls
preparer handles the native and fleet compiler kits.

Run the small read-only tests with the repository root as the working directory.

```sh
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch256_delivery/test_source.py -v
```

The ten Rust selectors in selectors.json remain mandatory. The executable is
the accepted private native roster. Use the actual SHA-256 values of the new
native release and fleet acceptance. The preparation digest below is fixed.
Use the actual committed handoff and launch digests for the last two steps.

```sh
V=/var/lib/jetstreamer
N="$V/horizon256-delivery-controls-v1002-dec12-v1-native"
F="$V/horizon256-delivery-controls-v1002-dec12-v1-fleet"
B="$N/output/horizon-native262-foundation-roster"
P=e77db51ce60b122fb62e1c7741ecd2cb01157b25efc29742dd94d25feb5358ac
sudo -n "$B" --delivery256-check "$N/native-roster-release.json" "$NATIVE_SHA" "$F/accepted-build.json" "$FLEET_SHA" "$P"
sudo -n "$B" --delivery256-launch "$N/native-roster-release.json" "$NATIVE_SHA" "$F/accepted-build.json" "$FLEET_SHA" "$P" "$HANDOFF_SHA"
sudo -n "$B" --delivery256-collect "$LAUNCH_SHA"
```

Check may run before closure. It writes local qualification evidence,
requires fetched origin/account-updates at the actual remote tip and checks
the private executable against its own accepted image. It binds both actual
builds, PID 1 successes, drains, complete predecessor depfiles, selector
outputs, the qualified uploader and four-thread reader. It checks the 28
published reader scopes and the 77 compiled paths. The deployed uploader
independently fetches account-updates before full playback and again before
committing the checksum.

Launch repeats qualification. Wait for the actual committed cohort at
horizon256-local-delivery-handoff-v1/completion.json, genuine guard and timer
drain, release of E256's replay CPUs and prior peer verifier dispatches that
still use older censuses. Prepare the empty root-owned 0700 directory
horizon256-reader-scratch-dec12-v1 on the same filesystem. Leave the delivery
state absent. Launch owns the shared cycle lock, shared destination lock,
fresh native roster, both prices against the qualified full fitter and the
absence-safe E227 projector, and a bounded authenticated missing-only inventory.
The native action itself must run outside the candidate's CPU group as an
ordinary root invocation. The uploader uses CPUs 48–51 and excludes siblings
112–115. Its limits are 32 GiB without swap, 1 GiB persistent evidence and
86,400 seconds. The archive and checksum remain on their committed inodes with
read-only binds. No source deletion or replacement is authorized.

While the uploader is active use this roster generation for all new quotes.
Track horizon-upload-256-current-reader-v1.service with the generated
horizon256-current-reader-delivery-v1/pipeline-claim.json, the independent
post-replay-pipeline gate and no active ordinary replay or diagnostic for
256. Retain the prior claim history and guard evidence. Require the actual
claim and measured same-invocation progress before reporting progress.

Collect only after actual successful PID 1 termination and physical drain.
It verifies the ordinary R2 receipt, whole authenticated SHA-256 readback,
current-branch reader, strict local full coverage, independent endpoints,
matching full local and public plugin counters and stream digest, public
inventory and final timestamps. The remote playback acceptance precedes
checksum commit. Only the final receipt and PID 1 success complete this path.
Keep all original evidence, scratch and payloads. If any check fails, preserve
the evidence and diagnose the specific gate before considering another action.
