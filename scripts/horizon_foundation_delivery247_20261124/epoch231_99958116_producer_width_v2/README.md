# Epoch 231 producer launch after the epoch 264 handoff

This launcher uses the six-CPU roster built from
`e52553e48fd3be46d680eee16fdfed5a1753b62f` to quote the four producer CPUs,
the guard and the terminal watcher. It retains the original verifier release
`7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6`.
Both admission and registration retain `dispatch_release` and record the
corrected pair in `producer_control_release`.

The epoch 264 dispatcher has already run. The check in `after_trigger.py`
binds its installation to the original terminal, PID 1 exit, dispatch,
admission, verifier launch and full PoH evidence. It authenticates the sealed
source files in both earlier directories and checks the original unit links.
This evidence grants no capacity credit. Epochs 212 and 266 still require the
original unused dispatcher checks.

Run `test_width.py` and `test_trigger.py` with `/usr/bin/python3 -IB` and
access to the sealed receipts. Both tests use read-only evidence.

## Root operator procedure

1. Publish this additive source with the original verifier and the matched
   native and fleet qualifications intact.
2. Run `/usr/bin/python3 -IB PACKAGE/prepare_deployment.py --stage NEW_STAGE --revision PUBLISHED_REVISION`.
   Inspect the two emitted plans and seal them using their bound Rust sealer
   commands. Verify fourteen Python files and the width alias in the operator
   directory, then compare all five production files to their sealed originals.
3. Set `OPERATOR` to `/var/lib/jetstreamer/horizon231-99958116-retained-producer-width-dec13-v2`.
   Run `/usr/bin/python3 -IB "$OPERATOR/seal_release.py" --native NATIVE_ACCEPTANCE_PATH NATIVE_SHA --fleet FLEET_ACCEPTANCE_PATH FLEET_SHA --native-release NATIVE_RELEASE_PATH NATIVE_RELEASE_SHA --revision PUBLISHED_REVISION`.
4. Run `/usr/bin/python3 -IB "$OPERATOR/launch.py" check PRODUCER_RELEASE_SHA`.
   Check that the producer has no prior admission or worker in this generation.
5. Launch once under the bounded startup scope with
   `systemd-run --scope --quiet --unit=foundation231-99958116-retained-startup-width-dec13-v2.scope --property=MemoryMax=512M --property=MemorySwapMax=0 -- /usr/bin/python3 -IB "$OPERATOR/launch.py" launch PRODUCER_RELEASE_SHA`.

The launcher performs a fresh census, checks the fit under the cycle lock,
and repeats the fit with the guard active before releasing the producer.
Verify the registration and watcher against the running process. A failure
after admission requires a separate review of the saved startup and drain
evidence before any further attempt.
