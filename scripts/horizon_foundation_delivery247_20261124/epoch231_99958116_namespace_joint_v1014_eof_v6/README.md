# Epoch 231 EOF-only V6

V5's workerless negative passed (`45ae27f7…`). Its guarded copied-worker
EOF attempt failed at the exact child cmdline assertion, after the copied
executable inode matched. The actual cmdline was not retained. The old source
contains a genuine NUL byte literal; this is not an escaping correction.
An exec startup window is a hypothesis, not a proven diagnosis.

V6 accepts only two consecutive exact argv observations with the same positive
start ticks, live child, exact executable inode/length, parent PID, cgroup,
mount namespace and dropped credentials. Only an empty argv may wait; every
wrong nonempty argv fails immediately. At most 256 empty observations are
allowed, within the original five-second copy/exec/EOF deadline. The receipt
retains the count and both exact argv digests. The stdin pipe stays open until
attestation; no bytes or frames are sent, then EOF must produce exit 0 and
empty stdout/stderr. Output files retain the original exclusive binary-open
mode and Popen arguments. All children are reaped, including failure paths.

Only `horizon231-99958116-worker-eof-joint-dec12-v6` is prepared. The V5
workerless kit is read-only predecessor evidence and is never rendered again.
`failure_policy.py` binds both the passed negative and root's immutable V5
failure `c3bfed2805…`, including its PID 1 closure, two drain observations,
failed unit state, guard/controller closure and no-replace retained tree.
The controller never resets or changes the failed V5 unit.

Root preparation, after source publication, uses `prepare.py --phase worker-eof`
with the same seven exact V3 control digests, a current matched report,
`--revision` naming this published source and a fresh `--stage`. No new binary
is required. Seal the generated deployment through the existing deployment
helper. Invoke the sealed `qualify.py REQUEST_SHA 45ae27f7b86e532019b8dfbf125b5f256139b1de1a09b65cd46c4b06aedc0f96`
inside `foundation231-99958116-worker-eof-controller-joint-dec12-v6.scope`
with `MemoryMax=512M` and `MemorySwapMax=0`.

The native fit, source identity, parent/controls qualification, live source
bindings, private mount setup, exact noexec source policy and real guard are
unchanged. Proposed placement remains CPU 16, guard 17, excluded siblings
80–81; total charged RAM 3.5 GiB, evidence 512 MiB, 90-second fixture bound.
This is not an admission or reservation. An active corrected E264 producer
requires an actually qualified compatible control transition; these V3
controls must not be assumed compatible.

Offline checks: `sudo -n /usr/bin/python3 -IB test_metadata.py`. These exercise
source contracts, the exact retained V5 metadata, simulated process samples
and receipt mutations. They do not execute the worker, query host state,
acquire locks, compile, stage, seal, transfer or launch a service. Root still
must execute and accept the real V6 EOF fixture before production.
