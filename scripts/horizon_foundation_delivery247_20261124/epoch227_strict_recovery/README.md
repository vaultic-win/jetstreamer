# Epoch 227 strict comparison recovery

The original comparison ran on CPUs 28 and 29 for 1,710 seconds before its
caller timed out. PID 1 recorded invocation `a238f994f2574c51b482f4a0d2a85b1d`
exiting with status 1. Peak memory was 13,174,927,360 bytes with no swap.
The separately completed full PoH invocation `289cd7dce50f46ff893e279d781e5f6c`
and drain remain valid. The strict prefix remains unverified until the new
comparison, collection and physical drain succeed.

## Source contract

Keep the original producer, PoH, overlap and installation evidence in place.
No reset of a failed unit, additional replay, new PoH verification, account
cursor translation, normalized join or publication is authorized here.

The Rust comparator at digest `a860c816` retains the same plan and the same
two archive identities. Its command accepts a new sealed plan pathname. The
recovery writes a separate copy of the plan, checks byte digest `4e51f753`,
and requires the original terminal `2362c26b`, full proof `fdf3fa1f`, drain
`f679082b` and retained timeout record `77e521c7` at every phase. The
closed output, producer/guard/controller, boot-bound PID 1, checkpoint and
PoH predicates come from the original E227 verifier. The Rust routine
compares 32,214 positions through 98,249,569, including 30,300 blocks and
1,914 skipped slots. It binds all ten fields at five earlier checkpoints
and the new terminal, the first event, the exact raw interval
[112109474228,112208418753), transaction and event ordering, both manifests
and the whole 40,250-position successor proof.

The original 804 compiled inputs are rehashed at their historical build
revision. Four old native/fleet files changed in the shared E229 union.
Every current native, fleet and collector compiled input must match both
the reviewed build and the published tip. All 112 retained comparator
inputs must also match that tip. A conflicting current comparator file
fails the generation. The E229 private collector entry point preserves
these inputs. Keep this exact nonignored selector in native
`additional_exact_tests` together with the existing selector union.

```
native262::foundation_roster::verification_handoff::tests::retained227_98257605_strict_timeout_recovery_is_exact
```

Native and fleet must both include `epoch227_strict_recovery/verify_private.py`
and `native262/foundation_roster/verification_handoff.rs` in their actual
compiled manifests. This route uses the original comparator acceptance
independently from the current shared collector. No preexisting route
is replaced. Keep the new native and fleet available to all roster
consumers across the entire 4,200-second recovery interval.

## Operator sequence

The root controller owns publication, compiler qualification, deployment
and all execution. Use a clean checkout containing both the built union
and the follow-up operator files. Preserve the build checkout if its
manifest is already sealed. Fetch and verify that the operator revision
and actual compiled union are ancestors of the published branch. Keep
all four input digests from the authenticated compiler records.

```sh
set -euo pipefail
q="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch227_strict_recovery"
audit=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g
packet="$audit/229-next-98994104/controls-fifth-v995-dec12-v2/sealed-kits.json"
kits=/var/lib/jetstreamer/horizon229-98989414-controls-fifth-v995-dec12-v2
stage="$audit/227-strict-recovery-v995-dec12-v1"
python3 -IB "$q/test_recovery.py"
sudo -n /usr/bin/python3 -IB "$q/review_retained.py" "$(git rev-parse HEAD)"
sudo -n /usr/bin/python3 -IB "$q/prepare.py" \
    --packet "$packet" "$SEALED_KITS_SHA" \
    --native "$kits-native/native-roster-release.json" "$NATIVE_RELEASE_SHA" \
    --collector "$kits-collector/accepted-build.json" "$COLLECTOR_ACCEPTANCE_SHA" \
    --fleet "$kits-fleet/accepted-build.json" "$FLEET_ACCEPTANCE_SHA" \
    --stage "$stage" --seal
```

Use the actual accepted generation paths if any compiler kit was superseded.
Preparation consumes the sealed compiler packet and recorded additional
tests. It rechecks all three successful compiler invocations and drains.
It runs unit-template validation, invokes the pinned Rust deployment
sealer and re-opens the sealed actor scope. This phase obtains no fit.
A preparation without `--seal` is metadata-only and cannot be installed.
Use a fresh staging path on a later attempt.

Run the exact installation command printed after successful sealing.
Installation requires a 512 MiB no-swap controller scope. It verifies
that the old owner is gone, takes its own fresh locked fit, installs two
idle handlers and checks the effective systemd properties. Its conservative
fit covers CPUs 27–29 with siblings 91–93, 17.5 GiB RAM and 136 MiB evidence.
The completed E227 replay controller is absent and receives no stale projection.

```sh
sudo -n systemd-run --scope --quiet \
    --unit=foundation227-98257605-strict-recovery-install-v1.scope \
    --property=MemoryMax=512M --property=MemorySwapMax=0 -- \
    /usr/bin/python3 -IB "$q/install.py" "$stage/prepared.json" "$PREPARED_SHA"
```

After the installer drains, the root controller can start its returned
dispatcher command. The dispatcher runs on CPU 27 with 1 GiB RAM. Its
own fresh full fit accounts for its registered owner, the active roster,
periodic guards and held RAM. It admits the strict worker only on CPUs
28–29 and siblings 92–93 with 16 GiB RAM, no swap and 128 MiB evidence.
The service runs for at most 4,200 seconds. Its comparator timeout is
4,110 seconds so the wrapper retains 90 seconds of headroom. Keep CPU 27
and sibling 91 available for the sequential collector after dispatch.

```sh
sudo -n /usr/bin/systemctl start foundation-227-98257605-strict-recovery-dispatch-v1.service
```

The worker schedules the collector only on success. Both preserve the
original failed IID and require a distinct successful worker IID. The
collector records that worker's PID 1 success and physical drain. The root
controller must separately confirm collector exit and physical drain.
Future consumers must bind the new state explicitly.

```
/var/lib/jetstreamer/horizon227-98257605-strict-recovery-dec12-v1
```

Retain `installation.json`, dispatch receipt, `admission.json`, `launch.json`,
`comparison-plan.json`, `result.json`, `completion.json`, `pid1.jsonl` and
`verified-drain.json` in that state. Neither original verifier directory is
a destination. An admission, a launch, or a result alone grants no strict
verification or publication credit.
