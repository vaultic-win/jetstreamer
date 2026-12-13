# Original E264 numeric-shard disposition

Generation 2 keeps the prior compiler failure (receipt 43e50c24) and all four checked ledgers intact. It calls the retained evidence validator in the reproduction module and uses the same epoch 264 numeric account path as the Rust transaction. Each attempt still requires an independent review.

The exact original producer IID is `51bc42829c2a405aaee31939f6417dc9`. The accepted four-shard check `d10881d28943346264420bcc9f1d7672130abe63826e9264411d86617ba5a951` binds 270,247 leaves and 376,706,600,960 allocated leaf bytes. The checker build is `d89de8cc472b4b498e232334d69ce9eb1172195df868d4227ddf5fa58d7a81e3`. The predecessor V7 dry proof is `89a4ea7b1e6ee2aa153e06f87e96edc44b2d180e5de142eabaa0a3b05cdad866`. All three receipts are required. The separate V8 result is `7c0d76a7f1509a619938e841105ea9655e8bb1b7ee231941fd830f4231135ff9`. Each transaction handles one separately authorized original `accounts-state/0`, `1`, `2` or `3`. Successful retries have independent attempt slots and reconcile the existing durable journal.

## Qualification and admission

The following command plan belongs to the Foundation operator. Use a clean, integrated, published checkout and the current accepted routine and qualified native release. Example 5a69 release SHA-256 is `9fb8fd767d0a539dfdae700b62b121e7762bc5cf47bef1bd8f098da8c269e1bf`. This is an inert source handoff. Actual current controls, a fresh complete retained ledger, source publication, staging, native qualification, per-scope independent review and separate final authorization remain root-owned prerequisites. Read [the ledger/current-control contract](LEDGER-CONTRACT.md) before any operation.

The current adapter accepts the exact qualified 5a69 pair or the separately qualified E253 source pair through the preserved v2 reporting verifier. It requires an accepted routine v1018+ report; it does not claim that report already exists. Run both source test files before operator staging. The immutable V8 V3 modules are retained for historical proof only.

The independent source tests read only small immutable controls and source. The native selectors run inside the separate bounded build. They preserve all 24 checker tests, reexecute the six E230 transaction/sandbox tests and add two numeric-scope and rename-identity tests (32 selectors total).

```sh
Q="$PWD/tools/epoch264-failed-scratch"
K=/var/lib/jetstreamer/horizon264-114149276-original-shard-disposition-dec12-v2
OUT=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1
P=/home/ubuntu/.jetstreamer-private
C=/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json
CH=fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784
N="$CURRENT_QUALIFIED_NATIVE_RELEASE"
NH="$CURRENT_QUALIFIED_NATIVE_SHA256"
R="$CURRENT_ACCEPTED_ROUTINE_COMPLETION"
RH="$CURRENT_ACCEPTED_ROUTINE_SHA256"
sudo -n /usr/bin/python3 -IB "$Q/disposition/prepare.py" --stage "$P/epoch264-original-shard-disposition-stage-dec12-v2" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$C" "$CH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

Build and each subsequent shard attempt require a fresh fit on CPUs 18–19 plus siblings 82–83, 2 GiB RAM, zero swap, 512 MiB persistent budget, 240-second maximum runtime and 90-second reserve before the next reporting cut. This per-attempt limit allows a protected partial transaction. Previous successful dry/check runtimes were about 25 seconds. Per-shard parking and fsync duration is unmeasured. A failed admission or timed-out attempt preserves its own receipts. Refresh timing and owner evidence on a distinct eligible admission. No fixed performance estimate or archive credit follows from this source.

For the selected shard, renew the independently observed seven-category staging and compose `INPUTS IH` with the four genuine classifications, using the separately accepted V8 check-input fields; renew them against the selected current report and owner roster. The actual current owner roster and staging must match the new native fit. The replay owner independently supplies the exact disposition declaration at `OUT/review-DECISION_SHA.json` with immutable root-owned custody. It retains the original five owner/reproduction assertions, failed IID, actual boot, original run/work/target identities, scope, review time (<1,800 seconds), and three immutable evidence references. The additional fields bind this specific decision:

* `authorized_phase` is the exact `apply-N-NONCE` for this attempt. `scope_ledger_sha256` preserves the original V8 ledger digest.
* `qualified_binary_sha256` is the actual transaction executable SHA from this accepted build. `artifact_acceptance` is the path and digest of `K/control/build/accepted.json`.
* `checked_acceptance` is the full path and SHA-256 of the accepted four-shard check above. `checked_review_sha256` identifies the original check decision for this shard. `retirement_authorized_ledger_sha256` identifies its immutable checked ledger.
* `current_report`, `staged_launch_review`, `accepted_owner_roster` and `reproduction_review` bind the current actual report, the independently reviewed staging, its underlying owner census and the original accepted V7 dry proof.
* The owner decides `disposition_authorized` for this one scope. The native transaction requires it to be true, `check_only` false and `publication_authorized` false. No program here creates an owner declaration.

For each approved attempt choose a fresh 16-character lowercase hex nonce; retain every earlier attempt directory. Invoke finish only after the exact service exits. The native actor acquires both original lifecycle locks and holds them through the transaction.

```sh
PHASE="apply-$SHARD-$NONCE"
sudo -n /usr/bin/python3 -IB "$K/admit.py" "$PHASE" --release "$N" "$NH" --report "$R" "$RH" --compiler-release "$C" "$CH" \
  --review-inputs "$INPUTS" "$IH" --owner-decision "$OUT/review-$DECISION_SHA.json" "$DECISION_SHA"
