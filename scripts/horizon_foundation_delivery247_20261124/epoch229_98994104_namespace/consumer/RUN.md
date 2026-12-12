# Epoch 229 retained replay through 98,994,104

The checkout provides a fixture-dependent materializer. It uses the genuine closed 98,986,209 terminal, full PoH and drain, both finalized censuses, the accepted 98,978,468 Bank and the actual new parent/worker pair. The old and new intervals share 7,741 positions (7,200 blocks, 541 skips). The additional segment contributes 7,895 positions (7,300 blocks, 595 skips). The native terminal checks all ten values of the intermediate checkpoint and all four historical causal repairs. The independent verifier covers 15,636 positions, 14,500 blocks and 1,136 skips.

Run the source regressions on the designated Foundation host with `sudo -n env PATH="$PATH" /usr/bin/python3 -IB "$C/test_controls.py" -q`. They use genuine historical evidence, including source-page hashes, compiler drains and the immutable predecessor outputs. Fixture substitutions in the parser test apply only to a temporary layer. Rustfmt parses the generated Rust. The compiler kits execute the native tests.

## Materialize and compile

Use `C` for this consumer directory and `W` for a fresh clean checkout containing the current shared source and this generator. The four stages in the commands below must have unused, absolute paths on the campaign filesystem. `CANDIDATE` and `CANDIDATE_SHA` identify the real fixture-qualified profile. The materializer verifies the actual EACCES, all six input identities, retirement and compiler drain before writing the rendered source.

```sh
sudo -n /usr/bin/python3 -IB "$C/render.py" --source-checkout "$W" --candidate "$CANDIDATE" "$CANDIDATE_SHA" --stage "$RENDER_STAGE"
sudo -n /usr/bin/python3 -IB "$C/stage_deployment.py" --checkout "$W" --rendered "$RENDER_STAGE/rendered-sources.json" --stage "$DEPLOY_STAGE"
```

Rust-seal the runtime first and the assets second with the two immutable plan hashes printed by stage_deployment. The sealer is `/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment` with self SHA-256 `2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853`; its arguments are `PLAN --plan-sha256 DIGEST --self-sha256 SELF_DIGEST`. Review and commit the rendered source under the configured repository identity. Publish the reviewed revision, or a merge containing it with every compiled input identical.

```sh
sudo -n /usr/bin/python3 -IB "$C/prepare_kits.py" --checkout "$W" --revision "$REVISION" --stage "$KITS"
sudo -n /usr/bin/python3 -IB "$KITS/seal-kits.py"
sudo -n /usr/bin/python3 -IB "$KITS/qualify.py" native collector fleet
```

Each qualifier takes its own fresh census and prices CPUs 38–39 (siblings 102–103), 6 GiB without swap, 128 MiB ext4 and 1 GiB private tmpfs within the memory cap. The runtime limits are 180, 180 and 240 seconds. Native and collector use the accepted f68f2f1e donor. Fleet cross-checks the actual newly qualified native and its selectors before its independent admission. When a new 227 controller or verifier is active, choose a donor that accounts for that exact invocation and source before invoking the affected fit. The kit runner verifies the prior selectors, 38 new or explicitly re-exercised selections, actual PID 1 exit, physical drain, all compiled paths and each artifact digest. The normal suites retain the donor's flags and commands.

## Replay and verification

After the three actual acceptances, run the materialized `seal_dispatch.py --roster NATIVE_ACCEPTED --collector COLLECTOR_ACCEPTED --fleet FLEET_ACCEPTED --revision REVISION` under root. The release pins the compiler invocations, runtime and startup. For the actual launch run the following root-owned controller, which rechecks the live fit and previous output identities under the shared campaign lock.

```sh
sudo -n systemd-run --scope --quiet --unit=foundation229-98994104-retained-disk-startup-v1.scope --property=MemoryMax=512M --property=MemorySwapMax=0 -- /usr/bin/python3 -IB /var/lib/jetstreamer/horizon229-98994104-retained-disk-v1/launch.py launch "$DISPATCH_RELEASE_SHA"
```

Once the live cadence registration and terminal watcher exist, use the materialized `prepare_verification.py --roster NATIVE_ACCEPTED --collector COLLECTOR_ACCEPTED --fleet FLEET_ACCEPTED --revision REVISION --registration-sha REGISTRATION_SHA --producer-release-sha DISPATCH_RELEASE_SHA --stage VERIFICATION_STAGE`. Root then executes `install_verification.py PREPARED_SHA`. It binds the exact live watcher and attaches the separate PoH dispatch and collection without restarting the producer. The new source, terminal, reader, closed output and transcript bindings all travel with that producer invocation.

After the genuine full-PoH collection drain, invoke the materialized `strict_prefix.py launch DISPATCH_RELEASE_SHA` under root for the fresh-fit strict comparison. Its separate service reserves CPUs 20–21 (siblings 84–85), 6 GiB without swap and 64 MiB of evidence for at most 1,800 seconds. Run `strict_prefix.py collect DISPATCH_RELEASE_SHA` after the actual service exits. Collection binds its PID 1 success and physical drain to the same boot and service invocation. It records the decoded 7,741-position normalized-record comparison, unchanged raw cursor boundaries, predecessor and successor anchors, and the exact ten-field checkpoint. The scope authorizes private evidence only. The generated strict service belongs to the native roster while active.
