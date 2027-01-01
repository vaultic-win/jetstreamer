# E1008 replay

Use the [proof overlay](../proof/README.md) with the final selector
`--e1008`. This build adds the SIMD-0186 amendment for transactions
that pay fees after account loading fails. Its bootstrap is the E1007
checkpoint at 435441013.

The [Bank checks](boundary.rs) require the canonical LTDS request on
the frozen parent at 435455999. Agave processes it while opening slot
435456000. Both the stored activation and the SVM feature flag must
agree. The frozen terminal Bank at 435887999 must still have the 100M
block limit increase pending for the next epoch.

The [runtime overlay](runtime.patch) uses the SIMD-0186 account meter
through the point of failure. Before activation the reported byte count
comes from rollback accounts. After activation the reported count is
the measured size capped at the requested limit. A failed load still
reports the original error and rolls back the same accounts. The nonce
and fee rules remain unchanged.

The reference is `solana-svm` 4.1.0, crate SHA-256
`474f64c2cec0aaaa41df9619a4e703f5f246cdc4a3628ae86fa198ce368cb33c`,
in particular `src/account_loader.rs` and its conversion from
`LoadedTransactionDataSize` to `u32`. Link [the Bank tests](tests.rs)
to the test-profile runtime and its matching dependencies. They exercise
a missing program and two different size limits with a durable nonce,
before and after the boundary, with and without an activation request.
