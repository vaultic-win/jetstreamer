# Epoch 229 parent source-watch verifier repair

The actual parent compiler `b633715f0a8849bf92fb172cdae1298a` completed successfully.
Its original independent verifier stopped at `.git/HEAD` after artifact readback,
because a linked worktree has a `.git` file and the Cargo depfile contains five
build-script watches rather than five additional regular source files.

This replacement runs from the new immutable package
`/var/lib/jetstreamer/horizon229-98981869-parent-source-watch-verifier-dec11-v1`.
It leaves the original compiler kit, controls, artifacts, source and refusal
receipt untouched. The original verifier SHA258600cc and refusal SHA7522fdf7 are
pinned. The exact 203-path depfile SHA c5b8e933 is required, as is the actual b633
invocation. The existing compiler success, drain, source manifest, Cargo artifact,
three native tests, capability probes and output checks remain byte-equivalent.
The output is still the absent original `verified-drain.json`, created without
overwrite, using its original schema.

The new helper validates every one of the198 regular dependencies against the
frozen source map. It admits exactly three directory watches and two Git watches.
For each directory it checks the revision tree, complete tracked file/index
coverage, every tracked blob against the pinned Git object, and all relevant
registered source hashes. The worktree must be clean at the exact detached
revision. For `.git/HEAD` and `.git/index` it requires the literal watch paths to
remain absent, resolves the actual linked-worktree Git directory through both Git
and its pointer/backlink, hashes its real HEAD/index and rechecks their identities.
Unknown, duplicate, foreign and noncanonical dependencies are rejected; only the
six exact Cargo build-script watch spellings also permit their known crate-relative
form. Three additional exact include spellings observed in the actual depfile are
allowlisted: the protocol-current include of protocol-schema, and the two signed
98979572/98979573 fixtures included from called_program_demotion. Their canonical
destinations remain registered regular files with unchanged full hash checks.
Other spellings that normalize to the same file are rejected.

At authorized execution the replacement selects the single actual node
`build-script-executed` event from the already-read Cargo stream, validates its
hashed output-directory path and reads the sibling `output` from the closed
image. It verifies exactly six emitted `rerun-if-changed` lines and the precise
compiled revision, then records that output hash. This source preparation has not
read the image. The same complete source/watch validation repeats immediately
before writing the final receipt. New fields preserve the original verifier and
refusal references and add directory tree, tracked-coverage and Git-watch bindings.

Twelve source/metadata tests exercise real source-tree/Git metadata using a clearly
synthetic198-path inventory plus mutation cases. They do not claim the actual
Cargo depfile has been accepted. Production always reads and verifies its exact
recorded c5b8e933 depfile during root-owned independent revalidation. No compiler,
node, image, resource census, service or remote calls are made by these tests.

Root owns source publication, Rust sealing and execution:

```sh
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon229-98981869-parent-source-watch-verifier-dec11-v1/verify-drain.py
```

This repeats independent readback and never recompiles or copies the parent.
It grants no replay, namespace or Bank authority.
