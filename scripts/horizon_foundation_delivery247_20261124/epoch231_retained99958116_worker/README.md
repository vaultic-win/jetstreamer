# Epoch 231 worker through 99,958,116

This additive operator is source-only until the controlling conversation publishes
and qualifies it. The private worker BUILD is
`43f84c29889102144895948481056aea80bd9ab5`, descended from
`3ff0969e0dac897765f4673e6d13fd9b2415e73a`. Three canonical worker files are
restored to that base in the publication descendant. Their exact compiler bytes
remain in `compiled-inputs/` and `source-lineage.json` binds both versions.
All 291 materialized source files are pinned to the private BUILD; current
published source must match each original or its explicitly declared copy.
No existing feature or accepted original file is replaced by publication.

The new feature is `epoch231-retained-99958116`. It retains the bootstrap
99,919,374 and accepts entries 99,919,375 through 99,958,116 inclusive.
The predecessor feature remains `epoch231-retained-99950049` with its old
upper boundary. The accepted source proposal is 42f3a8e8; its source build is
827ec6a2. Both full digests and the root-accepted strict recovery composite
are pinned in the lineage and checked again before preparation/admission.
No new snapshot payload is needed. Worker compilation alone does not qualify
the parent, restore namespace, replay, output or publication.

Use only the accepted CPU controls 445efa30 / d5e78610 and release 97a34607.
The adapter verifies all nine build histories, 836 restored source paths,
138 native tests, 53 fleet tests and 99 registry prerequisites. A genuine
matching completed v1007+ observation and a fresh native full-roster fit are
required, preserving E256 delivery, E266, E212 and every other owner. The
compiler proposal is CPUs 6–7, excluding SMT siblings 70–71, 24 GiB no-swap
cgroup including 8 GiB tmpfs, plus 64 MiB handback and 64 MiB persistent
evidence. No resources are reserved. E229 on 0–3 and E230 fixtures on 38–39
retain priority. The historical donor uses a 1000-second compiler maximum
and separate 180-second custody window. Start with more than 1180 seconds
remaining before the next report. A timeout is a failed generation.

The five exact Cargo commands retain four mandatory native tests. The
production binary is copied aside immediately after its build. The final
stdio fixture receives that retained executable through
JETSTREAMER_WORKER_TEST_EXECUTABLE; a Cargo test companion cannot replace it.
Keep the prior successful donor, all failures and all installed kits intact.

## Controller commands

Use the published checkout containing this directory, preserving the private
BUILD Git object. OP points to this directory. R and RH identify the genuine
current completion. The preparation command seals metadata; the next command
performs the fresh fit and starts the compiler. Run each separately.

```sh
OP="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch231_retained99958116_worker"
N=/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/native-roster-release.json
NH=97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB "$OP/prepare.py"  --revision 43f84c29889102144895948481056aea80bd9ab5  --native-release "$N" "$NH" --report-completion "$R" "$RH"  --stage /home/ubuntu/.jetstreamer-private/231-99958116-worker-preparation-v1 --seal
```

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB /var/lib/jetstreamer/horizon231-99958116-retained-worker-build-dec12-v1/controls/launch.py run "$R" "$RH"
```

After actual PID1 success and cgroup drain, independently verify the exact
retained executable and all test transcripts, seal handback, unmount its tmpfs
and record worker-drain.json. This supplies the required parent input.

```sh
sudo -n --preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND /usr/bin/python3 -IB /var/lib/jetstreamer/horizon231-99958116-retained-worker-build-dec12-v1/controls/finish.py finish
```

## Offline checks

```sh
sudo -n /usr/bin/python3 -IB "$OP/test_metadata.py"
sudo -n /usr/bin/python3 -IB "$OP/test_artifact_custody.py"
```

These tests use source blobs, named historical JSON, temporary synthetic files
and in-memory receipts. Native worker tests and the compiler remain unexecuted
until the root controller admits the actual qualification.