sudo -n /usr/bin/python3 -IB "$K/finish.py" "$PHASE"
```

## Filesystem and recovery checks

Systemd uses a strict read-only filesystem, read-only home, limited loop-device read and no network. The only writable host paths are the phase output, checked metadata OUT and the exact selected shard; the inherited disposable private tmpfs remains inside the unit's memory envelope. The transaction adds DAC override to the accepted read/search and ptrace capabilities for authorized mutation of UID-1000-owned leaves. It never requests mount administrator capability.

Separate systemd writable binds are distinct mounts even on the same ext4 device. Renaming from a shard into OUT can return EXDEV. The root-owned 0700 parking directory therefore resides inside the authorized numeric shard, on the same mount as its leaves. Its directory inode, device, original parent and ledger are pinned in OUT. The empty private parking directory and root transaction receipts remain available after completion. The generation root, sibling shards, unpacked state and retained inputs receive no writes.

Before any transaction write the native code verifies the transient unit, current IID, main parent PID, cgroup, private mount namespace, exact writable paths, readonly parent and the single canonical same-device ext4 bind. Only the final basename may cross this verified mount; every ancestor and every parked/leaf lookup continues to use no-symlink descriptor resolution. The live scanner authenticates the writer's namespace members and unchanged mount graph before allowing the one exact bind. It retains the independently qualified V7 treatment of kernel threads, owner identities, maps, FDs, alias roots, loops, locks and staged definitions. The transient unit fragment is hash-bound to launch and rechecked. Unexpected topology, actors, trigger, descriptor or separate alias stop the attempt.

The program verifies the actual four check receipts, checked ledger identities, the selected ledger bytes and the 26,961,723,602-byte retained reproduction set. It requires stable original identities and fresh independent owner review, runs the full scanner before parking and again after parking before unlink. New transactions require exact original reclassification. A durable start precedes private parking creation. Reconciliation checks all original and parked names, identities, batch order and receipts. Missing members require a prior verified parked batch and fsynced unlink intent. Duplicate membership and uncertain inode lineage stop before continuation.

The v2 no-clobber moves, verified inode semantics, exact 1,024-entry batches, fsync ordering and unlink-intent recovery are retained. The final check proves all batch done receipts and an empty canonical private parking directory. Accounting distinguishes allocated leaf bytes present and subsequently unlinked by this invocation, the canonical cumulative shard total and observed filesystem available bytes before/after. Deduplicate the shard total by original IID, scope and ledger SHA. No replay, verification or publication status follows from this transaction.
