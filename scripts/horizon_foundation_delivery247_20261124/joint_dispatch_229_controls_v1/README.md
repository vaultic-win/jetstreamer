# Retained epoch 229 controls through 99001853

Keep the detached compiler checkout at 137005b5d119a094697f2d06bbfde1a354d8e09f. Publish only the restored operator head or a descendant containing its history. All original V4 paths and both launch repair files remain untouched. Use the clean operator checkout shown here for preparation. The reviewer checks the actual public tip before sealing and before and after every compiler.

## Offline review

The tests read only named, already approved metadata and run the generator in memory. They run no generated process or actor.

```sh
P=/home/ubuntu/.jetstreamer-private
T=$P/foundation229-99001853-controls-operator-v1029b-dec13
A=$P/queue-audit-20261210.vrXfEf6g
S=$T/scripts/horizon_foundation_delivery247_20261124
D=$S/epoch229_99001853_retained
K=$S/joint_dispatch_229_controls_v1
OP=$(git -C "$T" rev-parse HEAD)
sudo -n /usr/bin/python3 -IB "$K/test_operators.py"
sudo -n /usr/bin/python3 -IB "$K/prepare.py" inspect
```

## Operator sequence

After publication, use a fresh, private stage directory under the audit root. Require the printed plan digests and destinations to match the two regular plan files. The sealer checks all member hashes before installing. Keep the earlier runtime and all original receipts.

```sh
STAGE=$A/229-99001853-controls-deployment-v1029-dec13-v1
sudo -n /usr/bin/python3 -IB "$D/stage_deployment.py" --revision "$OP" --stage "$STAGE"
SEALER=/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment
SHA=2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853
sudo -n "$SEALER" "$STAGE/runtime/deployment-plan.json" --plan-sha256 "$RUNTIME_PLAN_SHA" --self-sha256 "$SHA"
sudo -n "$SEALER" "$STAGE/assets/deployment-plan.json" --plan-sha256 "$ASSET_PLAN_SHA" --self-sha256 "$SHA"
PRE=768d20c40c93d227104af0eb145eceb86126211803817f26185adec8b63cf671
AGG=549474f82c83be044853c94cb835701d932927e516b0c6bae38c642ba022950e
sudo -n /usr/bin/python3 -IB "$K/prepare.py" review --preflight-sha "$PRE"
sudo -n /usr/bin/python3 -IB "$K/prepare.py" prepare --preflight-sha "$PRE" --aggregate-sha "$AGG"
KIT=$A/229-99001853-controls-v1029-dec13-v1
sudo -n /usr/bin/python3 -IB "$KIT/seal-kits.py"
```

The sealer script must hash to 608380c57240d7883bf1b528796f1beb088ade051bdb35aca239a87b49fb56e9 and the qualifier to 8a04d3d113a038e61cd903742011f42979e17ecae3598c1ec798223bc1fb08b0. Check both before use. Run each compiler only in a released admission window with a fresh accepted report and the prior service drained. Use separate contiguous calls if needed. Each admission reprices V4 owners, guards, verifier workers and held allocations using the original fitter and projector, rejects a live dispatcher, and requires more than its maximum plus 90 seconds before the next routine observation.

```sh
sudo -n /usr/bin/python3 -IB "$KIT/qualify.py" native collector fleet
```

The candidate uses CPUs 8–11 with siblings 72–75 excluded, 6 GiB without swap and 128 MiB of evidence each. The bounds are 180, 180 and 240 seconds. Require the three genuine accepted builds, their independent physical drain records and a new native release before any peer transitions. The review projects 345 native, 154 collector and 716 fleet compiled inputs, 885 unique, with 942 preserved published inputs. The 9, 37 and 4 added exact tests include 1, 6 and 2 ignored real fixtures. These are required runs. None of these steps admits a replay or authorizes publication of epoch output.
