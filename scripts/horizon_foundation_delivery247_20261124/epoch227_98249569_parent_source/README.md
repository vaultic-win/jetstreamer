# Epoch 227 parent source for retained endpoint 98249569

This source adds one mutually exclusive parent endpoint feature. It preserves the
98217355 held bootstrap, all five checkpoint names, and every observed field of
the four retained cold checkpoints. The predecessor manifest must match its exact
worker/archive, 24300-position range and raw 112109474228..112184207586 cursor
range. The new terminal Bank and cursor remain unknown until actual replay.

The parent requires the actual accepted new worker digest through
JETSTREAMER_EPOCH227_CHECKPOINT_WORKER_SHA256. The new native test explicitly
rejects a missing or zero compile-time binding; no placeholder qualifies it.
Source-only Python tests and Rust parsing have passed. No Cargo/native tests run.

parent-source-preparation.json carries fifteen exact future tests, including all
ten accepted 212 donor selectors, both prior227 test obligations, and three new
production-predicate tests. Preserve the two retained ignored input tests with
--ignored. The old98241655 test is deliberately enabled under the new feature
and still validates its original checkpoint fields while accepting the new bound.

prepare_inputs.py CHECKOUT REV NEW_STAGE emits only the Rust sealer plan for the
exact checkpoint-name and predecessor metadata files. It does not install or seal
anything. The fixture predecessor is an exact metadata copy with original782c
hash; the 7.3GB archive was not read or copied. Root owns source publication and
actual sealing, namespace and admission.

The Cargo-image operator remains a separate dependency. See the reviewed current
212 donor route under ../epoch227_98249569_worker/PARENT-NEXT-ROUTE.md. Its old231
schema readers require explicit adaptation, not path replacement. Actual new
worker acceptance, new exact resolved feature graph, fresh exclusive image
custody, cache/artifact verification and PID1/mount/cgroup drain remain required.
