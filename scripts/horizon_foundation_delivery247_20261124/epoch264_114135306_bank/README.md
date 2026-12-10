# Next 264 prerequisite binder and cold Bank

This source prepares checkpoint 114128536 for replay 114128537–114135306. It uses the genuine previous terminal `1e2bc944`, full PoH completion `94f6a4b5` and drain `96feeec8`, source `6e928cfb`, and single-copy custody `03f83850`. The genuine warm cursor is 182940829740. A new cold cursor and all eight consensus comparisons must come from the actual zero-entry restore; no previous probe result qualifies this checkpoint.

The already accepted binder artifact `d0f19bb1` is reused unchanged. Its original acceptance `c3a79390` has five passing pure tests and one ignored future-closure test. The current Python metadata tests independently check the now-existing closure and custody, but do not claim that the ignored Rust test ran. The root controller must run the actual binder after new native qualification.

## Qualification and source publication

All changes are isolated source preparation. The host controller coordinates merging this commit with the next266 controls, source publication, and the bounded shared build. Both exact selectors must actually pass and be recorded in `additional_exact_tests`:

- `native262::foundation_roster::frozen_bank::tests::following_264_bank_pins_its_actual_actor_and_new_bootstrap`
- `native262::foundation_roster::following264::tests::following_binder_rejects_foreign_owner_source_and_command`

Retain the donor test union, including `frozen_bank_has_exact_scope_and_envelope`. The current native release `032fb92e` has neither new264 route and is deliberately rejected. Existing collector/fleet consumers that embed the native roster must be qualified from the coordinated source union before use.

## Root-controlled sequence

The placeholders below are the full published revision and actual accepted native release reference. No command in this document has run.

1. From this published operator directory, seal the binder with:
   `sudo -n /usr/bin/python3 -IB prerequisites.py seal --revision REV --native-release RELEASE_PATH --native-release-sha256 RELEASE_SHA`.
2. After root timing release, use the same arguments with `admit`, then run `prerequisites.py finish` only after actual service exit. Admission requires the exact previous producer, guard, timer, watcher, verifier dispatch, verifier and collection owners physically drained. A failed marker is not silently reset. The binder uses CPU47 (physical47/111),128MiB RAM,64MiB evidence,60s.
3. Consume the actual new `bank-prerequisites.json` digest and a fresh accepted observation with:
   `sudo -n /usr/bin/python3 -IB prepare.py seal REV OBSERVATION_PATH OBSERVATION_SHA PREREQUISITES_SHA RELEASE_PATH RELEASE_SHA`.
   This validates inputs and Rust-seals the new Bank controls and group-readable root:1000/0440 scope. `inputs` and `quote` remain separate operations; `quote` performs a resource census and requires root timing.
4. The exact actual Bank launch takes both scope path and digest:
   `sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114135306-frozen-bank-dec10-v1/probe.py run /var/lib/jetstreamer/horizon264-114135306-frozen-bank-dec10-v1/scope.json SCOPE_SHA`.

Bank candidate envelope: CPUs42–45 (siblings106–109),guard46/110,144GiB worker plus1GiB guard,96GiB tree plus64MiB evidence,900s, no swap. The qualified actor retains the 750-second accepted-observation age gate and its fresh full fit. It retains all current owners, guard timers and held RAM using the unchanged qualified fitter; the old max-all-guard-floor helper is not used. The actor's helper dependency paths intentionally remain in the accepted266 compiler package.

The scope's `source_revision` retains the qualified historical worker provenance from the previous Bank scope. New operator and accepted native source revisions are independently bound by `source-binding.json`, `prerequisite-binding.json`, and the actual native release. The current264 producer profile has no `source_revision` field.

The private binder directory stays0555. The service permits receipt creation with the proven minimal DAC capability pair and read-only mounts over every sealed member. Archive/manifest files remain at their accepted1000:1000/0600 ownership and mode; exact full identities are checked again immediately before execution and completion.

## Source checks

`sudo -n /usr/bin/python3 -IB -m unittest discover -s scripts/horizon_foundation_delivery247_20261124/epoch264_114135306_bank -p 'test_*.py' -v`

These 17 metadata tests include the actual closure/custody and compiler schema, worker/run/fitter equivalence, exact predecessor unit names, all consensus field mutations, custody/output identity drift, stale native rejection, and separately labelled synthetic pending-binder/cold-result fixtures. They start no unit, perform no census or restore, and write no evidence that could be mistaken for a successful Bank witness. Rust sources have only been syntax checked; shared compiled qualification remains required.
