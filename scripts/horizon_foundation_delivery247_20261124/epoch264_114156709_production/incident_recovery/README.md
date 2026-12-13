# E264 recovery after the 2026-12-13 06:30:16 service restart

This additive operator package binds the exact incident receipt `1cc08ae9...`
and guard drain `63c6c51c...`. It replaces only the old peer requirement in the
unused E264 launcher: successful peer verification or an unused dispatcher is
no longer the factual state after the three failed dispatch invocations.
Every affected service and guard must instead be physically absent, while the
original registrations and both original/replacement invocation histories stay
in custody. The incident grants no completion, verification or disk-reclamation
credit.

All original E264 source files and compiled inputs remain unchanged. The new
launcher preserves every original function except `standing` and `match_live`:
source checking additionally binds these new operator files; the old peer policy
is replaced by the exact failed-peer policy; live fit additionally requires an
accepted post-incident observation with the stopped 227/229/231/253 claims
removed. The original profile, runtime directories, bounded startup, guards,
read-only input bindings, predecessor full/strict proof, collector, verifier,
worker scope and production units remain fixed. This is the first attempt of
the already-unused E264 generation, never a retry of an incident invocation.

The original collector/fleet compiler admissions already permit no E253 owner,
no E231 registration and no E227 controller. Reuse those exact sealed compiler
kits after a fresh post-incident report. Do not erase or reuse any attempted
compiler kit. E264 native acceptance remains genuine. Existing
`finish_controls.py controls` still constructs the unchanged independent
controls plan once all three genuine acceptances and drains exist.

## Root-only sequence

The source agent executed none of these commands. Let `REV` be the published
commit containing this additive package, `P` its repository path, and `PLAN`
the digest of the unchanged runtime `controls-plan.json`.

1. Publish `REV` under the existing source workflow. Finish the original E264
   collector/fleet qualification and ordinary controls-plan command. A fresh
   accepted report after the exact incident is required; an unmodified v1034
   report is deliberately insufficient. The reporter must remove failed owners
   as inactive history without claiming successful closure.
2. Prepare a new absent private source stage:

   ```sh
   sudo -n /usr/bin/python3 -IB "$P/prepare.py" --revision "$REV" --stage /ABSENT/STAGE
   ```

   Run the exact existing Rust deployment sealer with the returned plan path
   and digest and self SHA-256
   `2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853`.
   The destination is exclusively
   `/var/lib/jetstreamer/horizon264-114156709-incident-recovery-dec13-v1`.
3. Finish the new release and install the still-unused original E264 verifier:

   ```sh
   sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon264-114156709-incident-recovery-dec13-v1/finish.py --plan-sha "$PLAN" --revision "$REV" --verification-stage /ABSENT/VERIFIER_STAGE
   ```

   This writes an additive handoff in the recovery kit and returns the exact
   bounded launch command. It does not start production. The original sealer
   and verifier installation checks remain mandatory.
4. Execute that returned command only under the parent's live timing. Both
   sides of the existing full live fit recheck the incident absence and current
   accepted post-cut reporting. Existing runtime admission, output, units or
   verifier state prevent a second attempt. No old failed unit is reset or
   restarted.

Run `test_source.py` only with access to the two exact small saved incident
metadata files. It does no host/service/log/payload reads. Six offline tests
include the actual incident, 50+ altered exit/guard/timer cases, rejection of
pre-cut reports and active failed epochs, and AST equality of all unchanged
launcher functions. These tests are source evidence, not a native build or
production admission. The parent owns inventory/status correction, publication,
all live observations, resource fit, sealing and launch.
