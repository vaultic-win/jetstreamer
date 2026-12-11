# Bank98984299 worker qualification

This prepares an isolated candidate compiler. It does not establish the one-leaf Bank cause or admit a replay. The original worker, all prior signed bindings, failed evidence, and healthy producers are retained.

The compiler source is frozen at `3c360020c1d0fcaa05cb3526dc0708186d40b377`. Operator source publication is a separate prerequisite: root must merge the final operator commit into `origin/account-updates`, verify remote containment and current native compiled-source equality, then use an actual completed observation to bind the next reporting deadline.

Use the exact 212-aware native release:

`/var/lib/jetstreamer/horizon212-91642648-recovered-controls-native-build-dec11-v1/native-roster-release.json`

SHA-256 `2aae9121f4fbe63ded4aae42cb1982b199624b9baa0e2e36815cc0abe843330d`.

Root runs `prepare.py --native-release PATH SHA --report-completion ACTUAL_PATH ACTUAL_SHA --stage FRESH_ABSOLUTE_METADATA_DIRECTORY --seal`. This performs only publication/donor metadata checks and Rust sealing. It emits the concrete commands:

- `/usr/bin/python3 -IB /var/lib/jetstreamer/horizon229-98984299-worker-build-dec11-v1/controls/launch.py run`
- After actual successful PID1 drain: `/usr/bin/python3 -IB /var/lib/jetstreamer/horizon229-98984299-worker-build-dec11-v1/controls/finish.py finish`

Both are root actions. Launch takes a fresh native census and fit under the shared lock. Finish independently proves actual compiler drain, checks all eleven test results and the retained candidate executable, takes a new custody fit, Rust-seals the handback and drains the exact output tmpfs. No parent may consume a worker before `worker-drain.json` exists and passes its full binding.

The inherited envelope is CPU30–31 (siblings94–95), 24GiB noswap, 8GiB private work tmpfs within that RAM, an additional64MiB output tmpfs, and64MiB persistent evidence. The hard compiler limit remains900seconds; admission requires an additional180seconds before the next observation. The original six-test worker took633.108seconds. The additional feature/test compilation cost is unmeasured; the limit remains binding. Do not infer a successful build or enlarge the window from this preparation.

The recipe contains twelve commands and eleven tests. It first runs the runtime library selector in an exact test-only workspace overlay. Original runtime source is unchanged. The overlay adds the excluded runtime as a workspace member and adds only `solana-noop-program1.6.20` at the existing pinned Solana revision to the lock, plus the runtime's declared dev-dependency edges. Every original lock record is otherwise equal. Cargo1.51 metadata resolution with `--offline --locked` proved the exact runtime feature/dev dependencies resolve; no compiler or target directory was produced.

After that first test, the actor restores the original Git workspace manifest and lock and rehashes every source blob. It runs the predecessor-feature nonselection test, then builds the final candidate, runs the five retained candidate tests, three new candidate tests, and the retained framed stdio test. The final binary digest must still equal the digest recorded immediately after the candidate build. Test counts come only from eleven exact one-passed test outputs; compile commands are not counted.

`test_metadata.py` checks the command contract, failure mutations, test-only dependency changes, source roundtrip and deadline boundaries without executing a compiler or inspecting live resource state.
