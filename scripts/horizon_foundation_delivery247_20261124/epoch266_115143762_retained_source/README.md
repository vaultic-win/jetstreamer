# Retained source candidate ending at slot 115143762

This preparation reuses the already held epoch-266 bootstrap at slot 115133733.
The Rust validator is `tools/horizon257-source-profile/src/bin/epoch266_115143762_retained_source.rs`.
It consumes the exact immutable packet with SHA-256
`653a319e32887f72d669d59cb0d049d100540eca7c0e0eb5efc596d2c5de383d`.

The complete proposed replay records 10029 positions (7400 blocks, 2629 skips),
115133734–115143762. Its first 5283 positions reproduce the verified predecessor;
all record fields and all ten checkpoint fields must match in the independent
strict comparator. The new disjoint interval is 115139017–115143762, 4746 positions
(3400 blocks, 1346 skips). The source candidate records from 115133734 so the
strict comparator has the complete overlap. The packet's `recorded_first` denotes
the disjoint segment boundary; it is not a runtime recording instruction.

The cold bootstrap cursor is 188195934302 with write count zero. The predecessor's
warm reference at that same slot is 188191376711/write count 1559, and its later seam
is 188211659243/write count 2793. The historical difference 4557591 is evidence only;
no cursor normalization, skipped record comparison or reduced checkpoint gate is
allowed.

The validator reads only bounded metadata and the retained 5,184,000-byte slot table.
It checks the existing terminal/full-PoH/drain/cold-Bank/custody receipts, the prior
4000-block slot list, and the root's existing 19 finalized RPC pages and 3 headers.
It stats the two closed outputs and six held profile inputs without opening their
payloads. Metadata bytes and original inode fingerprints, then all held identities,
are rechecked immediately before an exclusive candidate write.

Target snapshot 115143762 accounts hash FGGSPiTbwXNWZS9ZBrx1NJuMRZnpe3gu3GqYVf88GXYo,
generation 1641767236269473, is from a retained historical NY5 listing. This work
makes no fresh metadata authentication claim. The accepted bootstrap custody and
prior cold Bank apply to the retained 115133733 input only. Root must resolve the
terminal-checkpoint provenance gate before new admission; it must not silently
promote cached metadata to fresh authority.

The accepted generic parent 74025876 and worker 763f1aff are reuse candidates.
Historical parent 6763de72's compiled `QualificationPlan` accepts an explicit
bootstrap/end-slot within the target epoch or immediate verification tail; this
is source evidence, not a new-scope runtime test. New namespace/noexec evidence,
actual cold ten-field replay attestation, source publication, accepted controls,
fresh resource fit, protected replay, full 10029-position PoH and strict 5283-position
overlap remain required. The predecessor guard's failed exit after producer closure
is retained accurately, alongside the genuine accepted producer/guard drain.

Ten focused Rust tests are supplied. The preparation runs only rustfmt/static
metadata checks. Root owns bounded test compilation, actual source execution,
publication, resource fitting and all runtime or transfer actions. The compiler
recipe uses the existing Rust 1.98/anyhow/serde_json/sha2 donor without xxhash, two
physical CPUs selected by root, 1 GiB noswap, 128 MiB persistent growth and 120s maximum.
No CPU reservation or compiler admission is made by this source work.
