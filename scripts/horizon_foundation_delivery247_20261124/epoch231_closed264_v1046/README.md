# E231 parent admission after E264 closure

The separate controller for E231 works with the original V2 controls, V2 clone and private compiler checkout. It requires an accepted observation from v1046 or a direct descendant with the same roster and release. The seven E264 units must have no active owner, periodic guard or handoff. Both successful PID 1 cursors, the 28,173-position full pass and 20,740-position strict pass must agree with the retained E264 reconciliation. E212, E266 and the staged E253 uploader retain their existing identity checks. E253's uploader identity stays binding through reader-child transitions.

## Original materials

The controller pins the 49 sealed V2 files via roster binding `8f20e384` and deployment seal `d928523c`. It keeps private revision `4826f26f`, worker `f6dff44a`, native release `151a6008` and clone custody `f65b3bfc`. The new package contains 21 exact V2 helpers, the shared closed-E264 helper, one new parent admission script and a transition receipt. The original pricing and fitter retain CPUs 16–17, excluded siblings 80–81, the E227 projection and all memory and disk checks. The old v1045 report remains historical evidence.

Use a clean checkout of the published source commit or its containing merge. The original private compiler and operator checkouts must remain unchanged. Their locally fetched account-updates tip must agree with the remote. No previous compiler admission or output may exist.

```sh
W=/home/ubuntu/.jetstreamer-private
SRC="$W/foundation231-closed264-v1046-dec13/scripts/horizon_foundation_delivery247_20261124/epoch231_closed264_v1046"
STAGE="$W/231-99958116-parent-after264-preparation-dec13-v1"
OP=/var/lib/jetstreamer/horizon231-99958116-parent-after264-dec13-v1/parent_operator.py
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$SRC/prepare_operator.py" --stage "$STAGE" --seal
```

Preparation checks the original deployment before creating a fresh stage. The Rust sealer installs only the new sibling directory. The checked result records commands in `sealed.json`. Use the SHA-256 of the **sealed transition.json** for `TRANSITION_SHA`. A prepared receipt alone does not establish successful sealing. A sealed controller can be checked separately using the following command.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP" check "$TRANSITION_SHA"
```

## Compile, read back, then confirm

Use the current accepted completion path and digest for each admission. Both phases take fresh native censuses, repeat the review under the cycle lock and apply the unchanged V2 fit with the closed E264 binding. A different topology or control generation requires another qualification. Only start the compiler with more than 1,080 seconds left to the next observation. The first available planned cut is v1047. The sealed V2 tool runs two frozen offline Cargo commands and eight exact native tests.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP" run "$TRANSITION_SHA" "$REPORT_PATH" "$REPORT_SHA"
```

Allow the exact compiler invocation to finish. After success and physical drain, use the current accepted report and at least 180 seconds of remaining scope time, strictly before the next observation. The controller validates the archived build admission and invokes the original sealed independent verifier on the unmounted clone. The verifier checks both Cargo streams, the complete artifact set, test records, source watches and unchanged worker.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND systemd-run --scope --quiet --unit=foundation231-99958116-parent-readback-dec13-v2.scope --property=MemoryMax=1G --property=MemorySwapMax=0 --property=RuntimeMaxSec=180s -- /usr/bin/python3 -IB "$OP" readback "$TRANSITION_SHA" "$REPORT_PATH" "$REPORT_SHA"
```

After the independent scope has successfully drained, provide its genuine V2 `verified-drain.json` SHA-256. Confirmation rechecks both admissions, their respective reviews and the original compiler exit. It then executes the original V2 confirmation script, which binds the readback exit and writes the original `qualified-parent.json` schema.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP" confirm "$TRANSITION_SHA" "$DRAIN_SHA"
```

The compiler limit is 28 GiB with swap disabled for up to 900 seconds, including an 8 GiB private tmpfs. The 12 GiB clone's recorded allocation is 5,784,068,096 bytes. The compiler reserves its remaining space and 256 MiB of evidence. Readback allows 1 GiB with swap disabled and 256 MiB of evidence. No capacity is held by the source or seal. Runtime proofs, actual replay and publication remain separate.

## Offline checks

The two test files read digest-bound small metadata and source files. They do not sample live owners or use the cache image.

```sh
sudo -n /usr/bin/python3 -IB "$SRC/test_closed264.py"
sudo -n /usr/bin/python3 -IB "$SRC/test_parent_operator.py"
```
