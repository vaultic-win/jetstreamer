# Epoch 231 controls with the corrected collector selectors

The first native attempt failed four watcher tests. The second attempt passed native qualification. Its collector service 8d8ac107a85846d9819f203e55069287 refused command 329 because the selected test count was zero. Preserve both original kits and failure records.

The Rust module declaration maps the hourly source filename to `terminal::retained231_99958116_poh`. All seven proof-of-history tests use this namespace, six ordinary and one ignored metadata test. The V3 reviewer verifies the declaration, test names, attributes and prior refusal. It checks that the only private Rust change is the dispatcher and verifier registration path change, including the path in the native test. The four corrected E212 watcher checks remain in force.

Keep the private checkout at `dbb238f61fafd106c26a2395ed9830b4fa351ebc`. Publish only the operator descendant of `e5110126ccf9992fee79cb2e3923492ec4935dba`. The restoration `e55a01aa8bf8156026dbfeb4bf183fc2530e3fb1` adds exactly six files relative to V2. Existing producer identities, verifier workers and collectors stay in place.

## Review and qualification

Use the original accepted startup rehearsal and preflight. The preparer checks the original review, V1 and V2 failures, all command vectors, all test selectors and 983 published paths. All 19 regenerated files must reproduce the aggregate below.

```bash
O=/home/ubuntu/.jetstreamer-private/foundation212-264-266-joint-dispatch-control-v3-dec13
C="$O/scripts/horizon_foundation_delivery247_20261124/joint_dispatch_231_controls_v3"
Q=/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-controls-v1023-dec13-v3
PREFLIGHT=0278f1a124b3cb32d38dbda73b738cf2d615026f7986f011b672bd5e1971007d
APPROVED=6e4df1df4ef816a5c4b3d13a0f12de0eec682ed2cdb4d28f5f3bac24e8886eef
sudo -n /usr/bin/python3 -IB "$C/test_retry.py"
sudo -n /usr/bin/python3 -IB "$C/test_prepare.py"
sudo -n /usr/bin/python3 -IB "$C/prepare.py" review --preflight-sha "$PREFLIGHT"
sudo -n /usr/bin/python3 -IB "$C/prepare.py" prepare --preflight-sha "$PREFLIGHT" --aggregate-sha "$APPROVED"
sudo -n /usr/bin/python3 -IB "$Q/seal-kits.py"
sudo -n /usr/bin/python3 -IB "$Q/qualify.py" native collector fleet
```

The expected prepared manifest is `7bd07fd5152e8c2f362210e3e49b0cb076b8a79808498c4eeea4515f428b8c6f`. The expected review is `d6b3c8fa0bb869327cc0de5c757aa4d81ed7ef930ca30edce7252caf509a9931`. Each compiler requires a new fit with the accepted E266 roster 894c, cores 8–11, excluded siblings 72–75, 6 GiB of memory with swap disabled, 128 MiB of persistent output and one private tmpfs. Maximum run times are 180, 180 and 240 seconds respectively. Invoke the same qualifier with one role at a time when needed. The 207, 330 and 69 exact selectors and 168 registry entries include the four previously failing tests in the native suite.

Use the [dispatcher instructions](../joint_dispatch_212_264_266_v3/README.md) after all three actual accepted drains. E231 admission additionally requires compatible reporting, the V3 launcher and a fresh fit. Future E227 and E229 owners require separate enrollment. No source review or test grants replay or publication authority.
