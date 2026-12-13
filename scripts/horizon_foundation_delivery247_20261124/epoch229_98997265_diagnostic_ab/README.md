# E229 exact diagnostic A+B

This source implements only phases **A+B** from diagnostic plan `6f699639d79e4089502d5570be397ff0f3c5275d81eb565336ef431f31457b96`, preserving review `235a87caacefea21fed93cab9e915e99f217d5c3`. It was prepared in a new isolated checkout based on published `43bce4c634af1a69c2234d1a6abb9e1509511f68`; both histories are retained. No operational capture or native build ran during preparation.

The Rust actor extracts a finite set of archived records from the one failed E229 invocation and makes at most one exact public finalized transaction request. It verifies the unchanged signed transaction and decodes the actual program IDs. It never fetches blocks, reads an index, replays, selects an exception or promotes source/cause/coverage/publication authority. Even successful capture leaves `signature_to_trace_binding_proven=false`: the original worker trace omitted signature and program attribution.

## Costs and current gates

The actor is exactly CPUs **0–1**, siblings **64–65 excluded**, **512 MiB without swap**, including 16 MiB private tmpfs; **64 MiB persistent output**; **90 seconds** service lifetime and **150 seconds** reporting/drain headroom. These are candidate bounds, not a reservation or fresh quote. V1063's 22:32:58 deadline has passed; root must use a later accepted compatible observation and its actual fresh full-roster fit. E230's stock compiler remains a separate owner: disjoint CPUs do not waive registration or full-roster checks.

`fit.py` is byte-identical to the published E264/E266 post-E229 fitter, SHA `a712d5b607a2bf476440e4a9adea31aabe1b9c621e4fae5a7c6e04854376644c`. `role229.py` remains exactly `d0ef465f9845a0309ffad9fad8c56db0df160c4a3bca535becf2f14524ae8b60`. Only the separate candidate contract specifies E229, its new control path and the requested resource bounds. Retain every original owner, guard, E227 controller, E256 delivery, held 26 GiB, disk debit and physical E229 closure check. A reduced membership view is never the capacity input. Recheck `confirm(..., saved=False)` before permit release; use the immutable saved proof again after physical drain. The copied `peer229.py` used in a sealed deployment must remain SHA `c8f1317f728c9de3fa8900d21ae6d2095b2febeb2d6007dfb0a75ea86652d994`.

Root must qualify the native executable and exact `/usr/bin/journalctl`, `/usr/bin/curl` and `/usr/bin/openssl` identities before admission. No host executable or cache was inspected for this preparation. Their current hashes are deliberately not guessed. The native compiler uses the existing Rust 1.98 donor and its three pinned `anyhow`, `serde_json` and `sha2` rlibs. It adds no Cargo dependency graph or native linker dependency. Signature verification uses the exact pinned OpenSSL executable on public Ed25519 keys only. It is mandatory to run the explicit RFC8032 positive and altered-message negative test against those actual bytes; a source parse does not qualify the backend.

## Owner build and seal sequence

`prepare.py` is an inert source/recipe formatter. Importing it performs no host query or mutation. `source_check()` compares only repository text. `build_recipe(ACTUAL_OPENSSL_SHA256)` returns four exact command vectors, source/include bindings, three rlib pins and the compiler pin:

1. Build the native test executable with dep-info.
2. Run all **14 ordinary tests** serially; the backend test is expected to be ignored in this pass.
3. Run `tests::pinned_openssl_ed25519_positive_and_negative` explicitly with `--exact --ignored --test-threads=1` and the separately bound `E229_DIAGNOSTIC_OPENSSL_SHA256`.
4. Build the normal actor with dep-info.

All native tests and builds remain **unrun** here. Root supplies a separate actual compiler admission, bounded build, exact depfile/source reconciliation, artifact hash, PID1 success and physical drain. The build receipt path is `/var/lib/jetstreamer/horizon229-98997265-diagnostic-ab-build-dec13-v1/accepted-build.json`. Ordinary tests are synthetic and do not open a journal or network connection. The sole explicit backend test creates only public RFC8032 data in the compiler's private `/tmp`; it does not access campaign payload or credentials.

Root seals the verified normal artifact as `diagnostic-ab` under `/var/lib/jetstreamer/horizon229-98997265-diagnostic-ab-dec13-v1` with the approved Rust deployment sealer. Keep the exact source/checkpoint review and actor identities in the actual sealer plan and controller. Preserve failed and unused generations. `prepare.py` does not stage, seal or start anything.

## Admission and inert release contract

The root-controlled admission retains the existing shared lock, fresh native census, post-E229 fitter, source publication/capability checks, exact incumbent revalidation and report deadline. `prepare.admission(...)` merely formats root-supplied **actual** binary acceptance, asset hashes, reporting and full-fit references, source revision and the provisioned output directory's device/inode. It does not verify those receipts, reserve capacity or grant authority. Root must complete those checks before creating its immutable `admission.json`.

