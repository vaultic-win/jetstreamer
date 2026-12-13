# E229 A+B bounded compiler operator

This additive kit qualifies the exact A+B Rust source from `b6f33151adc2ee56ccd0241b0e2d69822fe2e855`, SHA `5aa0ee78f446442215ecc516fd691ffa03a73173ef11d9cf83e79d70169bb2a5`. It derives from the actual E264/E266 post-E229 compiler controls without editing those controls. The native actor and review `235a87c` remain unchanged. This kit cannot execute diagnostic A+B, a replay, source capture or publication.

The independent compiler uses CPUs **0–1**, excludes **64–65**, **1 GiB RAM without swap including 128 MiB private tmpfs**, **128 MiB persistent evidence**, **120 seconds plus 90 seconds reporting/drain headroom**. No quote or reservation is issued by source preparation. Use a genuinely accepted V1065 or later compatible report and fresh full native roster. Retain all incumbent owners, guards, E227 controller, E256 delivery, held 26 GiB and disk debits. Physical closure of the old E229 invocation is checked by the unchanged `d0ef465f` role before releasing the compiler and through saved evidence after drain. `fit.py` remains byte-identical to `a712d5b6`; every capacity calculation uses the original full census.

The root-provided host identities are pinned in `compare.py`: OpenSSL `74c01ffc`, curl `d90fe317`, journalctl `3edc1c23`, each root:root 0755. The actual operator rehashes them before and after the compiler; this source preparation did not access those executables. The compiler never invokes curl or journalctl. It invokes the pinned OpenSSL only for the explicit public RFC8032 verification test in its network-isolated namespace.

`recipes()` preserves the previous four vectors exactly: native test build with dep-info, all 14 ordinary tests with one ignored backend test, explicit backend positive/altered-message negative selection with the exact OpenSSL SHA environment, then the normal build with dep-info. Both compile commands use the original Rust 1.98 and three hash-bound rlibs; no Cargo dependency resolution or cache writer is added. Acceptance requires every selected test by name, actual command/environment equality, exact depfiles containing only the Rust file and compiled review JSON, immutable artifact identity, actual PID1 success and complete process/cgroup/mount-namespace drain. Native test and artifact checks run again on collection. Source parsing does not satisfy these gates.

Root performs the operational steps, using the actual published operator revision, real accepted completion and a fresh private staging path:

```text
sudo -n /usr/bin/python3 -IB prepare.py review build --report REPORT_PATH REPORT_SHA --revision OPERATOR_COMMIT --stage NEW_STAGE
sudo -n /usr/bin/python3 -IB prepare.py prepare build --report REPORT_PATH REPORT_SHA --revision OPERATOR_COMMIT --stage NEW_STAGE
sudo -n /usr/bin/python3 -IB NEW_STAGE/seal.py
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon229-98997265-diagnostic-ab-build-dec13-v1/qualify.py --deployment-plan-sha ACTUAL_SEAL_PLAN_SHA
```

The deployment uses the qualified Rust sealer with exact source member hashes. The root controller takes a fresh native census, acquires the existing cycle lock, checks original owners and free CPU siblings, starts an inert bounded service, revalidates every owner and role, then creates the immutable launch record and final release marker. No compiler command may run before that marker. It saves a refusal/failed command without retry. A successful service must close and drain before collection accepts the native artifact. An already-recorded exact successful exit may be collected with `--collect-exit-sha ACTUAL_EXIT_SHA`; this path never launches a new compiler.

The exact result path is `/var/lib/jetstreamer/horizon229-98997265-diagnostic-ab-build-dec13-v1/accepted-build.json`; its artifact is `output/diagnostic-ab`. `verified-drain.json` binds the launch, exit, build, actual PID1 cursor, same invocation and empty mount/FD/process namespace. A separate actor operator must authenticate that entire chain before sealing or launching A+B. Neither this compiler acceptance nor a sealed kit permits replay or canonical publication.

Fourteen offline synthetic tests passed, including original recipe equality, ordinary/backend selector and environment rejection, altered source and undrained acceptance rejection, exact depfile closure, pure in-memory renderer, unchanged full fitter/role, resource/deadline bounds and preserved pre-release/post-drain role checks. No actual compiler, namespace test, tool, journal, RPC, staging, seal, service, lock, host probe, network or push ran during source preparation.
