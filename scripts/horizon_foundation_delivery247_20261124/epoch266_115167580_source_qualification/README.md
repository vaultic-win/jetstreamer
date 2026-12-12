# E266 retained source qualification

This additive operator prepares and qualifies the existing frozen standalone source
at ae462fde632d45c87c91e2adbf8c119615009e44. It does not move its embedded metadata
paths. The source checkout remains
`/home/ubuntu/.jetstreamer-private/foundation266-successor-v1014-dec12`.
No compiler, census, fit, staging, seal, service or transfer was run during preparation.

The exact five phases are test compile, seven ordinary tests with the metadata test
ignored, the one ignored actual-metadata test run explicitly, source compile, and
actual source validation. Both test transcripts and all five command results are
mandatory. The result binds the actual PID1 success and physical drain. The new
source candidate covers 33,847 positions, 27,600 blocks and 6,247 skips; the retained
strict overlap is 27,990 positions. It grants no replay or publication authority.

The future compiler uses CPUs 56–57 (siblings 120–121 excluded), a 1 GiB no-swap
cgroup, 128 MiB no-swap private tmpfs inside that cgroup, a 128 MiB persistent-output
allowance, and a 120-second hard runtime. Admission requires 180 seconds before
the next routine observation, the actual full V3 roster, all seven build/drain
bindings, the matching accepted v1014-or-later report, unchanged published sources,
and the existing shared lock. No overlap with an unregistered dispatcher is allowed.
The old E256 absent-evidence fix is included; it never counts the failed upload as
completed. The full fitter and controller projection retain their exact donor pins.

The historical startup3 V3 native binary still has the old terminal-RAM bug.
Therefore this V3-only wrapper must finish before a corrected E264 startup3 producer
starts, or a separate source-qualified current-control rebind must be supplied.
It must not bypass a failed census or claim equivalence with a newer native artifact.

After publishing both source and operator commits, root may prepare a new stage:

```sh
sudo -n /usr/bin/python3 -IB OPERATOR_SOURCE/prepare.py \
  --revision OPERATOR_COMMIT --stage NEW_PRIVATE_STAGE
```

Use the existing qualified deployment sealer with that returned deployment plan.
After its exact readback, create only the output directory at
`/var/lib/jetstreamer/horizon266-115167580-retained-source-build-dec12-v1/output`
with root ownership and mode 0700. This source package does not stage or seal itself.

Root's explicit admission command is:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon266-115167580-retained-source-build-dec12-v1/admit.py \
  --native 97c6e60b674ea9de8db8637caaa9c914d41696a6a992192a18ed0227ff770e18 \
  --collector 1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33 \
  --fleet 6fd64753846f00f42331ddfbebc27e3d4243bc26d6f3b9e76d59f4549db58cee \
  --release 849e62dbc868a737d73cfa2c35c1ec774a8d6bc5fd3f1e5543315bbc2a77f387 \
  --native-drain e4f2a7038040222c93884ad4fdd8974972ffb82e7b0811625675b212dc538458 \
  --collector-drain d8c4addff20c8b5ecaa12d08310fa4a67a34f5ea5c33bde2dbeb1c33371f642c \
  --fleet-drain 5c4ef3b377de25474888fc91d5b8d0bb8a57d91a3b8cc6c54e053ed6eb2ed67b \
  --completed-report LATEST_COMPLETION_JSON EXACT_COMPLETION_SHA256 \
  --deployment-plan EXACT_DEPLOYMENT_PLAN_JSON EXACT_DEPLOYMENT_PLAN_SHA256
```

After actual service closure, run the sealed `finish.py` with the SHA-256 of
`output/build.json`. It independently binds the five phases, both test transcripts,
proposal/closure, source/dependency maps, actual invocation, PID1 success and empty
cgroup. `accepted-build.json` is the evidence for downstream runtime preparation.
No production service is launched by this source qualification.
