# Epoch 212 retained parent artifact requalification

Original compiler invocation `7454fd9d61914f82916931ab73ea1189` remains failed.
Its release/test Cargo passes completed, but its wrapper discarded the final
route-probe output before asserting. The parent correctly refused `/tmp` as a
writable run-root parent. Root's separate diagnostic `f316b8b9` demonstrated the
original candidate-only markers under `/tmp/epoch212-probe-private/run`, with a
0700 private parent and the same parent artifact `50b73ad8`.

This separate package never executes Cargo or rustc. A fresh full fit admits one
new qualifier IID on CPUs30–31, 4GiB RAM/no swap, 64MiB private tmpfs within RAM,
128MiB incremental output/log evidence, and 120 seconds maximum. The existing
12GiB image is mounted read-only; it has no incremental growth reservation.
Both CPU siblings94–95 remain excluded. Root retains the exclusive image slot
through a further180-second independent readback and physical drain. This is a
proposal requiring root admission, not a reservation or duration guarantee.

The qualifier authenticates both existing Cargo streams against their immutable
manifest rows and exact parent/harness hashes. It reruns all four native tests
and all four CLI probes with no candidate-runtime override. It saves every
stdout/stderr/exit/timeout transcript before checking it. The historical worker,
Cargo and rustc are inaccessible in the sandbox. Only after all checks does it
copy the parent to the new output path. Original controls, failure, log and
partial output retain their identities and hashes; the original unit is never
reset or restarted. The 1171 registry archives and every declared release/test
Cargo artifact, hashed alias turnover, source/watch bindings and image identity
are independently rechecked after the qualifier's genuine PID1 success.

The final receipt has the distinct schema
`foundation-212-91642648-parent-artifact-requalified-drain-v1`. It records separate
`original_compilation_invocation` and `qualification_invocation`, keeps the old
compiler result `exit-code`, and explicitly denies an original compiler-success
claim, Cargo rerun, replay admission and publication. Consumers must recognize
this recovery schema deliberately; never rename it to the old verified-drain
or invent an original build.json. Cold Bank, kernel namespace, replay, full PoH
and strict overlap remain separate future gates.

After publication root seals metadata (no image access in this command):

```
sudo -n /usr/bin/python3 -IB PATH/prepare.py --native-release NATIVE_PATH NATIVE_SHA --report-completion ACTUAL_V930_COMPLETION ACTUAL_SHA
```

Then, after reporting and under exclusive root timing:

```
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon212-91642648-parent-requalification-dec11-v1/controls/launch.py run
```

After the new qualifier genuinely succeeds and drains:

```
sudo -n systemd-run --scope --quiet --unit=qa-foundation-212-91642648-parent-independent-verifier-dec11-v1.scope --property=AllowedCPUs=30-31 --property=MemoryMax=4G --property=MemorySwapMax=0 -- /usr/bin/python3 -IB /var/lib/jetstreamer/horizon212-91642648-parent-requalification-dec11-v1/controls/verify-drain.py
```

The independent finisher requires its4GiB/no-swap scope, a180-second alarm and CPU30–31 affinity; root keeps
its admitted4GiB/exclusive-image envelope until it returns. It opens only the
closed image, with read-only debugfs/fsck calls inherited from the reviewed
verifier. No previous image timestamps or success state are synthesized.
`test_requalification.py` uses retained small metadata and synthetic subprocess
results only; it never accesses the image or runs a retained executable.

The second recovery generation distinguishes systemd’s empty mode-000 executable mask from original worker bytes. It requires an empty immutable placeholder and actual kernel EACCES before any retained parent test; the independent verifier rechecks this receipt. The failed first recovery remains immutable.
