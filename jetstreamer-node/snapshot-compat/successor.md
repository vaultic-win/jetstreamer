# E1001 historical replay

Use the [isolated proof build](proof/README.md) with
`JETSTREAMER_ROOTED_E1001=1` for this producer only. It requires the same
rooted snapshot, sBPF, vote and proof overlays. Its profile is
`jetstreamer-node/0.9.0/old-faithful-to-horizon-v2-rooted-snapshot-v1-sbpf-v3-vote-v1-proof-v1-e1001@<revision>`.
Omit the variable for E1000.

The supervisor pins object generation `1784043085614708`. The node requires
`snapshot-432431795-4Sq4YNvRmGiMAFwPFMazvapEDv6bh5xjhp4VRHaxRVZC.tar.zst`
at 108,358,906,929 bytes. The layout remains unconfirmed until inspection.
`--probe-rooted-snapshot` checks the file identity and retired Bank header
only. Replay checks both again and requires full rooted restore and hash
verification.

The restored Bank must have slot 432431795, epoch 1000 and vote maps for
epochs 1000 and 1001. Replay must cross from 432431999 to 432432000 and
stay below 432864000. Restore and the opening Bank both require the prior
runtime activations and the stored SIMD-0406 activation at 432000000.
The E1001 image stops on the first committed status mismatch. A simulated
retry cannot correct account updates already recorded for a batch.
