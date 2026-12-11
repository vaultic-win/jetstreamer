# Epoch 231 unused verifier donor transition

The retained epoch 231 verifier must recognize the newly admitted epoch 212 owner.
Its existing collector also checks every compiled source against the current branch;
three old collector inputs changed. This transition therefore derives a separate
verification-only release using the accepted 212 native and collector v2 builds.
It preserves the original `e30f0cef` producer release, registration `c5b21939`,
producer invocation `cc1a437b05264bc69f133e5add316fd5`, watcher, profile, reader,
actor bytes, fleet binding and CPU layout.

`transition.py prepare ABSOLUTE_STAGE` only reads saved metadata and Git objects,
checks accepted build/drain bindings and source maps, and writes a fresh immutable
metadata packet. It does not seal, inspect live processes, query services, obtain a
census, or invoke a compiler. Run its metadata tests with `python3 -IB test_transition.py`.
The tests inspect genuine saved metadata and use synthetic process trees.

The controlling root must publish the exact local source commit, verify remote
containment, review the packet and choose execution timing. The concrete execution
command is `sudo -n /usr/bin/python3 -IB /absolute/source/transition.py apply
/absolute/stage/prepared.json PREPARED_SHA256`.

At execution the operator checks source containment and every accepted native and
collector source input again, takes the shared cycle lock, and proves that the
producer and watcher still have the same invocation, PID, cgroup and start ticks.
It requires all three verifier units to be unused, with no PID, invocation, job,
cgroup or retained journal entry (both service and PID1 unit selectors). It rejects
any filesystem consumer using the existing qualified no-consumer helper. Exact
loaded unit argv, fragments and absence of overrides are checked.

Only then does it create the separate digest-named release, execute the unchanged
actor's metadata source/reader gates, and use the existing Rust sealer for a new
staging package. After a second owner/unused/no-consumer check, it records the
pre-exchange evidence, atomically exchanges staging with the canonical package,
and retains the whole old package through a no-replace rename. Every original
child inode, metadata field and byte remains unchanged. Historical watcher references
to the old installation are resolved by the retained package and transition receipt;
the watcher receipt itself is never rewritten. The new seal's original staging path
and canonical relocation are recorded in `installed.json`.

The only systemd mutation is `daemon-reload`. The code never starts, stops or
restarts a unit. It then verifies exact inactive handlers and unchanged producer,
watcher and runtime evidence. There is no census, compiler or replay admission.
Closure can race the transition despite the shared lock: a failed pre/post gate
retains its evidence and is not an authorization for rollback or automatic retry.
Root must inspect that concrete state before choosing a changed next action.
