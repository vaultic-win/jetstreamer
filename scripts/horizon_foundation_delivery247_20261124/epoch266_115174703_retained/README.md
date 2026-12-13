# Epoch 266 through slot 115174703

This package extends the hourly recorder using the retained snapshot at slot 115133733.
It covers slots 115133734–115174703. The full pass requires 40,970 positions,
34,000 blocks and 6,970 skips. The first 33,847 positions must match the preceding
archive exactly. The remaining 7,123 positions contain 6,400 blocks and 723 skips.

The six intermediate checkpoints and the restored Bank must match all ten fields.
The previous raw write range is [188195934302, 188318781042). The prior strict
comparison ended at 188292340613. The original cold and warm restoration cursors
remain distinct. Neither comparison allows a translated cursor.

## Offline review

Run the following from this directory. The copy test uses UID 1000 and a temporary
regular file. The metadata test only consumes the prior closed control documents,
fixture metadata and guard receipts linked by the two accepted namespace drains.

```sh
/usr/bin/python3 -IB test_worker_exec_probe.py -v
/usr/bin/python3 -IB test_source_controls.py -v
/usr/bin/python3 -IB test_render.py -v
sudo -n /usr/bin/python3 -IB test_metadata.py -v
```

## Integration and qualification

The joint controls integration supplies the source policy, source gate and exact
compiled aliases. Replace the digest placeholder in each of launch.py and
verify_private.py with the SHA-256 of the final source_policy.py before building.
Use the E212 V2 corrected fleet input from f5f2aeae. Keep both E212 roots, all
active peers, and their earlier source aliases. The overlay adds two modules and
updates eight paths. The generated Rust tests listed in selectors.json must run
alongside the inherited and peer dispatch suites.

Use the published, clean operator checkout, with REVISION equal to its full commit.
The metadata renderer must check both original fixture outputs. The metadata-only
projection used in tests does not authorize a deployment. Choose fresh, absolute
PLAN_STAGE and VERIFY_STAGE directories. Run the two Rust sealing commands printed
by prepare_deployment.py in runtime then assets order before qualifying the shared
control builds.

```sh
PROFILE_DIR=/home/ubuntu/.jetstreamer-private/266-115174703-profile-dec13-v1
sudo -n /usr/bin/python3 -IB render_profile.py --stage "$PROFILE_DIR"
sudo -n /usr/bin/python3 -IB prepare_deployment.py --revision "$REVISION" \
  --profile-dir "$PROFILE_DIR" --stage "$PLAN_STAGE"
```

After all three builds pass and drain, use their accepted-build.json paths and the
joint qualification receipt. The qualified controls must bind the same source
policy and peer dispatchers. Finish the peer transitions before replay admission.

```sh
sudo -n /usr/bin/python3 -IB finish_controls.py \
  --revision "$REVISION" --qualified-controls "$QUALIFIED" \
  --roster "$NATIVE" --collector "$COLLECTOR" --fleet "$FLEET" \
  --verification-stage "$VERIFY_STAGE"
```

This installs inactive verification handlers and checks the startup plan. The
separate command it returns prices all current owners and the held receiver RAM,
then checks the locked quote again before starting the replay. The producer uses
CPUs 56–61, guard 62 and terminal 63, excluding siblings 120–127. Total memory
is 227.5 GiB including guard, watcher and startup. The 272 GiB tree, 10 GiB
sampling allowance and 128 MiB receipts require 302,929,412,096 bytes of free
space in addition to existing protections. Runtime is capped at 21,600 seconds.

The guard releases the unprivileged worker probe before the node can start. Six
read-only, noexec bind mounts remain in place. The probe verifies a distinct
scratch copy, EOF without initialization, clean exit and root approval. Verification
uses a fresh admission only after successful terminal and physical drain. It
runs on CPUs 56–57 with 5 GiB, with limits of 1,800 seconds for full PoH and
3,600 seconds for strict overlap within the 6,300 second service limit.
This package grants no publication or normalization authority.
