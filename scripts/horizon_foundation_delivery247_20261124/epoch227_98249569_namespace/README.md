# Accepted-parent namespace gate for retained epoch 227

This package consumes the actual parent v2 acceptance `4722970f…`, parent `74e1f776…`, and worker `a546add6…`. It reuses the qualified generic guard `12ac337d…` and the unchanged accepted full fitter. No guard, parent or worker compiler is required for this namespace gate.

The parent binds a private copy of the entire 10,215,888,051-byte bootstrap before it attempts worker execution. The fixture therefore allows an 11 GiB maximum file and charges a 12 GiB guarded ext4 tree plus 144 MiB evidence: **13,035,896,832 bytes incremental disk**. The copied worker is 8,978,872 bytes. Producer RAM is 2 GiB and guard RAM 1 GiB, both without swap. There is no private tmpfs allocation. CPU 28 and guard CPU 31 (physical siblings 92 and 95) are proposed; actual fresh fit must accept them. Maximum service time is 180 seconds, including a 120-second copy/exec timeout. These are candidate bounds, not a reservation or measured timing claim.

The full-copy route replaces an unsealed draft whose 16 MiB file limit would interrupt snapshot binding before worker execution. The production resource predicate rejects that old cap and old 144 MiB-only disk quote. Accepted parent source hashes and execution ordering bind the complete snapshot size/hash check before `spawn_guarded_worker`. The real fixture must reach exactly one kernel `execve` denial with `EACCES`, matched to the parent's terminal diagnostic. Both the source worker and scratch tree are noexec. It requires no archive output and the parent's temporary bound-worker/bootstrap directory to be gone afterward. A timeout or file-size interruption is failure, not successful namespace proof.

The fixture runs the exact compiled ROOT and exact parent argv. Seven held inputs are mounted read-only; bootstrap, checkpoint names and predecessor are bound at their canonical paths. Large inputs retain their authenticated whole-file hash and exact device/inode/size/mtime/ctime; preparation does not scan them. The actual service UID opens all seven inputs and runs the metadata capability check before guard release. Parent/worker copies in the kit are readable executable-mode 0555, but worker mounts are noexec. The parent starts no Bank and the receipt explicitly denies a Bank witness, replay admission and publication.

After actual producer and guard drain, exact PID1 success and no host mount at ROOT, the fixture retains its tree under the kit and requires compiled ROOT absent for later production. Failure preserves evidence and emits no successful drain. Keep admission serialized while this short unenrolled namespace unit runs.

The semantic contract preserves full 32,214 positions / 30,300 blocks / 1,914 skips, strict prior 24,300 / 22,800 / 1,500, all ten fields at all four observed checkpoints, and raw cursor 112109474228..112184207586. The 3,158,681 warm/cold difference grants no normalization authority. Future terminal Bank/cursor stay unknown.

## Root-owned preparation and execution

Publish the source commit and create a fresh clean checkout at `/home/ubuntu/.jetstreamer-private/foundation227-namespace-dec11` at the actual remotely contained revision. Preserve the isolated preparation tree while production guard work continues there. `prepare.py` verifies the remote tip, actual parent compiled source map, exact accepted parent/worker, all small metadata and held identities. `PUBLISHED_REVISION` is an actual future root argument, not supplied evidence. The source-only task has not run these commands.

```sh
sudo -n /usr/bin/python3 -IB /home/ubuntu/.jetstreamer-private/foundation227-namespace-dec11/scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_namespace/prepare.py --revision PUBLISHED_REVISION --parent-drain /var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/verified-drain.json 4722970fcda5fafd3e9883137a9cf28f1568536fca33984fa60ed6faee159455 --stage /tmp/227-retained-namespace-stage-dec11-v1 --seal
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon227-98249569-retained-workerless-dec11-v2/fixture.py qualify
```

Omit `--seal` to produce only a reviewable deployment plan. Sealing uses the existing Rust sealer and starts no fixture. `qualify` obtains a new current native census and exact full fit under the cycle lock before service creation. It does not reuse the parent build's quote.

The only successful namespace receipt is `/var/lib/jetstreamer/horizon227-98249569-retained-workerless-dec11-v2/verified-drain.json`. Consume its actual digest in subsequent startup/consumer preparation. The separate production split-storage guard, production resource envelope, startup profile, native/fleet qualification and post-replay full PoH/strict overlap remain independent gates; this fixture does not certify them.

## Metadata checks

Run `sudo -n /usr/bin/python3 -IB .../test_namespace.py`. Nine tests use the actual accepted parent metadata and production predicates. They reject old/missing parent evidence, wrong held identities, fake/duplicate/foreign kernel denial, the old underpriced resource contract, changed accepted execution source, all forty prior checkpoint-field mutations, shortening and cursor-normalization claims. They do not invoke parent/worker binaries, payload scans, a compiler, census or runtime fixture.

V2 preserves the unused V1 deployment. It fixes the observed empty-source BindReadOnlyPaths transport token and keeps all eight logical binds, noexec gates and resource limits unchanged. The original compiled ROOT must first be retained after exact no-consumer validation; do not reuse or remove it blindly.
