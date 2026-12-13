# Retained epoch 231 through slot 99958116

This operator uses the accepted V3 adjacent parent and 20 read-only startup bindings.
Its publication gate checks the exact joint E231 and E229 control generation, including the original E227 and E256 receipts. The installed verification actor comes from the additive E231 source alias. Its compiler entry remains keyed by the canonical source path.

The compiler and both installed verifiers use the E227 owner projector from `epoch227_98265248_after256_owner_v1`. Keep the launch plan and its original launcher reference unchanged. The controller receipt also binds the operator, projector and deployment seal. The projector verifies the four sealed members before comparing the live command with the separate operator path. Earlier controller generations retain their original projectors.

For the recorded E256 reader, the joint comparison accepts either the launch command or the exact form observed after the service manager reloaded. The second form clears only the serialized start time and PID. The claim, admission, invocation, main PID, start ticks, remaining unit fields and capacity charges still have to match.

## Order of operations

Use the published revision that contains the generated joint source gate. The V3 preflight, joint contract, three compiler acceptances, full compiler drains, automatic E227 verification installation and active V7 registration must all be genuine. Resolve the values below from those receipts. Every staging directory must be fresh and absolute.

1. Prepare both E227 dispatcher generations from the same V7 installation. Run the two sealer commands returned by the first command and use the returned prepared receipt digest in the second. Retain all original scopes, worker arguments and collector links.

```sh
scripts=scripts/horizon_foundation_delivery247_20261124
peer=$scripts/epoch227_98265248_after231_229_dec13/transition.py
sudo -n /usr/bin/python3 -IB "$peer" prepare --revision "$revision" --qualified-sha "$qualified_sha" --original-installation-sha "$installation_sha" --stage "$peer_stage"
sudo -n /usr/bin/python3 -IB "$peer" install --stage "$peer_stage" --prepared-sha "$prepared_sha"
```

2. Prepare the operator. Inspect and run the returned Rust sealer command. This does not start any unit.

```sh
operator=$scripts/epoch231_99958116_production_dec13
sudo -n /usr/bin/python3 -IB "$operator/prepare_deployment.py" --revision "$revision" --stage "$operator_stage"
```

3. Bind the actual acceptances and install the idle automatic dispatch and collection units. The command performs the startup check and emits the exact scoped command in a handoff protected by a SHA-256 digest. Its successful return grants no admission.

```sh
installed=/var/lib/jetstreamer/horizon231-99958116-retained-production-launcher-dec13-v2
sudo -n /usr/bin/python3 -IB "$installed/finish_controls.py" --revision "$revision" --qualified "$qualified_path" "$qualified_sha" --verification-stage "$verification_stage"
```

4. Use only the resulting command after the operator responsible for capacity releases the slot. It requests a fresh native quote and rechecks the full census under the cycle lock. An expired quote or observation, changed E227 controller, missing E256 charge, conflicting CPU or changed immutable source blocks startup. The controller completes the expensive task check before starting the guard timer. It verifies PID 1 success, preserves the first guard sample inode and digest, checks current owners, timers and free capacity, then releases only the matching protected actor.

The startup scope uses 512 MiB. The native candidate totals 209,916,526,592 bytes of RAM including startup, 26,038,239,232 bytes on HOME and a 96 GiB scratch mount within the producer limit. Reserve cores 16–19, 26 and 27 with their SMT siblings. The terminal watcher can trigger private verification only after genuine replay closure. The verifier has 16 GiB and 7,200 seconds for full PoH over 38,742 positions and strict overlap over 30,675 positions. Publication remains outside this operator.

## Offline checks

Run `test_controls.py` and `test_launch.py` with Python 3 and `-IB`. Use `../epoch231_99958116_after227_dec13/test_owner.py` for the synthetic E227 owner and installer checks. The additional adjacent actor test uses `METADATA_V1051=1` and read access to the exact accepted V3 qualification only. The tests never launch a producer, verifier or guard.
