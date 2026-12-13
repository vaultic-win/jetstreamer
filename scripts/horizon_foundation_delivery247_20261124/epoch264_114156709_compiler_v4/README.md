# E264 source compiler under the preserved E231 V4 census

This prepares two separate bounded source-only qualifications. It does not
launch replay, replace a dispatcher, transfer a bootstrap or retire anything.
`prepare` validates the source/index and leaves closure gates false. A later
`close` validates genuine full PoH, strict overlap, PID1 and physical closure
before producing a replay source candidate. Rust performs those validations;
Python only joins qualification receipts and orchestrates admitted commands.

The original E264 source had an unexecuted V1 terminal-schema literal in its
late closure check. This revision requires the real V3 schema and adds a V1
rejection inside the existing pure test. Source SHA-256:
`51c65cfb962ef2324ef0b32b196a379fa20d63bdb48e34b814a0e51ce7c5d6f9`.
The eleven Rust tests have not been compiled or run by this source task.

The accepted report must be V1028 or later, descend from V1027, and retain the
exact V4 native/collector/fleet cohort 1ee01be8 / 1915ce4e / 649e384b and native
release f6c93bf1. Producer-only width repair from 772209a18 does not replace
that census. Dispatcher release 7d9332d2 and existing verifier workers remain.
The authentic V1028 completion 7380e6cd passes the offline receipt joins.
The source requires published V2 operator commit 69a30672 and the genuine
already-issued producer release 42bcb6e3. Its pure width parser e36c283b checks
the corrected pair and preserved V4 collector/scope/installations. Build receipt
chains, PID1 and physical drains remain required. Operational `controls.py`,
`after_trigger.py` and `unused()` are never executed here, so autonomously
triggered 212/264/266 verification remains valid historical evidence. Fresh V4
native census and full owner reconciliation decide live fit. The known exact
E231 registration 7936ac98 may be supplied after the V1028 observation.

E231 has two explicit modes:

- `--absent231` requires exact pre-admission failure 674a36c9, original V4
  qualified handoff, no new registration/admission and no producer/guard/watcher
  units at actual admission.
- `--registration231 PATH SHA` requires the genuine new registration,
  original V4 dispatch release and separate corrected producer release in both
  admission and registration. The root verifies the sealed width controls and
  exact live IID. A later registration may follow the accepted observation;
  the fresh V4 census must contain that same owner. Report-enrolled identities
  must also agree with the accepted report. The original and both width startup controllers must drain.

All existing owners and guards are retained by the original complete fitter
e38a73d5 and unchanged controller projector 2755ff6a. There is no owner removal
or stale capacity reuse. Compilation is 1 GiB/no swap, 128 MiB persistent,
120 seconds and two root-selected physical CPUs; close uses 512 MiB with the
same bounded persistent/runtime envelope. Private /tmp is inside cgroup RAM.

Future root commands (not run by this source task):

1. Publish this source and operator revision. Select an actual fresh report,
   E231 mode and disjoint CPU pair.
2. Run `sudo -n /usr/bin/python3 -IB PACKAGE/prepare.py review --mode compile
   --report REPORT_PATH REPORT_SHA --dispatch-release RELEASE_PATH RELEASE_SHA
   --native-release NATIVE_RELEASE_PATH NATIVE_RELEASE_SHA --absent231
   --source-tree PUBLISHED_CHECKOUT --published-revision PUBLISHED_REVISION
   --cpus CPU_A CPU_B --stage NEW_STAGE` (one shell line).
   Substitute the real `--registration231 PATH SHA` when it exists.
3. Repeat with action `prepare`, inspect `prepared.json`, then run its generated
   `NEW_STAGE/seal.py`. It only seals the kit; it launches no service.
4. Run `sudo -n /usr/bin/python3 -IB
   /var/lib/jetstreamer/horizon264-114156709-retained-v3-source-build-dec13-v2/qualify.py
   --deployment-plan-sha ACTUAL_PLAN_SHA`. It obtains a fresh census, locks the
   admission, rechecks source and all owners, and launches one bounded actor.
5. After genuine E264 strict/full/drain and parent physical closure, prepare
   again with `--mode close --compiler-acceptance ACTUAL_ACCEPTANCE_PATH SHA
   --closure-references ACTUAL_CLOSURE_MANIFEST_PATH SHA`, a new stage, the latest
   report and E231 mode. Seal then qualify the separate
   `horizon264-114156709-retained-v3-source-close-dec13-v1` kit.

The closure manifest format is documented in the sibling
`epoch264_114156709_retained_v3/README.md`. The actual terminal70327626,
launch ef72b33d, V4 admission79f0a434 and full PoH ac0cd349 are available.
Strict/completion/drain/physical export remain independent required proofs.
A late guard error is accepted only with the exact invocation-bound
post-success event and strict ordering; it is never silently relabelled.

`growth-budget-v2.json` records 640, 672, 688 and 704 GiB alternatives. A
688 GiB tree exceeds the historical 673.03 GiB stress estimate; 640 GiB exceeds
the 623.82 GiB largest anchored estimate but falls below stress. The current
484 GiB limit is unchanged. The latest-slope full-successor forecast is
597.27 GiB. The known overlap subtotal for 688 GiB is about 1185.79 GiB with
the estimated closed predecessor tree retained, or 732.18 GiB after verified
scratch retirement while retaining its current archive, shared inputs and
metadata. Those are conditional estimates, exclude other host occupants, and
credit no unperformed reclamation. Existing closed bytes are already included
in filesystem availability; only the exact candidate and executing growth
are incremental reservations. There is no new bootstrap transfer.

Offline validation: `python3 -IB PACKAGE/test_compiler.py`, plus the sibling
source contract tests. These validate metadata, synthetic rejections and
in-memory generated Python only; they do not run Rust or operational helpers.
