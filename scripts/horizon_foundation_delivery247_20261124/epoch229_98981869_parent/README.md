# Epoch 229 parent for the additional 98,981,869 wire experiment

This is metadata and operator preparation. It does not prove the causal repair and
has not compiled or admitted a parent. The accepted donor is the sealed
`horizon229-98979572-parent-compiler-controls-dec10-v3` recipe and successful
`horizon229-98979572-parent-cargo-dec10-v2` drain `a717ea87…`.

The four Cargo vectors, Rust 1.98 toolchain, environment, 1,171 locked registry
packages, static RocksDB object and linker wrapper retain the donor contracts.
The requested feature becomes
`epoch229-hourly-window-98986209-bank98981869-qualification`; its exact resolved
union has three features. All three retained native tests and all three capability
probes remain required. The first causal slot 98,979,572 and original signed
fixtures remain unchanged. The new parent has its own root and takes only the
actual new worker digest through `JETSTREAMER_EPOCH229_98981869_WORKER_SHA256`.

Before sealing, root must publish these operator sources, choose the proposed
1,200-second hard limit, and provide the actual new worker drain, current accepted
native roster release, and completed reporting cut. `prepare.py` accepts those
three path/SHA pairs and `--maximum-seconds 1200`; it validates the six worker tests,
actual PID1 success, all worker scratch and handback drain, and immutable worker
custody. It performs no census, image scan, mount, or compiler launch.

The proposed compiler budget is CPU 30–31 (excluding 94–95), 28 GiB no swap,
including 8 GiB `/tmp`, the existing 12 GiB ext4 image, and 256 MiB executable and
evidence allowance. The donor took 805.508 seconds. This preparation changes its
old 3,600-second maximum to a proposed 1,200 seconds; that scheduling choice must
be reviewed by root before sealing or use. Both before and after fresh admission,
`launch.py` requires the hard maximum plus 180 seconds for verification to fit
strictly before the accepted cut's next routine observation. Bind a fresh completed
reporting cut before admission. Preserve automatic verifier admissions; CPU
disjointness alone does not make an unregistered compiler compatible with a
verifier's fresh census.

The retained v1 attempt stopped before admission because its mount scan tried to
resolve an unrelated credential tmpfs. Generation v2 filters mount records by the
image's backing device before resolving mount points. Same-device file binds,
loop attachments, process descriptors and mapped image identities remain checked;
unresolved relevant mounts still reject admission. The failed v1 package and
evidence remain unchanged.

After root seals a qualified package, the exact commands are:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon229-98981869-parent-build-dec10-v2/controls/launch.py run
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon229-98981869-parent-build-dec10-v2/controls/verify-drain.py
```

These are future commands; the canonical parent package does not yet exist.
The launcher revalidates the latest successful image donor, exact image identity,
all process file descriptors/maps and mount aliases, loop attachment absence,
and read-only filesystem check under the shared lock. It charges remaining image
growth plus evidence and runs the qualified donor `live()` fitter, including all
current owners, guards and held RAM. It does not reset any unit or reuse a failed
attempt. The independent finisher rehashes Cargo artifacts from the unmounted
image, checks the actual compiler stream, dependency file and all native results,
and records physical drain. Replay, namespace and causal one-leaf evidence remain
separate prerequisites.

`test_preparation.py` is metadata-only: it checks the actual donor vectors, source
hashes, feature closure, fitter AST equality, six-test worker rejection matrix,
strict timing boundary and image-alias identity predicate. Its synthetic worker
fixtures are not acceptance receipts and do not substitute for an actual worker.
