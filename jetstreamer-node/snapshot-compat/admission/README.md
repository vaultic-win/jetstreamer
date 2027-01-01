# Validator admission in E1006 and E1007

The E1006 producer restores the E1005 terminal Bank at slot 434589727.
Verify its snapshot generation, size and accounts hash using the
[coordinator checks](../../../generation-supervisor/TIP-replay.md#qualify-the-e1006-producer).

The [boundary checks](boundary.rs) require SIMD-0337 active since
434160000. The validator admission ticket request may be absent or
pending at restore. On the frozen parent at 434591999 the request must
be pending. Check the stored activation at 434592000. Alpenglow must
remain inactive.

The [Bank patch](runtime.patch) applies SIMD-0357 to the vote accounts
used to compute both points and payouts for the preceding epoch. It also
filters the new leader schedule snapshot. The live vote cache and the
existing schedule keep their members.

A vote account needs nonzero effective stake, a BLS key and at least
the Bank's rent-exempt minimum balance for a V4 account. Keep up to
2,000 eligible accounts by stake. When there are more, require strictly
more stake than the account ranked 2,001. A tie across that cutoff can
leave fewer than 2,000 accounts.

## Reproduce the tests

Use the [commission build and test instructions](../commission/README.md#reproduce-the-tests)
from a clean checkout with the same compiler, libraries and private
lockfile. Clear all six `JETSTREAMER_ROOTED_E1001` through
`JETSTREAMER_ROOTED_E1006` variables. Select only `--e1006` in place
of `--e1003`. Include `--test snapshot_archive_fields` in the first
Cargo test run that produces `after.log`. Retain the separate node run.

Keep the three earlier link commands and add this one to the same Python
script using the same test-profile Bank.

```python
link("after", "admission/tests.rs", "admission-tests", bank, test=True)
```

Run the [three admission tests](tests.rs) with the same stack limit.
The rent fixture doubles the legacy lamports-per-byte-year field.
If the linker script uses `-D warnings`, pass `--force-warn deprecated`
for this test binary so the 3.x deprecation remains visible.
Keep the full output for the coordinator's `admission_transcript`.

```bash
RUST_MIN_STACK=67108864 "$BUILD/admission-tests" --test-threads=1 > "$BUILD/admission.log"
```

The fixtures exercise a pending request, reward exclusion, continued
access to live vote accounts, rent, zero stake and a tie across the
cutoff. Replay must still verify the actual snapshot and Bank roots.

## Verify the E1007 boundary

Use the same five test suites with `--e1007` and clear
`JETSTREAMER_ROOTED_E1007` alongside the earlier selectors. The E1007
producer uses the same Agave patches as E1006. At the snapshot at
434990666, the frozen parent at 435023999 and the first Bank at
435024000, [verify the earlier activations](retained.rs). Neither the
shred feature nor validator admission may activate again.

The final transaction can still change the LTDS feature account. After
slot 435455999 freezes, verify the pending request for 435456000 before
closing the archive. The next epoch needs its own runtime and proof.
