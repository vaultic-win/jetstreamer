# E264 corrected membership and verifier controls

This package preserves the original E264 profile, runtime, worker, guard,
collector, failed-peer incident evidence and every earlier source generation.
The native and fleet build must use the actor-v4 private generation:

- Base: `26575f05128e3ef4df687677256a372072ca12c0`
- Private: `9b8cb171edcbdacb66ece9ee041805ba7198d6fd`
- Restored: `9d98a12c8c8f265944308b18154538ae3c030e5b`
- Actor: `4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd`

The private source changes three compiled inputs: the four missed memberships
in two Rust files and the verifier's gate/dispatch source binding. All 18
private aliases and the original 17 aliases are checked. The corrected actor
uses its canonical private compiled source identity and its separately retained
`verify_private_membership_v4.py` alias at both operator revision and current
tip. Before executing the local source gate, it requires the controls plan and
both gate files to be immutable root-owned regular files with one link.

Native and fleet require actual `membership-controls-dec13-v3` acceptances and
drains. Native has 238 exact tests, fleet 75, and the native registry has 199.
The original accepted collector and all its 381 exact tests remain unchanged.
The actual v2 pair is retained explicitly as superseded metadata; it proved the
four Rust memberships but still compiled the original incompatible verifier.
No success, admission, or publication is inferred from these source tests.

The corrected gate API is
`verify(role, body, operator_revision, tip, prior_plan_ref=None)`. Qualification
before the new plan exists supplies the exact original plan reference. Runtime
validation binds the body to the corrected plan. `controls(reference, read,
ref)` rechecks the entire source overlay, original plan, all actual builds and
drains, native registry, new operator files and unchanged collector.

## Parent-owned sequence

None of these operations were performed by the source agent. All actual
qualification, source publication, admission, file sealing and services remain
with the parent. In the vectors below, `REV` is the published operator commit,
`P` is this package in the published checkout, and both stage directories must
be new and absent.

1. Publish the restored generation plus this package and the sibling
   `epoch264_114156709_membership_compilers_v3` package. Follow its exact
   `operators.py review/prepare`, `qualify.py seal` and `qualify.py native fleet`
   commands. Preserve the original and superseded v2 compiler kits.
2. Prepare and seal the new operator kit:

   ```sh
   sudo -n /usr/bin/python3 -IB "$P/prepare.py" --revision "$REV" --stage /ABSENT/OPERATOR_STAGE
   ```

   Pass its returned deployment plan and SHA-256 to the existing Rust sealer,
   self SHA-256 `2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853`.
   Destination:
   `/var/lib/jetstreamer/horizon264-114156709-membership-incident-recovery-dec13-v2`.
   No original sealed file is replaced.
3. Bind the actual corrected controls and original collector:

   ```sh
   sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114156709-membership-incident-recovery-dec13-v2/finish.py controls --prior-plan-sha 87693284b7e4fbcf57bdf61c7ef0f03b025af0891eed55acb78edaae78e3905e --revision "$REV"
   ```

   Record the returned corrected controls-plan digest as `PLAN`. The complete
   plan is validated before its immutable publication. This command never
   admits a producer.
4. Prepare the release and unused verifier package:

   ```sh
   sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114156709-membership-incident-recovery-dec13-v2/finish.py finish --plan-sha "$PLAN" --revision "$REV" --verification-stage /ABSENT/VERIFIER_STAGE
   ```

   The verifier uses the original still-unused directory and unit names, the
   genuinely compiled actor-v4 bytes and the corrected gate. The unit renderer,
   verification limits and replay lifecycle stay unchanged. Its scope records
   the public actor alias. This returns the exact bounded production launch
   vector, but does not execute it.
5. The parent may execute that returned vector after a fresh full fit. Failed
   212/227/229/231/253 owners remain immutable incident history. Their original
   and replacement invocations, guards and dispatchers must stay absent. The
   accepted report must be post-incident and carry no stopped active claims.
   The exact predecessor closure, full/strict proof, Bank witness, namespace,
   EOF qualification, input binding and output custody requirements remain.

## Offline evidence

Run `test_source.py` and `test_gate.py` with access only to the named small
original acceptance files. The inherited incident test is
`../epoch264_114156709_production/incident_recovery/test_source.py` and reads
only the exact incident/guard JSON. Five source tests, eight gate/metadata
checks and six incident tests pass. Synthetic corrected acceptances exist only
in test memory and are never written as receipts. Rust tests and operational
qualification are exclusively the parent's responsibility.
