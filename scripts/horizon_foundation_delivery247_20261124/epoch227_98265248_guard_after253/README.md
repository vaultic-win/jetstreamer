# Epoch 227 restart guard through slot 98,265,248

This is the first independent qualification for the fresh V2 run. It does
not launch a fixture or replay. The interrupted V1 unit, its failed
replacement, the prior verifier and all queued evidence remain untouched.
The partial archive remains charged. No checkpoint or disk credit is taken.

The accepted V1 guard supplies both compiler commands, six dependencies,
all 87 passing and one ignored tests, and seven exact checks. The renderer
first reproduces each of its five accepted modules from the pinned original
source and renderer. It modifies two private copies and adds four exact
tests. Both source generation and the sealed compiler reject drift. The
candidate requires 91 passing tests, one ignored test and 11 selective runs.

## Storage boundary

The unit suffix and host paths for the new generation are V2. Host budget
walks, startup release and the output receiver use only the fresh host root.
The parent requires the absolute V1 spelling in its private namespace.
Use a non-recursive private bind of the V2 directory at that path inside
the producer only. Protect the host home read-only outside this view.
The fresh root and output must differ from the retained V1 inodes. The
periodic guard verifies the backing device, inode, birth time, independent
mount IDs and exact alias source and rejects another writable alias.
Workers in the new cgroup must execute within the projected scratch
historical-runtime directory. All other checkpoint identities stay intact.

Production still needs an exact parent denial, independent copied-worker
EOF proof, inert startup and a new profile on this layout. If the alias
cannot be verified, retain the failed evidence and requalify the parent
for a distinct compiled root. Never rotate V1 or accept a host V1 write.

## Source review and deployment

The tracked branch must contain the operator checkout and the E212
namespace commit 44a0dc8f173233a70d541d87add8e3d6cad8d608. The review
reads eight E212 modules through Git and checks all eight identities at
that revision and the published tip. Only the CPU set in the sealed copy
of reconcile.py changes. Use a detached, clean checkout during the build.

```sh
P="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_guard_after253"
R="$(git rev-parse HEAD)"
S=/home/ubuntu/.jetstreamer-private/227-98265248-guard-compiler-stage-dec13-v2
K=/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v2
sudo -n /usr/bin/python3 -IB "$P/test_guard.py" -v
sudo -n /usr/bin/python3 -IB "$P/prepare.py" review --revision "$R"
sudo -n /usr/bin/python3 -IB "$P/prepare.py" seal --revision "$R" --aggregate "$REVIEW_SHA256" --stage "$S"
```

Set REVIEW_SHA256 to the independently reviewed aggregate from the first
preparation command. The next command seals 29 immutable files with the
existing Rust sealer. Use only a new stage and a new kit.

## Root admission and collection

The operator requires the current E264 registration and the accepted
E253 staged V3 controls, native release dddb637c and claim 1d905f0e.
It rechecks the paired builds, delivery, historical source, current
controller absence, active owners, guards, held memory and available
headroom. The accepted fitter e38a73d5 and projector c64eeb5a are
unchanged. The native protected-space calculation includes the additional
GiB for the staged delivery. The claiming unit must match the precise
32 GiB, CPUs 48–51 upload owner while that stage is active.

Use an exclusive admission on 38–39 with siblings 102–103 excluded,
4 GiB hard RAM, no swap, 512 MiB private temporary storage within RAM,
128 MiB persistent storage and 180 seconds plus 90 seconds report margin.
The initial accepted report v1037 has sample time 08:04:14 UTC and deadline
08:34:14 UTC. A later accepted report supersedes it. The operative check
occurs after the fresh census under the cycle lock. Supply both exact
report fields. If the staged uploader has verifiably completed, add
`--completion253` and its actual validated completion digest.

```sh
sudo -n /usr/bin/python3 -IB "$K/qualify.py" run --report "$REPORT" --report-sha256 "$REPORT_SHA"
```

The command waits through PID 1 and physical drain verification. Retain
the resulting accepted-build.json in the new kit. Use the separate
`collect` action only to complete an interrupted collection of the same
launch when no final drain receipt has been written. An incomplete or
failed run grants no further authority. Replay, verification and delivery
each require their separate current qualification.
