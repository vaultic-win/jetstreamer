# Epoch 266 retained replay through 115167580

Build the three controls from the private revision. Publish its restored
descendant only after merging the existing shared history. The build operators in
`epoch266_115167580_controls` check the exact private and restored revisions,
the eight source mappings, sixteen older copies, and the E212 and E230
compiler records. The retained E264 startup3 producer still uses its original
collector. Its new dispatcher is selected by its own unit link. Install that
dispatcher separately.

The predecessor verified all 27,990 positions and its 21,683-position overlap.
This route replays 33,847 positions and requires a fresh full proof plus a
strict comparison over the entire 27,990-position prefix.
The initial restored Bank, four earlier checkpoints, and the 115161723 seam
retain all ten checkpoint fields. The raw prefix spans
`[188195934302, 188292340613)`. The historical and restored Bank write cursors
are intentionally distinct. No cursor adjustment or normalized join is allowed.

The recorded negative fixture checks six read-only mounts and the kernel
denial on the worker source. The positive fixture checks the guarded copy,
zero protocol frames, and an EOF exit. Both used a single replay thread.
The production plan keeps the predecessor's six-thread settings and repeats
the guarded copy before the real node can start. Neither fixture is replay
or full proof of history.

The proposed producer uses physical cores 56–61, guard 62 and terminal
watcher 63, with siblings 120–127 excluded. The 192 GiB producer, 1 GiB
guard, 2 GiB watcher and 512 MiB startup controller share a 208 GiB tree
budget plus 10 GiB sampling and 128 MiB receipts. The independent verifier
takes 56–57 after turnover, 5 GiB memory and 64 MiB evidence, with 1,420 s
for full verification and 2,700 s for strict comparison within 4,800 s.
A fresh full admission is required before either workload. Preserve earlier
replay and verification records in place.
