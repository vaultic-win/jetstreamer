# E264 successor 114156709 namespace qualification

This additive operator prepares two independent, sequential fixtures for the next
private E264 replay. It grants no replay, verification, publication or retirement
authority. It does not change the historical 484 GiB deployment.

The genuine static source build is `8a79812a`, proposal `84b00689`, drain
`8669be89`, compiled source `51c65cfb`, and artifact `eea89cf4`, published under
`866214bb4`. The actual source-close acceptance and candidate remain mandatory
inputs. No namespace success is inferred from the donor fixture or synthetic tests.
The exact closure manifest `18a5c443` binds independent full PoH, strict overlap,
actual PID1 closure, physical drain and the preserved late guard event.

The proposed production assignment is CPUs 28–33, guard 34 and terminal 35;
688 GiB tree, 10 GiB sampling and 128 MiB metadata (698.125 GiB total candidate
disk); 176 GiB producer, 1 GiB guard, 2 GiB terminal and 512 MiB startup
(179.5 GiB lifecycle maximum). This is a proposal, never a reservation or fit.
Seven existing held inputs are reused, with no extra payload copy and no retirement
credit. The predecessor archive and manifest remain in custody for strict overlap.
Historical 484 GiB remains unchanged. The 16 GiB successor archive component is
inside the new tree, not an additional reservation.

Each fixture uses CPU 28 plus guard 34, 2 GiB producer plus 1 GiB guard,
144 MiB combined disk, no swap, a 90 second execution limit and 90 second report
headroom. It retains the accepted donor kernel remount, privilege drop and guard
proof behavior. Workerless runs the actual parent only until the expected kernel
EACCES at the noexec worker mount. EOF requires that exact workerless drain and
starts the bounded, hash-checked worker copy with zero protocol frames. No snapshot
restore or replay is requested by either fixture. The controlled copy is at most
8 MiB for at most 5 seconds. All seven held sources remain readonly/noexec.

## Root-owned preparation sequence

The parent operator must first publish this package to `account-updates`, verify
remote containment, finish the genuine bounded native source-close phase, and select
a current accepted report. Supply the actual acceptance and candidate SHA-256s below;
placeholder values are deliberately not defaults. Fresh report/census admission
preserves the original V4 controls and the exact E231 producer release `42bcb6e3`.
No `unused()` or old producer-release reconstruction is invoked.

Set shell variables to the exact reviewed values. `namespace_revision` must be the
published commit containing these bytes, and `namespace_package` must point to this
package in that checkout. `accepted_report` and `accepted_report_sha` name the latest
accepted report. `source_close_sha` and `source_candidate_sha` identify the actual
native outputs. `registration231_sha` is the current enrolled registration when
E231 is active. Omit both registration arguments if the current accepted/native
roster has no E231 producer; a verifier is reconciled separately. If E253 closes
after that report, add `--completion253 EXACT_COMPLETION_SHA` to each preparation.

```sh
sudo -n /usr/bin/python3 -IB "$namespace_package/prepare.py" review \
  --phase workerless --revision "$namespace_revision" \
  --acceptance /var/lib/jetstreamer/horizon264-114156709-retained-v3-source-close-dec13-v1/accepted-build.json "$source_close_sha" \
  --candidate /var/lib/jetstreamer/horizon264-114156709-retained-v3-source-close-dec13-v1/output/source-candidate.json "$source_candidate_sha" \
  --report "$accepted_report" "$accepted_report_sha" \
  --registration231 /var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec12-v1/cadence-registration.json "$registration231_sha" \
  --stage "$namespace_stage"
```

Review performs source/receipt validation and generates bytes in memory only. Repeat
the exact vector with `prepare` in place of `review` to create a fresh, private stage.
The stage must not already exist. Seal and run the root-owned fixture:

```sh
sudo -n /usr/bin/python3 -IB "$namespace_stage/seal.py"
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114156709-retained-workerless-dec13-v1/fixture.py qualify
```

Keep its immutable verified-drain SHA. Repeat the preparation vector with `--phase
eof`, a different fresh `--stage`, and `--negative "$workerless_drain_sha"`. The EOF
preparation requires the actual source-close binding used by the workerless fixture.
Seal the EOF stage, then:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114156709-retained-worker-eof-dec13-v1/fixture.py qualify "$workerless_drain_sha"
```

Admission checks the immutable seal, every operator source file against its exact
published blob, deterministic helper transforms against pinned donor sources,
all seven exact held inode identities, the native source-close chain, full roster,
all guards, held RAM, protected 226 state and report deadline. The original native
census runs before the shared cycle lock, as in the accepted donor; the complete
fit is revalidated under that lock and requires a census less than 90 seconds old.
The lock spans the admitted short fixture and actual drain. Active dispatchers
serialize admission until they drain; genuine E212/E266 verification owners remain
charged. No assumed E253 completion removes the current uploader from the fit.

A repaired reporting fleet may be recorded separately while the original V4
control receipts remain. If the accepted report changes those control receipt
identities, this package refuses it and needs an explicit qualified transition.
No arbitrary future build or fleet receipt is accepted.

Actual production still needs the new scoped namespace/EOF receipts, independently
sealed production/guard/terminal and verification consumers, a fresh full overlap
fit and parent-owned admission. Eligible old scratch retirement requires its own
actual no-consumer/physical proof; this package performs no cleanup.

## Offline validation

```sh
sudo -n /usr/bin/python3 -IB "$namespace_package/test_namespace.py"
```

The tests read named immutable source/receipt metadata only. Future source-close
fixtures are clearly synthetic and isolated copies of real static metadata. They
exercise generation, exact checkpoint/input joins, seal/operator mismatches, source
publication failures, strict no-translation boundaries, noexec/zero-frame settings
and the unchanged V4 fitter apart from the new small fixture envelope. No subprocess
is run by generation tests and no kit, service, payload or reservation is created.
