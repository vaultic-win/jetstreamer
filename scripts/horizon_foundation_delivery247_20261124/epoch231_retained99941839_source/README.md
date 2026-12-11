# Epoch 231 retained-source compiler

This is a narrow adaptation of the accepted epoch 264 source compiler lifecycle.
The live resource fitter is unchanged. It binds current native release `6d66ce38`,
the actual accepted report supplied by root, all current owners and guards, held
receiver RAM and the exact source revision published on `account-updates`.
Preparation does not run a census, compiler, replay or transfer.

Root first publishes the source and controls, selects a clean checkout at that
revision and runs `prepare.py --revision REV --report-completion PATH SHA256
--stage NEW_ABSOLUTE_STAGE --seal`. The command uses the Rust deployment sealer,
creates one empty output directory and checks the exact sealed package. It never
starts the compiler. Without `--seal`, it emits only the concrete deployment plan.

The emitted `admit.py run` command independently checks publication, the accepted
native artifact and actual drain, the latest supplied report window and a fresh
full host fit before launching. Proposed CPUs are 30–31, with their SMT siblings
excluded from other owners. The envelope is 1 GiB noswap, including its 1 GiB
private `/tmp`, plus 128 MiB persistent output. The hard compiler limit is 120
seconds; admission needs another 60 seconds before the next reporting deadline.
No resource is reserved by these files.

Two offline Rust commands build the tests and source validator with pinned rustc
1.98 and the three exact accepted rlibs. Two normal tests and the ignored actual
predecessor/metadata fixture must execute. The production Rust validator then
checks the genuine closed predecessor and single-copy snapshot identities and
writes the actual source candidate; Python never fabricates the source packet.

After actual PID1 success and complete cgroup drain, root runs `finish.py finish`.
It verifies all command/test results and seals the Rust candidate at
`/var/lib/jetstreamer/horizon231-99941839-retained-static-dec11-v1/source.json`.
The candidate still denies replay, namespace and publication authority. Accepted
build and source-seal receipts are separate from future worker, parent, namespace,
full 22,465-position PoH and strict 15,114-position overlap qualification.

`test_metadata.py` runs pure contract checks. Neither those tests nor this
preparation establish a successful Rust build. Healthy 212/253/256 and root's
currently running parent229 remain untouched.
