# Epoch 264 verification recovery at slot 114156709

The producer and terminal watcher exited successfully. The prior dispatcher
a0c1dcea8069446290b6fa181689c29a rejected the version 1 terminal while it
expected version 3. Its original dispatch receipt and failed PID 1 state
must remain intact through installation. The post-exit guard must also
retain its own failed identity. No verifier has been admitted.

Use the published recovery operator in a clean checkout after the three
E266 V2 compilers finish. It requires the native test of the genuine
V1043 terminal plus the existing registry and worker checks. The older
transition264.py is for an active producer and an unused dispatcher.

## Prepare and inspect

Set CONTROLS_SHA to the digest of qualified-controls.json emitted by
epoch266_115174703_joint_compilers_v2/qualify.py finish. The test command
uses completed records and simulated manager state.

```bash
W=/home/ubuntu/.jetstreamer-private
A="$W/queue-audit-20261210.vrXfEf6g"
TR=scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_peer_dispatch_v1
CONTROLS="$A/266-115174703-joint-controls-dec13-v2/qualified-controls.json"
STAGE="$W/264-after266-115174703-dispatch-stage-dec13-v1"
PRIVATE=193fab2bed0e012df625708740d1bcf4f7509e97
RESTORED=5b70ef935b43296a983d3e21f98e9f81ea5971ed
BIND=(--controls "$CONTROLS" --controls-sha "${CONTROLS_SHA:?}" --stage "$STAGE"
      --revision "$PRIVATE" --published "$RESTORED")
sudo -n /usr/bin/python3 -IB "$TR/test_repair264.py"
sudo -n /usr/bin/python3 -IB "$TR/repair264.py" prepare "${BIND[@]}"
```

Review the returned plan and execute its exact seal_command as root. Use
the digest of the returned prepared reference as PREPARED_SHA. The plan
targets horizon264-114156709-retained-after266-dispatch-dec13-v1 and
keeps all 32 protected records, including the 11 files from the previously
used dispatcher and all eight original verifier files.

## Install and authenticate

```bash
sudo -n /usr/bin/python3 -IB "$TR/repair264.py" install "${BIND[@]}" --prepared-sha "${PREPARED_SHA:?}"
```

Use the returned verified-installation.json digest as INSTALLATION_SHA.

```bash
sudo -n /usr/bin/python3 -IB "$TR/repair264.py" evidence --installation-sha "${INSTALLATION_SHA:?}"
```

Installation exchanges only the dispatch link. It records both inodes before
exchange and retains the old link under /run/systemd/system. Installation
does a daemon reload and checks that the original failed dispatcher still
has its original invocation, no live PID, no control group and no job. It
also checks for an untouched original collector and verifier. If interrupted
before verified-installation.json exists, inspect the recorded link identities
and original service states before using the same install command to resume.
Do not reset a failed unit, replace evidence or start any handler during
installation. A completed installation can be checked again with evidence.

## Coordinator activation

Only the coordinator can schedule activation. The old watcher already
exited, so it cannot trigger a new invocation. After checking the installation,
current resource placement, and competing admissions, start only the dispatcher.

```bash
sudo -n systemctl start foundation-264-114156709-retained-verification-dispatch-v1.service
```

The controller uses CPU 35 and 1 GiB for up to 180 seconds. It rechecks
the closed producer and watcher, the current census, held RAM, guard floors,
and the full fit before admitting the original worker on CPUs 28–29 with
siblings 92–93 excluded. The worker uses 16 GiB without swap and 128 MiB of
evidence space. Its 11,100 second bound includes 3,600 seconds for full
verification and 7,200 seconds for strict comparison.

A successful start of the Type=exec unit establishes only dispatch startup.
Require its distinct invocation, new dispatch receipt, PID 1 success and
physical drain. Authenticate admission.json and launch.json in the original
horizon264-114156709-retained-private-verification-v1 directory before
recording the verifier as active. Verification requires 28,173 positions,
26,800 blocks, 1,373 skips, strict comparison of 20,740 overlapping
positions, successful collection and verified-drain.json. Keep all earlier
receipts. This procedure grants no publication authority.
