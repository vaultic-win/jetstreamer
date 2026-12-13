# Epoch 229 parent and worker through slot 99,001,853

Keep the private source at `020072ed000f238993ace34744ea21f4d6ef6195` in the
detached `foundation229-core-99001853-v1019-dec12` checkout. Merge the restored
head containing this directory with both parents intact. Only the restored
history is eligible for shared publication. It retains every existing path at
`6ec447441`. The source map binds the 1,014 distinct inputs of both compilers.
The bridge records thirteen paths, including five earlier literal copies, the
seven changed build inputs and the original E212 presence source. This keeps
the deployed current E212 source intact.

Run the source checks as the checkout owner, supplying a local, full restored
revision. The closed checks require access only to 27 named small JSON documents
and the checked source. All tests accept the previous failed postexit guard only
with its authenticated successful producer and independent proof chain.

```sh
D=scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_parent_worker
/usr/bin/python3 -IB "$D/check_source.py" "$RESTORED_REV"
/usr/bin/python3 -IB "$D/test_source.py" Source -v
sudo -n /usr/bin/python3 -IB "$D/check_closed.py"
sudo -n /usr/bin/python3 -IB "$D/test_source.py" --closed Closed -v
```

The worker extends the sixth feature unchanged except for the terminal limit.
The 21 exact signed messages and lock indices remain fixed. Six fall within
this replay and zero occur in the extension. The parent requires all four
snapshot hashes in `epoch-hashes.txt` and all ten fields at 98,986,209 and
98,994,104 in order. The parent build requires the actual accepted successor
worker digest via `JETSTREAMER_EPOCH229_99001853_WORKER_SHA256`. The old
digest and malformed values fail the build.

| Scope | Positions | Blocks | Skips |
| --- | ---: | ---: | ---: |
| Prior strict comparison | 7,741 | 7,200 | 541 |
| Required new strict comparison | 15,636 | 14,500 | 1,136 |
| Disjoint extension | 7,749 | 7,300 | 449 |
| Required full replay | 23,385 | 21,800 | 1,585 |

The new strict prefix starts at 98,978,469, ends at 98,994,104 and must
preserve raw write versions from 114826385320 inclusive to 114874997569
exclusive. Full replay continues to 99,001,853. Keep all six causal proofs,
including the signed votes and controlled one-leaf reconstructions. The source
proposal is `2affaee6` with acceptance `936781b4`. It grants no admission,
transfer, strict-comparison result or publication.

The inert recipes use CPUs 0 and 1 with physical siblings 64 and 65 clear and
two Cargo jobs. The worker retains all prior selectors and adds a registry test
before the final retained-binary stdio test, totaling 26 tests. The parent keeps
the three previous tests and adds two boundary and checkpoint tests. Its
capability is `--epoch229-retained-99001853-capability`. The previous builds
used four cores and took approximately 1,174 and 820 seconds from launch
receipt to PID 1 success. The proposed 1,440 and 1,200 second ceilings need
separate current fits and 180 seconds for custody. No CPU, RAM or disk has
been reserved. A live compiler requires independent admission controls. Later
steps require a fresh namespace and copied-worker proof, consumer controls and
independent full and strict verification.
