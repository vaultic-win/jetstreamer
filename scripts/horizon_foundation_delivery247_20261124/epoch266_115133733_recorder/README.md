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

## Shared control enrollment still required

Once the actual profile/preflight hashes exist, qualify these additions together:

1. Add `recorder266_115133733.rs` beside the retained native route. Bind the new
   profile, preflight, scope and receipt hashes; the actual cold cursor; top-level
   direct custody; source and exact coverage. Preserve every existing route.
2. Enroll that route in `foundation_roster.rs`, `focused.rs` and `disk230.rs`.
   Include its producer, periodic guard, terminal watcher, startup and verifier
   dispatch/collect owners. `frozen_bank.rs` already registers this Bank actor.
3. Add the new `HourlyScope`/terminal collector route and exact real-profile test.
   Locate its shared declarative table through `115127248` in
   `tools/horizon266-overlap-compare/src/terminal/hourly.rs` and `terminal.rs`.
4. Extend `jetstreamer-r2/src/fleet/focused_foundation.rs` for the exact new unit,
   profile, preflight, cap, slot range, registered guard and verifier identities.
   Carry the previous recorder and all 230/253/256 routes and their tests forward.
5. Adapt the retained `disk_startup.py`, `launch.py`, `verify_private.py` and
   `prepare_verification.py` using the actual hashes. Register automatic independent
   PoH verification before replay starts, including the new native release.

The predecessor production launcher contains hard-coded hashes and expectations;
it must not be used against this interval unchanged. Qualify the combined native,
collector and fleet tools under a controller-assigned compiler window, then seal
the standing release and reprice at actual replay admission. No prepared file or
passing static test is an admission receipt.
