# Epoch 253 staged delivery compiler pair

The native roster and fleet reader compile from a single private revision.
The accepted E264 collector (6f773fc0) remains in service. Among its donor
inputs only the native roster module changes, and one E253 source file joins
each dependency file that contains that module. The 18 old public aliases,
original verifier source and 967 historical paths must remain byte-identical.
The new roster alias and leaf bring the public count to 969 paths. The union
has 899 compiled inputs. The failed v2 compiler, its incident, the failed
invocation and all original paths stay intact. Review binds the original
incident to the byte-identical sealed copy and records the v2 failure without
carrying any success credit. The v3 source keeps the existing delivery unit
and its v2 receipt schemas.

Publish the restored descendant and this package together. Keep the private
checkout clean at /home/ubuntu/.jetstreamer-private/foundation253-staged-v3-private-dec13.
Do not put the private revision at the public branch tip. From a checkout
containing this package run the following commands as coordinator.

```sh
OPS=scripts/horizon_foundation_delivery247_20261124/epoch253_staged_compilers_v3
BASE=f02589a53a2e79c8c2256eb74829df27c1c53e2a
PRIVATE=3059499cd61d3c9e7cfbf2a0d111b0f59496d714
RESTORED=cb0683afdea385845ad10a6348c067f9ed79ddae
PRIOR=39c210c6b64f2684e50e051e2abb05c0b1439376b8cdefaacc70eed8b9839c82
sudo -n /usr/bin/python3 -IB "$OPS/test_compilers.py"
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" review \
  --base "$BASE" --private "$PRIVATE" --restored "$RESTORED" --prior-plan-sha "$PRIOR"
```

Check that prepared-kits.json has SHA-256
`a7388db0c690796d81c92f7f4399b2893f07f89a0c64cd6c7c54ef2815bc9b9a`.
The aggregate includes the actual public tip. Supply aggregate_sha256 from
that review to prepare. A later additive tip is permitted after preparation
when the reviewed ancestor and all relevant public paths still match.

```sh
sudo -n /usr/bin/python3 -IB "$OPS/operators.py" prepare \
  --base "$BASE" --private "$PRIVATE" --restored "$RESTORED" --prior-plan-sha "$PRIOR" \
  --aggregate-sha "$AGGREGATE"
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" seal
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" native
sudo -n /usr/bin/python3 -IB "$OPS/qualify.py" fleet
```

The seal step creates an empty root-owned directory with mode 0700 named
output under each new kit. The compiler verifies it before admission. Neither
the sealed members nor their parent permissions change.

The phases may run in separate windows. Run them serially after any prior
unregistered jobs and their readbacks have drained. Both use the accepted E264
roster, the unchanged c64e projector and e38a live fitter, a fresh census and
a cycle lock. The report must still bind the registered E264 producer. The
five interrupted owners must remain drained. The report validation helpers
are pinned to the E212 v3 control seal. No E212 compiler output is required.
Each stage uses CPUs 8–11 with 72–75 excluded, 6 GiB RAM with swap disabled,
1 GiB tmpfs inside RAM, and 128 MiB evidence. Native allows 180 seconds and
fleet 240 seconds. Each requires the full allowance plus 90 seconds of
remaining observation time. Native runs 238 inherited and 18 new exact tests,
including the ignored real metadata fixture. Fleet retains 75 exact tests
and checks the complete 217-selector native registry after native success.

Each role publishes its own verified-drain.json and accepted-build.json only
after successful PID 1 exit, physical drain and the final source recheck.
The native role also publishes native-roster-release.json. The separate
epoch253_staged_delivery_v3 operator consumes those receipts. This package
does not start a delivery, grant publication authority, or change an active
E264 verifier.
