# Epoch 212 helper retry v2

Root's source fix aa6f25849824a51c5d3b2dee42199feba3d3b27b adds only
`#![recursion_limit = "256"]` to the new helper. The failed v1 compiler and every
receipt remain untouched. No parent or worker rebuild is required.

This generation uses canonical horizon212-91656907-runtime-build-dec11-v2 and the
actual accepted231 native v4 release bb76c85f / artifact8881158f. The published v2
admitter directly pins that donor; no generated donor adapter is needed.
`prepare.py ABSOLUTE_FRESH_STAGE` prepares metadata only. It verifies the one-line
source delta, exact sourcepacket, original compiler vectors/features/dependencies,
10normal+2explicitignored tests and Bank-aware live() AST before writing a new plan.
Root publishes this source, seals the kit, creates its output directory and admits
admit.py under a fresh fit. Root verifies actual PID1 success/drain with verify-drain.py.
The source tree at aa6f and this operator checkout must stay frozen during qualification.

Proposed CPU30–31/siblings94–95,1GiBnoswap,128MiBpersistent,120s remains unreserved.
The compiler executes the same two offline rustc commands and all twelve tests.
Private receipt paths/ownership are exercised by the two real tests. Runtime sealing,
actual namespace40+guard44/3GiB/144MiB/90s and production controls remain separate.
The source recursion attribute changes compile expansion allowance only; no runtime
rule, required receipt, test selector, dependency, compiler flag or resource gate changes.
