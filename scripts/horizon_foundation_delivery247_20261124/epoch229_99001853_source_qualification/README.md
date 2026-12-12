# E229 source qualification after 98,994,104

The accepted 99,001,853 metadata prospect stays in the clean source worktree
at aab4bc25fc7f754c16168bc69e7f18ed66a31428. Keep that path unchanged. This
operator derives from the five-phase E266 qualification at f3f67c3c3, with
actual compiler acceptance be6e7053. Eleven Rust tests plus the ignored
private-metadata test, both exact compiler vectors and complete Rust source
validation are mandatory. Only the separately accepted compiler process reads
the compact slot-to-CID index. No replay or upload is admitted by these steps.

The current controls require delivery revision 07acf786e, its actual E253
native and fleet acceptances and the V3 collector, totaling 854 distinct compiled
inputs. The report must still be current and version 1018 or later with exactly
this pair. The v1018 fleet plan observed the original strict launch. Its later
verified drain remains independently mandatory, including the failed postexit
guard. Later observations require the strict proof in the authenticated plan.
The E253 pipeline must match its invocation and 1 GiB evidence charge or supply
genuine completion. The failed E256 pipeline is never credited. If a newer pair
takes over, prepare a separately reviewed transition before admission.

## Operator review

Run test_qualification.py and test_gates.py with Python isolated mode and no
bytecode. The new CPU and byte envelope retains the accepted E227 full fitter
and projection. Fresh admission takes CPUs 0 and 1, excludes siblings 64 and 65,
and requires 1 GiB no swap, 128 MiB persistent output, a private 128 MiB tmpfs
within RAM and a hard 120-second limit. At least 180 seconds must remain before
the next report. All closure and control checks are repeated under the cycle lock.

After actual source publication and independent review, prepare only a fresh
private directory. Run the existing qualified Rust sealer on the returned exact
plan and verify its receipt before creating the root-only output directory.

```sh
OP=/home/ubuntu/.jetstreamer-private/foundation229-source-qualifier-v1018-dec12/scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_source_qualification
KIT=/var/lib/jetstreamer/horizon229-99001853-retained-source-build-dec12-v1
sudo -n /usr/bin/python3 -IB "$OP/prepare.py" --revision "$OPERATOR_REVISION" --stage "$FRESH_STAGE"
```

Use the actual completed report and the actual sealed plan. After independently
checking live fit eligibility, use this explicit bounded admission command.

```sh
sudo -n /usr/bin/python3 -IB "$KIT/admit.py" \
  --native 95490918cdd2fc6b94ac9e9db46def67815c0f2e67e38d467a1bc6c306b1dae7 \
  --collector 1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33 \
  --fleet 1d32a67345e1214d2f2367e40a20964f44eda44e95fa183ea183f4ebaa7d8f3f \
  --release fe94056e8fc800869cbe84a0c8fea64aebd1bf8b55066179237f73c094cb43ca \
  --native-drain ad8c9b3beb033c1ed8ba964df494611cb0a814bfc9457cc0941b4a61b9112e78 \
  --collector-drain d8c4addff20c8b5ecaa12d08310fa4a67a34f5ea5c33bde2dbeb1c33371f642c \
  --fleet-drain 79099b8c34c2b25e34ba4b1a54f53557afc5d83fa97b53a04ef75c9daf0dfee6 \
  --completed-report "$REPORT" "$REPORT_SHA" --deployment-plan "$PLAN" "$PLAN_SHA"
```

After actual PID 1 success and full drain, run the sealed finisher on the exact
SHA-256 of output/build.json. It rechecks the two transcript results, source and
dependency maps, proposal, original invocation and absence of residual owners.

```sh
sudo -n /usr/bin/python3 -IB "$KIT/finish.py" "$BUILD_SHA"
```
