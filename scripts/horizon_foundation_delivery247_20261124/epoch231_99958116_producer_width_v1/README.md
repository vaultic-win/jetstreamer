# E231 producer-only width correction

This additive launcher uses the corrected native/fleet pair built from
`e52553e48fd3be46d680eee16fdfed5a1753b62f` for the six-CPU focused quote.
The immutable V4 verification release remains
`7d9332d2147aace1b63e4fe4decb0702cda8735bc9849e7946222010164b02d6`.
The original collector, private verifier scope, installed dispatchers, profile,
worker, node, guard, startup actor and all namespace views are unchanged.

Both admission and registration retain their original schemas and
`dispatch_release`; each adds exactly `producer_control_release`. That new
release binds the corrected pair, their original V4 donors, successful PID1
builds and drains, one changed compiled source, all inherited exact tests, the
new CPU-width test, the native registry prerequisite, and the published alias.
It does not replace or install a verifier.

The original V4 native and fleet live-owner paths inspect the same required
registration/admission/profile/namespace fields. The original node reads the
admission as JSON Value; the original collector similarly reads registration
fields. They permit the additive producer provenance field. The original
verifier uses its original release and census, not the focused producer quote.
A genuine fresh fit still decides production admission and retains the active
E264 verification generation.

The runtime destination is
`/var/lib/jetstreamer/horizon231-99958116-retained-producer-width-dec13-v1`.
All commands below belong to root's coordinated future operation. No command
has run as part of source preparation, and no corrected artifacts are assumed.

1. Publish this additive commit and qualify c's exact native/fleet compiler kits.
2. Prepare operator and identical production plans:
   `sudo -n /usr/bin/python3 -IB PACKAGE/prepare_deployment.py --stage NEW_STAGE --revision PUBLISHED_REVISION`.
   Execute only the two emitted, hash-bound sealer commands. The operator plan
   has 13 Python members plus the byte-identical `width-alias.json`; production
   has the original five files.
3. From that sealed operator, create the separate producer release:
   `sudo -n /usr/bin/python3 -IB OPERATOR/seal_release.py --native NATIVE_ACCEPTANCE_PATH NATIVE_SHA --fleet FLEET_ACCEPTANCE_PATH FLEET_SHA --native-release NATIVE_RELEASE_PATH NATIVE_RELEASE_SHA --revision PUBLISHED_REVISION`.
   The exact published alias is included in the deployment, so no separate
   writable checkout alias is accepted.
4. Check: `sudo -n /usr/bin/python3 -IB OPERATOR/launch.py check PRODUCER_RELEASE_SHA`.
5. Quote or launch only at root's assigned time. For actual launch:
   `sudo -n systemd-run --scope --quiet --unit=foundation231-99958116-retained-startup-width-dec13-v1.scope --property=MemoryMax=512M --property=MemorySwapMax=0 -- /usr/bin/python3 -IB OPERATOR/launch.py launch PRODUCER_RELEASE_SHA`.

`launch.py quote` obtains a fresh native quote without admitting a producer.
The original complete fitter and guard-held second fit run unchanged. The
watcher retains the original collector and OnSuccess verifier dispatch.
Failure closure still keeps the guard until physical drain. No existing state,
release, installation or deployment is rewritten.

Validation: `python3 -IB PACKAGE/test_width.py` runs offline synthetic receipt
rejections and compares the genuine permitted V4 metadata. Synthetic corrected
builds are never written as receipts. Rust qualification and actual launch are
separate root-owned gates.
