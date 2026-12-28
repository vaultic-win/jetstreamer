# AccountsDB maintenance during historical replay

The [E1000 proof build](proof/README.md) and [E1001 successor](successor.md)
use the same [synchronous maintenance pass](../src/rooted_maintenance.rs).
Other builds keep their existing asynchronous policy.

Attempt 6 stopped after applying slot 432005087 when the kernel killed the
producer at its 196 GiB limit. The previous policy could miss a root when
the exact boundary slot was skipped. It also deferred flushing to every
tenth root and could skip a busy maintenance pass. Retained account writes
are one plausible contributor to the memory growth. The kill does not
identify which allocations exhausted memory.

## Replay order

1. Freeze the actual parent, check the epoch transition and insert the child
   as usual. The parent and the current fork root determine whether a
   1,024-slot boundary has been crossed. A skipped boundary uses the first
   frozen parent beyond it. One pass covers all intervening empty intervals.
2. Root that exact parent under the BankForks write lock. Release the lock
   and keep the execution gate held. Force a cache flush through the root
   and require the AccountsDB flush watermark to cover it.
3. On crossing a 4,096-slot boundary, clean only through the slot before
   the root's own parent, then shrink candidate slots. This preserves both
   recent Banks' updates even across a gap. The parent slot survives
   `Bank::squash`, so the pass can release the ancestor chain before flushing.
4. Request the existing program-cache prune at the actual root if enabled.
   The same snapshot verification and transaction checks still apply.
   Maintenance errors stop replay. A panic is recorded and rethrown.

The E1000 bootstrap at 431981560 first reaches a root boundary at 431981568.
The E1001 bootstrap at 432431795 crosses the epoch at 432432000 before its
first boundary at 432432128. Epoch checks still apply at the original slots.
The child Bank computes its Clock before storage work begins. A slow pass
adds wall time to replay without advancing slots or resetting timeout budgets.

The proof builds ignore `JETSTREAMER_ROOT_INTERVAL`,
`JETSTREAMER_ACCOUNTS_MAINTENANCE` and
`JETSTREAMER_ACCOUNTS_MAINTENANCE_ROOT_STRIDE`. Cleaning every four
intervals limits how long obsolete records accumulate between passes while
avoiding a full clean on every flush. This bounds the slot cadence only.
Per-slot writes, peak memory, storage growth and pass duration still need
measurement during the approved replay. The synthetic Bank tests in
`rooted_maintenance::tests` check the schedule, storage calls and Clock
without certifying those resource limits.
