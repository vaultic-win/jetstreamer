# Original E230 numeric-shard disposition

The exact original producer IID is `1d77cf51874f4131bfee8d78491abc84`. The accepted four-shard check `f8ef17efd043220c18ac29314dd359744e3e9bcef71b70aef00a4ef1f620f43a` binds 423,253 leaves and 198,044,381,184 allocated leaf bytes. The checker build is `87282b9a55863a3d9479f0d8a8a918a97994b64302611b8f3abd41a7ba774a11`. The predecessor v3 dry proof is `9ebbce71bcd75164e9e73b56ac196cb178ea830e505b9afe2e368299a2753761`. All three receipts are required. Each transaction handles one separately authorized original `accounts-state/0`, `1`, `2` or `3`. Successful retries have independent attempt slots and reconcile the existing durable journal.

## Qualification and admission

The following command plan belongs to the Foundation operator. Use a clean, integrated, published checkout and the current accepted routine and qualified native release. Example baseline release SHA-256 is `3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab`. The independent source tests read only small immutable controls and source. The native selectors run inside the separate bounded build. They preserve the 19 checker tests, reexecute four v2 transaction/recovery tests and add two selectors for sandbox mount substitution and durable, private staging membership.

```sh
Q="$PWD/tools/epoch230-failed-scratch"
K=/var/lib/jetstreamer/horizon230-99689371-original-shard-disposition-dec12-v1
OUT=/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-dec12-v1
P=/home/ubuntu/.jetstreamer-private
N="$CURRENT_QUALIFIED_NATIVE_RELEASE"
NH="$CURRENT_QUALIFIED_NATIVE_SHA256"
R="$CURRENT_ACCEPTED_ROUTINE_COMPLETION"
RH="$CURRENT_ACCEPTED_ROUTINE_SHA256"
sudo -n /usr/bin/python3 -IB "$Q/disposition/prepare.py" --stage "$P/epoch230-original-shard-disposition-stage-dec12-v1" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build --release "$N" "$NH" --report "$R" "$RH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

Build and each subsequent shard attempt require a fresh fit on CPUs 32–33 plus siblings 96–97, 2 GiB RAM, zero swap, 512 MiB persistent budget, 240-second maximum runtime and 90-second reserve before the next reporting cut. This per-attempt limit allows a protected partial transaction. Previous successful dry/check runtimes were about 25 seconds. Per-shard parking and fsync duration is unmeasured. A failed admission or timed-out attempt preserves its own receipts. Refresh timing and owner evidence on a distinct eligible admission. No fixed performance estimate or archive credit follows from this source.

For the selected shard, renew the independently observed seven-category staging and compose `INPUTS IH` with the four genuine classifications, using the commands and field definitions in [the check runbook](../check/README.md). The actual current owner roster and staging must match the new native fit. The replay owner independently supplies the exact disposition declaration at `OUT/review-DECISION_SHA.json` with immutable root-owned custody. It retains the original five owner/reproduction assertions, failed IID, actual boot, original run/work/target identities, scope, review time (<1,800 seconds), and three immutable evidence references. The additional fields bind this specific decision:

* `qualified_binary_sha256` is the actual transaction executable SHA from this accepted build. `artifact_acceptance` is the path and digest of `K/control/build/accepted.json`.
* `checked_acceptance` is the full path and SHA-256 of the accepted four-shard check above. `checked_review_sha256` identifies the original check decision for this shard. `retirement_authorized_ledger_sha256` identifies its immutable checked ledger.
* `current_report`, `staged_launch_review`, `accepted_owner_roster` and `reproduction_review` bind the current actual report, the independently reviewed staging, its underlying owner census and the original accepted v3 dry proof.
* The owner decides `disposition_authorized` for this one scope. The native transaction requires it to be true, `check_only` false and `publication_authorized` false. No program here creates an owner declaration.

For each approved attempt choose a fresh 16-character lowercase hex nonce; retain every earlier attempt directory. Invoke finish only after the exact service exits. The native actor acquires both original lifecycle locks and holds them through the transaction.

```sh
PHASE="apply-$SHARD-$NONCE"
sudo -n /usr/bin/python3 -IB "$K/admit.py" "$PHASE" --release "$N" "$NH" --report "$R" "$RH" \
  --review-inputs "$INPUTS" "$IH" --owner-decision "$OUT/review-$DECISION_SHA.json" "$DECISION_SHA"
sudo -n /usr/bin/python3 -IB "$K/finish.py" "$PHASE"
```

## Filesystem and recovery checks

Systemd uses a strict read-only filesystem, read-only home, limited loop-device read and no network. The only writable host paths are the phase output, checked metadata OUT and the exact selected shard; the inherited disposable private tmpfs remains inside the unit's memory envelope. The transaction adds DAC override to the accepted read/search and ptrace capabilities for authorized mutation of UID-1000-owned leaves. It never requests mount administrator capability.

Separate systemd writable binds are distinct mounts even on the same ext4 device. Renaming from a shard into OUT can return EXDEV. The root-owned 0700 parking directory therefore resides inside the authorized numeric shard, on the same mount as its leaves. Its directory inode, device, original parent and ledger are pinned in OUT. The empty private parking directory and root transaction receipts remain available after completion. The generation root, sibling shards, unpacked state and retained inputs receive no writes.

Before any transaction write the native code verifies the transient unit, current IID, main parent PID, cgroup, private mount namespace, exact writable paths, readonly parent and the single canonical same-device ext4 bind. Only the final basename may cross this verified mount; every ancestor and every parked/leaf lookup continues to use no-symlink descriptor resolution. The live scanner authenticates the writer's namespace members and unchanged mount graph before allowing the one exact bind. It retains the independently qualified v3 treatment of kernel threads, owner identities, maps, FDs, alias roots, loops, locks and staged definitions. The transient unit fragment is hash-bound to launch and rechecked. Unexpected topology, actors, trigger, descriptor or separate alias stop the attempt.

The program verifies the actual four check receipts, checked ledger identities, the selected ledger bytes and the 20,859,659,246-byte retained reproduction set. It requires stable original identities and fresh independent owner review, runs the full scanner before parking and again after parking before unlink. New transactions require exact original reclassification. A durable start precedes private parking creation. Reconciliation checks all original and parked names, identities, batch order and receipts. Missing members require a prior verified parked batch and fsynced unlink intent. Duplicate membership and uncertain inode lineage stop before continuation.

The v2 no-clobber moves, verified inode semantics, exact 1,024-entry batches, fsync ordering and unlink-intent recovery are retained. The final check proves all batch done receipts and an empty canonical private parking directory. Accounting distinguishes allocated leaf bytes present and subsequently unlinked by this invocation, the canonical cumulative shard total and observed filesystem available bytes before/after. Deduplicate the shard total by original IID, scope and ledger SHA. No replay, verification or publication status follows from this transaction.