Create an empty, root-owned **0700** `output` directory and record its actual device/inode after provisioning; it is the only writable persistent path. The actor checks the open directory FD and path before and after every exclusive `openat` write, fsyncs each file and directory, and refuses nonempty or replaced directories. It never retries a previous generation.

Use the exact service properties from `prepare.properties()` and this command:

```text
/var/lib/jetstreamer/horizon229-98997265-diagnostic-ab-dec13-v1/diagnostic-ab capture ACTUAL_ADMISSION_SHA256
```

The actor waits inertly for at most 15 seconds for root's `launch.ready`. Root first verifies this exact native image, PID, start ticks, invocation, cgroup, service properties, namespace and unchanged incumbents under the fit lock. Re-run the post-E229 confirmation before release. Write `launch.json` using `prepare.permit(...)`, fsync it immutable, then write the empty immutable marker last. The permit must bind the actual admission SHA, unit, invocation, PID/start ticks, actual service start, release time and expiry. Expiry is at most service start +90 seconds and leaves 150 seconds before the next reporting cut. A late startup is refused. Root's release must be within five seconds when the actor checks it.

The actor independently checks its current boot, cgroup, PID/start ticks, invocation, exact CPU affinity, memory/swap cgroup envelope, normal executable hash, fixed metadata, and immutable permit. Runtime tools execute through held, hash-checked file descriptors with the recorded argv[0], cleared environment and before/after inode checks. No shell interprets a command. Root retains responsibility for checking all declared systemd sandbox properties and actual completed service/child/cgroup drain; stdout alone is not an acceptance receipt.

## Exact operations and refusals

**A.** One `journalctl` query seeks directly to `1797199609.572874` through `1797199669.629464` UTC epoch seconds. It filters the exact old boot, invocation `2402d10cd5884ddcb55eb3f7ce3473d3`, old service and only the matching signature error or `bank_slot=98997265` trace. `--all --output=json` avoids field abbreviation; there is no tail/line truncation or follow. The native reader limits raw stdout to 2 MiB, stderr to 32 KiB, 64 complete JSON rows and 15 seconds. Overflow, incomplete records, command error or timeout is a refusal, never a truncated success. Each row must retain exact boot/invocation/unit/cgroup/UID/cursor/time identity. One canonical parent row must match the recorded cause's exact cursor/time, signature message, parent PID and image. Duplicate parent messages with distinct cursors remain evidence, not independent witnesses. Worker rows must identify the recorded runtime-copy path and actual PID; the first guarded PID is not substituted for later identity.

**B.** Only after A succeeds, the actor fsyncs the exact request and intent before creating a network client process. URL is exclusively `https://api.mainnet-beta.solana.com`, method is `getTransaction`, commitment `finalized`, encoding `base64`, version cap zero and signature is the exact recorded `4hMS9S...LaRus7Y`. `curl -q` disables user configuration, its environment is cleared, proxies are explicitly disabled, redirects/retries are zero, TLS verification remains enabled, and no credentials or authorization headers are supplied. There is one request with a 20-second curl limit and 21-second independent child limit. Capture retains unmodified curl stdout (HTTP header representation plus decoded transfer body), stderr, status and limits. This is not a raw TLS packet capture. Headers are capped at 16 KiB and body at 256 KiB. HTTP refusal/redirect, RPC error/null, wrong slot/signature, nonlegacy encoding, oversized/incomplete response or insufficient remaining time stops processing without retry.

The parser rejects noncanonical compact lengths/base64, invalid key/instruction indices, trailing bytes and malformed headers. It verifies every Ed25519 signature against the unchanged message through the qualified OpenSSL backend, each within two seconds. It records every actual program ID and the instruction data. Direct Vote/VoteSwitch decoding is attempted only when instruction zero actually names the Vote program. A valid foreign program is reported without interpreting its Custom(2). The exact source response, signed wire, public verification inputs/results and original journal rows are retained.

All partial outputs survive refusal. `refusal.json` records the failed gate when an output directory has already been accepted. Unused/nonempty directory, startup or identity failures are reported by nonzero process exit before any new operation. Do not restart automatically; root must inspect the exact failed gate. Successful `capture.json` is evidence collection only and still denies causal proof, signature-to-trace attribution, repair selection, source qualification, replay, phases C/D and publication.

## Offline preparation evidence

Fourteen Python tests passed on synthetic formatter/contract inputs: exact source/role pins, all resource bounds, forbidden tool/image substitution, missing assets/digests, foreign compiler, output identity, deadline boundaries, exact single request, immutable permit bounds, explicit backend negative selection and absence of Python operational I/O. Rust 2024 parsing/format checking passed. The 14 native tests plus the separately selected cryptographic backend test remain uncompiled and unrun. No actual journal, RPC, credentials, build cache, payload/index or runtime trace was read; no service, lock, staging, deployment or push occurred.
