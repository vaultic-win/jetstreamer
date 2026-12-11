# Endpoint 98249569 independent verification

This source prepares a future private verification chain for the actual retained
replay `d5adf5a7ad5343d680a435057bb8096a`, launch SHA
`961eb5bc2d92e4a3dde3d320447e37aa249ee2102882b4b3d7b8aaff77cd9b58`.
It does not alter its producer, launch plan, profile, controller executable, worker,
or accepted evidence. No verification result is presumed.

The controller's successful exit schedules the full-PoH dispatcher. The dispatcher
requires the exact successful terminal, actual producer/controller/guard drain,
recorded-boot PID 1 success, exact output custody, and a fresh native census and
full fit. The worker checks the whole archive SHA-256 and independently recomputes
all 32,214 positions / 30,300 blocks / 1,914 skips with the qualified current
reader. Its successful exit schedules collection. Collection binds its actual
invocation, PID 1 success event and physical drain before writing a drain receipt.

Only that collector's successful exit schedules the strict dispatcher. The second
worker requires the completed and drained full PoH, then compares all 24,300
positions / 22,800 blocks / 1,500 skips through 98241655 against the complete
predecessor. The Rust comparator requires both raw boundaries
112109474228..112184207586 and the first raw account event to agree before event
comparison. The arithmetic difference 3158681 never grants translation authority.
It checks all ten fields at the four retained checkpoints and the actual final
checkpoint, with whole-file hashes and final receipt/output rechecks. The previous
15,869-position result remains provenance only.

Both phases use separate native-registered dispatch/worker/collect units. Workers
propose CPUs 28–29 (+92–93), 16 GiB noswap, 128 MiB evidence and 1,800 seconds each;
handlers propose CPU 37 (+101), 1 GiB noswap and 4 MiB evidence. These are candidate
ceilings, not reservations. Installation checks a fresh deferred fit retaining
all incumbent charges, adding the worker, handler and bounded installer envelope.
Only the exact existing 227 producer/controller may overlap those future cores.
The original controller's existing 512 MiB charge is surfaced as native evidence
before its identity is projected into the unchanged fitter; it is not charged
again or omitted. Each actual worker still takes a separate fresh full fit after
closure. `OnSuccess` is used after actual service exit; no path watcher or
`After=`-only ordering substitutes for drain.

Archive custody remains root-owned/nonwritable. The producer's single-link
1000:1000 mode-0600 manifest stays unchanged, with its full identity and hash
rechecked. Receipt directories remain sealed; all static members receive explicit
read-only bindings where CAP_DAC_OVERRIDE is used for dynamic receipt creation.
The new strict comparator validates predecessor PID 1 records on their recorded
boot `3b17d0055c3a4a0e8841da097e0957b5`, never the current boot by assumption.

## Qualification and installation handoff

The isolated source must first be integrated by the root owner and remotely
contained. Native, collector and fleet qualification must preserve the accepted
donor features, compiler/dependency vectors and retained test union. The new
native selector is:

```
native262::foundation_roster::verification_handoff::tests::retained227_98249569_verification_and_strict_owners_are_sequential_and_exact
```

All nine `checkpoint227_overlap::retained98249569::tests::*` selectors listed in
`prepare_verification.py` must execute in the collector. Include the two
`retained_98249569-{checkpoints,predecessor}.json` files in its actual compiled-source
map. Fleet must rebuild against the new native library and run the existing exact
98249569 checkpoint test. Python metadata tests are `test_verification.py`.
Rust parsing is not compiled qualification; source-only tests do not constitute
an archive scan or successful future verification.

After actual accepted builds and drains, from the exact clean published source:

```
sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_retained/prepare_verification.py \
  --native-release ACTUAL_NATIVE_RELEASE_PATH ACTUAL_SHA \
  --collector ACTUAL_COLLECTOR_ACCEPTANCE_PATH ACTUAL_SHA \
  --fleet ACTUAL_FLEET_ACCEPTANCE_PATH ACTUAL_SHA \
  --fleet-selector ACTUAL_RETAINED_98249569_FLEET_SELECTOR \
  --revision ACTUAL_PUBLISHED_REVISION --stage NEW_PRIVATE_STAGE --seal
```

The preparer verifies exact tests, artifacts, PID 1 success/drains, source maps,
actual launch and bootstrap lineage, and current reader equivalence. It captures
one exact launch PID 1 Started event to bind the replay's boot. It emits the
sealed release, two immutable packages and a prepared receipt. It performs no
census or installation. It prints the exact root installation command, including
the bounded 512 MiB installer scope. No acceptance digests are hardcoded before
those builds exist.

Installation consumes that exact prepared path/SHA and rechecks all sealed data,
takes a fresh full census/standing fit, installs inactive handlers and attaches
only the exact live controller's OnSuccess drop-in. It never restarts the producer
or directly starts a verifier. If the controller already drained, installation
requires its genuine closed-output proof and returns a root dispatch command
instead. A change during arming fails closed and requires exact event
reconciliation; there is no blind retry. Future source/owner changes require a
qualified donor transition if the sealed census no longer recognizes every live
owner. Final verified-drain evidence does not authorize R2 publication.
