# E227 worker qualification through slot 98,265,248

Preserve the detached worker checkout and the private checkout at
`95ed5df146e3eb9f8309b7d61ef773392c31d46c`. Merge only the restored
operator child or a descendant that preserves all ancestors. The seven
original public files must keep their old contents. Each changed copy
lives under `epoch227_98265248_parent_worker/compiled` and is checked
against both Git revisions.

Root runs these only after publication and an independent timing decision.
Set REPORT to the current accepted completion path and SHA to its actual
digest. Each report must use the exact 894c4c99 roster and the matching
collector and fleet. Do not reuse a previous observation. The worker
needs 680 seconds of remaining cadence time, strictly more at admission.
The proposal uses CPUs 38–41 with siblings 102–105 excluded, 28 GiB RAM
without swap, 8 GiB private tmpfs within RAM, 320 MiB persistent evidence,
500 seconds for the service and 180 seconds for custody.

```sh
P=/home/ubuntu/.jetstreamer-private
W="$P/foundation227-worker-v1022-dec12"
D="$W/scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_parent_worker/compiler/worker"
K=/var/lib/jetstreamer/horizon227-98265248-worker-build-dec12-v1
REV=$(git -C "$W" rev-parse HEAD)
/usr/bin/python3 -IB "$D/test_offline.py"
sudo -n /usr/bin/python3 -IB "$D/prepare.py" "$REV" "$P/epoch227-98265248-worker-stage-dec12-v1" --seal
sudo -n /usr/bin/python3 -IB "$K/controls/admit.py" run "$REPORT" "$SHA"
```

The prepare command validates the historical recovery and actual
predecessor, all source bindings and accepted controls. It creates and seals
the metadata and runs the independent preflight. Only the admit command
takes a new census, obtains the cycle lock, recomputes the live fit and
starts the worker compiler. Wait for the exact invocation to exit and
drain, then run the following command.

```sh
sudo -n /usr/bin/python3 -IB "$K/controls/verify-drain.py"
```

An accepted worker needs its original release executable, ten passing
single-test transcripts, preserved source and dependency manifests, the
same boot and invocation, PID 1 success and absence of processes, cgroup,
private mounts or held namespace handles. The next stage consumes
`$K/accepted-build.json` by its returned SHA. This worker step supplies no
parent acceptance, replay admission, proof of ownership of a cache,
nor authority to publish any generated payload.
