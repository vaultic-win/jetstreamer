# Explicit symbolic-HEAD custody recovery for the completed epoch231 parent

The v3 parent compiler succeeded at revision `65f91139ce849329d3c931431378c6dd073f5289`, invocation `bb23c056115c44d1be0167e4d3db6aa5`. Its original independent validator rejected a raw symbolic HEAD because the inherited predicate required detached HEAD. This recovery preserves the successful checkout and every original build/control artifact.

The replacement validator is a separate package at `/var/lib/jetstreamer/horizon231-99941839-symbolic-head-custody-dec11-v1`. A hash-bound recovery plan identifies the original sealed roster, original validator/helper, preserved failure, actual build and separately qualified replacement validator/helper. It pins the exact branch, loose ref, Git common directory, worktree backpointer, raw HEAD and index, including hashes and device/inode/size/mtime/ctime identities. Unbound symbolic HEAD remains rejected; detached callers retain the original predicate.

The original two Cargo streams, all artifact hashes, twelve exact direct test receipts, source/watch coverage, cached protocol alias checks, worker binding, filesystem/no-consumer checks and actual PID1/drain checks remain. The replacement exclusively creates the canonical v3 `verified-drain.json` only after complete independent validation. It retains the v2 receipt schema and adds explicit `validator_recovery` and `native_symbolic_head_custody` provenance. Compilation is not repeated.

`prepare.py ABSOLUTE_NEW_STAGE` performs only bounded metadata reads and emits immutable staged files, a Rust-sealer deployment proposal and exact commands. It does not deploy, scan artifacts, run the validator, admit resources or publish source. The controlling root must publish/verify source, review and execute the seal, and schedule the complete independent artifact validation separately. Original controls and failure evidence are never overwritten.

Metadata checks:

```
sudo -n python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch231_retained99941839_symbolic_custody/test_symbolic_head.py
sudo -n python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch231_retained99941839_symbolic_custody/test_recovery_plan.py
```

The first suite uses disposable synthetic worktrees and the production predicates, including retained-protocol forwarding. The second uses synthetic plan metadata and the production binding predicates. Neither runs the artifact validator. The inherited twelve `epoch231_retained99941839_parent/test_source_watches.py` checks also pass with their `W` binding replaced by this helper, reading only retained source/Git metadata.

Downstream: the current epoch231 namespace accepts the unchanged canonical path/schema and explicit actual receipt digest; it does not independently inspect recovery provenance. The epoch212 parent cache donor contract pins the original verifier and must receive a narrow new immutable contract that explicitly recognizes the new plan, original and replacement refs, flags and symbolic custody. Preserve its exact verifier equality and every existing donor gate. This source change does not authorize cache capture, namespace qualification or replay.
