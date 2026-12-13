# Epoch 227 guard for the fourth qualification attempt

The third guard passed its compiler and drain checks. The subsequent restricted bootstrap could not inspect PID 1’s mount namespace. It exited before readiness or guard release. Check both immutable receipts and both physical drain observations before preparing this attempt.

This package gives the fourth attempt distinct service, host, compiler and receipt paths. It retains the previous three guard routes, the original worker-visible path and the existing private mount and alias checks. The controller provides the host namespace identity to the separately qualified bootstrap. No additional capability is needed by the restricted actor.

Use the verified E212 controls and failed-startup handoff, the E264 dispatcher installation and a compatible current observation. The fitter requires exact E253 staged ownership or a verified completion and rejects a new E212 production registration. The compiler uses CPUs 38–39 and excludes their siblings. It has 4 GiB of RAM including 512 MiB of tmpfs, zero swap, 128 MiB of output growth, 180 seconds of execution and 90 seconds of reporting headroom. Test expectations are 19 exact selectors, then 99 passing tests and one historical ignored test.

Run the offline checks in this directory.

    sudo -n /usr/bin/python3 -IB test_v4.py
    sudo -n /usr/bin/python3 -IB test_inhibited.py

From a clean published checkout, review the aggregate against the actual inputs, then seal the identical package in a fresh stage.

    sudo -n /usr/bin/python3 -IB prepare.py review --revision "$REV" --qualified "$QUALIFIED" --dispatch "$DISPATCH" --handoff "$HANDOFF"
    sudo -n /usr/bin/python3 -IB prepare.py seal --revision "$REV" --qualified "$QUALIFIED" --dispatch "$DISPATCH" --handoff "$HANDOFF" --stage "$STAGE" --aggregate "$AGGREGATE"

Run the bounded compiler only after review.

    sudo -n --preserve-env=SSH_AUTH_SOCK /usr/bin/python3 -IB /var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v4/qualify.py run --report "$REPORT" --report-sha256 "$REPORT_SHA"

Supply the same verified completion via `--completion253` during preparation and execution if that delivery has finished. Use `collect` to reconcile an existing compiler invocation. Both isolation tests and production admission require separate evidence.
