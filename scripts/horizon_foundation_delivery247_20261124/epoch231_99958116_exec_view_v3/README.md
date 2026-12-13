# Epoch 231 parent execution check, third attempt

The first preflight encountered a zombie. The second controller reached guard
startup, then refused a writable receipt. Neither attempt entered replay.
This version retains the reference checks, both failures and the original
sealed parent image. The new scope verifies the previous namespace drained,
the guarded producer stopped first, the mount placeholders remain empty
and the parent inode matches the admitted seal.

After the guard exits, open the exact new root-owned sample without following
links. Remove owner write permission on that descriptor, fsync it and check the
same inode and digest before parsing. The actor receives a separate group-readable
copy. Prior guard records and every old controller remain unchanged.

Run the isolated tests as root. Prepare from a clean published checkout.
Seal the two metadata plans before invoking the one-shot controller.
The parent must reject the argument with status 2. This test grants no
replay or publication authority.
