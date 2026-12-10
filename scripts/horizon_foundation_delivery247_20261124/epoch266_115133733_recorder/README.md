# Epoch 266 successor preparation

This adapts the retained qualified namespace and profile route for slots
115127249–115133733: 6,485 positions, 5,700 original-entry blocks and 785 skips.
It reuses the qualified node `74025876` and worker `763f1aff`, three immutable
index bindings and genesis. The single held bootstrap is slot 115127248,
generation 1641767235435625, 16,442,948,464 bytes, SHA-256
`2bd187017ca8499a9cee5b5d04c2e28d5c1a47d1ecddeeccfbe42ea09e2d7c15`.

`namespace.py` is the adapted actor. Seal it as `probe.py` in
`/var/lib/jetstreamer/horizon266-115133733-recorder-workerless-dec10-v1`
with the existing Rust deployment sealer. Its `profile()` is read-only. The
`qualify` entry point requires root timing and a fresh native census using
release `f1336100`; the exact guard set and 26 GiB held RAM are rechecked by the
digest-pinned auxiliary fitter. The experiment uses CPU 60, guard 61, 3 GiB
combined no-swap RAM, 144 MiB disk and a 90-second runtime. It verifies the
current network namespace with `if_nameindex`, exact five data bindings,
the original node/worker, and kernel EACCES before historical-worker execution.
The fixture root is preserved under its kit after manager and cgroup drain.

After the controller grants timing:

```
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon266-115133733-recorder-workerless-dec10-v1/probe.py qualify
```

The Bank and namespace receipts remain distinct. `seal_profile.py` requires the
actual Bank and fixture receipt digests as its two arguments. It binds Bank
invocation `ca526e3f3ed54e999d36906f1dc3ce03`, scope `54f616e7`, the predecessor's
independent full-PoH closure and all eight consensus fields. It derives the signed
write-cursor difference from the actual new Bank and keeps normalized archive
joining unverified. It never inherits the predecessor's cursor delta.

Create the new runtime directory with the normal Rust deployment sealer, seal
`seal_profile.py` under its `control-assets`, and then run:

```
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon266-115133733-recorder-disk-v1/control-assets/seal_profile.py BANK_DRAIN_SHA FIXTURE_DRAIN_SHA
```

The resulting profile retains CPUs 56–61, guard 62, terminal 63, 144 GiB worker
RAM and a 192 GiB ext4 tree. The native quote must charge startup, guard, terminal,
sampling and evidence allowances and all executing peers before production.

## Shared control enrollment

The native admission, terminal collector, fleet scope, and automatic verification
handoff now include this exact interval. Existing routes remain registered. The
new real-profile qualification selectors are:

- `native262::foundation_roster::recorder266_115133733::tests::next_266_accepts_the_verified_predecessor_and_workerless_fixture`
- `terminal::hourly::tests::next266_accepts_local_cursor_translation_only_at_the_verified_bank`
- `fleet::focused_foundation::tests::next_recorder_266_binds_the_measured_bank_and_rejects_foreign_profile_and_cold_cursor`

The actual profile SHA-256 is `4116ae78586ad8185d28b46007d0e1be2806017f69dec001eb67d07b1b03571e`;
preflight is `156ad108b157448fa336b8b4b9ab3b02adf87939cc409140885a184e85819340`.
To break the profile-hash/static-asset ordering dependency, generate the four
profile documents into private staging while retaining their canonical runtime
references, then use the Rust deployment sealer to publish those exact bytes.
Seal startup dependencies under `assets` and controllers under `control-assets`.

`connect_controls.py REVISION NATIVE_ACCEPTANCE FLEET_ACCEPTANCE COLLECTOR_ACCEPTANCE`
consumes the three accepted build receipts after the shared compiler has drained.
It binds their actual PID 1 successes, source hashes and new exact tests, creates
the dispatch release, and installs the separately admitted verifier and collector
handoff. It does not take a census or start replay. The launcher requires that
installation and a fresh full roster, including exact live guards and retained
RAM, before it permits worker execution.

Root retains final production timing. Invoke the installed `launch.py launch`
through `foundation266-115133733-recorder-disk-startup-v1.scope` with `MemoryMax=512M`
and `MemorySwapMax=0`, passing the actual dispatch release digest. The launcher
rechecks all prerequisites, reserves worker/guard/terminal/startup capacity, arms
protection before worker release, and sets automatic terminal-to-full-PoH handoff.
Normalized archive joining remains unverified even after local private PoH passes.
No prepared file or passing static test is an admission receipt.
