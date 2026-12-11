# Epoch 212 helper terminal admission v4

The actual v2 first rustc command succeeded but its dep-info assertion compared
lexical include_bytes `../../../../` spelling with canonical source paths. The
runtime helper remains aa6f2584 / SHA7f9d5651 with recursion_limit256. No Rust
semantics, dependency, feature, compiler vector, test selector or resource changes.

The shared production depinfo.py predicate resolves only paths lexically rooted
inside the frozen source checkout. It rejects escape-and-return traversals,
symlink components, missing/foreign/duplicate dependencies, nonregular files,
hardlinks, inode/metadata/hash drift and changes while hashing. Accepted lexical
spellings retain exact canonical paths, nine metadata fields and SHA-256. Both
build.py and verify-drain.py run the same predicate; receipts retain raw dep-info,
lexical names, canonical names and exact identity proofs.

New canonical kit/service are runtime-build-dec11-v4. The actual231 v4 native
bb76c85f remains pinned. Failed v1/v2 kits and evidence remain untouched.
Root publishes the operator source, runs metadata prepare.py with a new stage,
seals and admits only when the fresh fit succeeds. Source and operator checkouts
remain frozen. Ten normal and two separately invoked actual Rust tests are still
mandatory. No parent/worker rebuild or repeated fixture is required.

The supplemental policy is deliberately scoped to the actual retained231 route plus
legacy253/256 (either may later be absent). Other flat-owner/guard/control shapes
fail closed until separately qualified. Exact native reserve arithmetic is checked:
host10% + pending suffix +8GiB delivery guard allowance +1GiB per live replay
+2GiB retained231 terminal. Required hard/remaining totals must reconcile with all
flat-owner caps/current bytes. The terminal cap must equal2GiB; a changed cap is
rejected, never silently credited or charged twice. Existing fit margins are untouched.
