# Epoch 264 corrected membership compilers

Keep the first E264 controls plan, three acceptances and all drains immutable.
Only the native and fleet binaries need new builds. Both compile exactly three
changed inputs from the same private revision. The public overlay has 18 aliases
and preserves all earlier versions at their original paths. The aggregate
includes 898 compiled inputs and 967 public paths, including the two earlier Rust aliases
and the original verifier source. The corrected actor must load the gate from
the corrected controls plan and authenticate its own published alias.
The original collector's 159 compiled inputs are byte-identical.

Use only a published descendant of the restored revision containing this package
and its sibling epoch264_114156709_membership_v2. Keep the private checkout clean
at foundation264-membership-actor-v4-private-dec13. From the published checkout set

```sh
OPS=scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_membership_compilers_v3
BASE=26575f05128e3ef4df687677256a372072ca12c0
PRIVATE=9b8cb171edcbdacb66ece9ee041805ba7198d6fd
RESTORED=9d98a12c8c8f265944308b18154538ae3c030e5b
PRIOR=87693284b7e4fbcf57bdf61c7ef0f03b025af0891eed55acb78edaae78e3905e
sudo -n /usr/bin/python3 -IB "$OPS/test_membership.py"
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" review \
  --base "$BASE" --private "$PRIVATE" --restored "$RESTORED" --prior-plan-sha "$PRIOR"
```

Review the current result and set AGGREGATE to its aggregate_sha256. Its
prepared-kits.json must have SHA-256
`41a9c3e9635680e4ad1d41d4a954d4e5b8c60db63118e7f9d7893dec55a211b0`.
The contract and aggregate also bind the current publication tip.

```sh
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" prepare \
  --base "$BASE" --private "$PRIVATE" --restored "$RESTORED" --prior-plan-sha "$PRIOR" \
  --aggregate-sha "$AGGREGATE"
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" seal
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" native fleet
```

The coordinator may run each role separately in the same order. Each requires
the current E227 report, fresh E227 roster and fit on CPUs 8–11 with siblings
72–75 clear, 6 GiB no swap, 1 GiB private tmpfs inside RAM, 128 MiB evidence
and the original cadence deadline check. Native is capped at 180 seconds,
fleet at 240 seconds. Native retains 234 exact tests and executes four additional
membership tests. Fleet retains all 75 exact tests and checks all 199 native
registry selectors. Both roles require clean PID 1 exit and physical drain.
These commands neither create the corrected production controls plan nor admit
replay. Use the separate membership package for final controls and activation.
