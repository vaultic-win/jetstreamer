# E230 verifier dispatch after E212 starts

This operator prepares the native and fleet build inputs for dispatch only. It leaves the E230 replay, historical dispatcher, verification worker, collector, E212 inputs and E253 uploader unchanged. Source review by itself establishes no build, admission, service transition or publication.

## Inputs

Use the reviewed private tree at 2673bd68dc1cfee20e3746b69d92e83c748755e4. Retain its restored descendant 02bef22951c00085f2106286f0b4a2aecb2d6da5, the E212 restored revision 985ced9abacd882aa8fc4c256f1cefef150ba65a and this operator in the published history. The two restored revisions have separate branch ancestry. Merge the restored branches and retain their original revisions. Do not move the private compiler checkout or replace the canonical routing files with private variants.

The previous E212 native and fleet controls and the full E212 collector are checked against the earlier E253 delivery and collector source maps. The qualified E212 roster dd81c4e8 remains the exact admission donor for both builds. The dispatcher adds one source file and changes the private verification registry only. All eight published canonical paths, prior aliases, the new exact registry copy and the unchanged E212 collector are checked against the current tip. The new native selector raises the explicit registry count from 146 to 147. The expected compiled counts are 330 native and 703 fleet inputs. Prior command vectors, features, dependent hashes, executed test requirements and their full transcripts remain required.

## Root sequence

Execute from the fixed operator checkout after the reviewed branch is published and an admission window is available. The review and tests can run offline. The prepare action checks the remote head, all source mappings and the approved digest before writing the inert inputs to a new audit directory.

```sh
W=/home/ubuntu/.jetstreamer-private
K=$W/foundation230-after212-kits-v1019-dec12/scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_after212_controls
A=$W/queue-audit-20261210.vrXfEf6g/230-99698428-after212-controls-v1019-dec12-v1
sudo -n /usr/bin/python3 -IB "$K/test_prepare.py" -v
sudo -n /usr/bin/python3 -IB "$K/prepare.py" review
sudo -n /usr/bin/python3 -IB "$K/prepare.py" prepare 823b989ae93d2d205ab4e9330a75a0121ff86b0a5531d217b3a0a5bdfa168f3a
sudo -n /usr/bin/python3 -IB "$A/seal-kits.py"
```

The reviewed prepared-kits.json digest is 416f7f57ce1b8d31684ea6b20ac74c90803026c46265fef55d6440c465de9ada. The joint-review.json digest is 0a55dc489f6d32baf8a9a53f80bdd198c4698d70a6023014dc2e09ae62091554. The sealing script digest is 3a5da162eab60b54cb06a24e0afbffb60cb6e26c72dcc624f69a0bc7ae839684. The serial qualifier digest is c231a4391d5e7c964046bcc5e1a300144e02536c2a71ecd6eea671ad587630a6.

Release only when the fresh roster and all actual owners can be accounted for. E253 delivery on CPUs 48 through 51, E230 and any E212 producer and guards must remain accounted for. CPUs 8 through 11 and their siblings 72 through 75 must be free. Each fresh fit retains 6 GiB of memory with no swap, an in-memory temporary directory limited to 1 GiB within the service allowance, and 128 MiB persistent storage. The native maximum is 180 seconds. The fleet maximum is 240 seconds. Coordinate report timing and any automatic verifier handoff before each admission.

```sh
sudo -n /usr/bin/python3 -IB "$A/qualify.py" native fleet
```

The same command can be split into native and fleet calls. Fleet requires the actual successful native invocation, drain, tests and release. An interrupted attempt with an existing admission needs separate evidence review. Preserve all artifacts from failed attempts. Never run the generated build or admit script separately.

Both successful receipts and their published source equivalence are inputs for the separate E230 transition. This command does not install the new dispatcher, change any active service, run the verifier or create a new producer.
