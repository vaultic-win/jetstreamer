# Epoch 264 corrected membership compilers

Keep the first E264 controls plan, three acceptances and all drains immutable.
Only the native and fleet binaries need new builds. Both compile exactly two
changed inputs from the same private revision. The public overlay has 17 aliases
and preserves both earlier versions at their original paths. The aggregate
includes 898 compiled inputs and 966 public paths, including the two prior aliases.
The original collector's 159 compiled inputs are byte-identical.

Use only a published descendant of the restored revision containing this package
and its sibling epoch264_114156709_membership_v2. Keep the private checkout clean
at foundation264-membership-private-dec13. From the published checkout set

```sh
OPS=scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_membership_compilers_v2
BASE=95ae30303c0771e0626574814c4d5499274fae35
PRIVATE=d01c3b54032e4b3391e9e57e9e9d99bb15ad79ad
RESTORED=b3adea5f2288e19729dceb72ee0c4980ad27be2e
PRIOR=87693284b7e4fbcf57bdf61c7ef0f03b025af0891eed55acb78edaae78e3905e
sudo -n /usr/bin/python3 -IB "$OPS/test_membership.py"
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" review \
  --base "$BASE" --private "$PRIVATE" --restored "$RESTORED" --prior-plan-sha "$PRIOR"
```

Review the current result and set AGGREGATE to its aggregate_sha256. Its
prepared-kits.json must have SHA-256
`064c02ce692639a82267270ee9c673346c4e356a63245549b273296ea0f0399e`.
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
