# E266 CPU correction: producer release with retained verifier

This additive operator package uses the accepted CPU-corrected native/fleet pair for the producer, exact quote, live census and terminal collection. It retains the independently installed original verifier scope and its original qualified native image. The dispatcher performs its original terminal, producer, watcher and guard/timer drain checks before requesting its own fresh full-roster census. A future owner unknown to that retained image remains a real gate; no owner checks or fit requirements are bypassed.

No existing runtime member, verifier member, installation, original source, artifact or seal is replaced. Root seals the new launcher directory and publishes a new hash-named producer dispatch release into the original runtime state. Both original and corrected source maps are checked independently against the shared tip. The original collector and reader stay bound to their authentic acceptances.

The new launch registration and admission include `dispatch_release` and `private_verification_installed`. The existing terminal watcher continues to bind the original verifier scope. Consumers can use those exact references to report the corrected producer and retained verifier separately.

After publishing this additive commit, run the source `rollover.py` using `/usr/bin/python3 -IB` as root:

```
rollover.py prepare 97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3 d5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f OPERATOR_REVISION NEW_PRIVATE_STAGE
rollover.py activate NEW_PRIVATE_STAGE PREPARED_ROLLOVER_SHA256
```

Prepare validates authentic accepted controls, native registry and physical-drain receipts, source publication, both source maps and original verifier installation. It renders inert launcher and release metadata. Activate requires the exact prepared digest and unused producer and verifier state, uses the existing native Rust sealer, validates its receipt, publishes the new release, verifies both installed dispatch units and runs the unchanged scope negatives. It does not start a producer or take a capacity census.

Activation returns the exact `quote_command` and guarded `command`. Root runs the quote, then the guarded launcher; launch takes a fresh full fit under its existing cycle lock. The release handoff is `/var/lib/jetstreamer/horizon266-115161723-retained-cpuquote-launcher-dec12-v2/qualified-controls-handoff.json`.

Offline test command:

```
/usr/bin/python3 -IB test_rollover.py
```

Ten tests check real metadata and Git source mappings, retained receipt/profile/collector mutations, original compiled verifier identity, physical-drain ordering and exact AST equality of operational launcher functions. `start` differs only by the two provenance bindings. Tests neither hash executable payloads nor probe or operate services.
