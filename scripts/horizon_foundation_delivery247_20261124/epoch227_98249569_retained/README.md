# Retained epoch 227 through 98249569

This source prepares the guarded inert startup fixture and receipt-derived production profile. It binds actual namespace drain `e29f929a`, parent `74e1f776`, worker `a546add6`, and accepted guard `7e210577` / binary `49f0e244`. It never treats the namespace execve denial or inert fixture as a cold Bank witness.

The fixture reuses the predecessor's accepted inert executable and release protocol. It creates a fresh exact compiled ROOT only during root-owned admission, mounts the seven held inputs read-only/noexec, and starts the inert executable after the new guard proves the exact invocation and mount identities. It copies no bootstrap and never executes the historical worker. The previous namespace ROOT remains retained at its recorded custody path.

The proposed fixture uses CPU28 for its inert producer and36 for the guard, with physical siblings92/100 excluded by the unchanged complete-owner fitter. The candidate charge is512MiB producer +1GiB guard +512MiB controller and144MiB incremental ext4. Its128GiB executable noswap scratch mount is virtual capacity; physical pages remain within the inert producer's512MiB limit. Producer runtime is120s and startup deadline90s. This candidate is not an admission or reservation. Root must serialize the short fixture with other fresh fits until the exact fixture services drain.

After genuine producer PID1 success and producer/guard/timer drain, the controller publishes the actual fixture and profile. The profile proposes176GiB production RAM,1GiB guard,512MiB controller,128GiB scratch including bootstrap,16GiB archive plus80MiB HOME metadata, producer CPUs28–35,guard36,controller37. The later native/fleet qualification and production fresh fit remain required. No replay or archive publication is authorized by this package.

The full retained replay is98217356–98249569:32214positions/30300blocks/1914skips. Its required strict predecessor prefix remains24300/22800/1500 through98241655. All ten fields at all four observed checkpoints and raw112109474228..112184207586 are retained.3158681 is arithmetic only; future terminal Bank/cursor remain unknown. Full PoH and strict overlap are separate future proofs.

`prepare_startup.py --revision REV --stage NEW_STAGE --seal` is metadata-only. It requires clean published source and binds all actual receipts, source assets and input inodes before using the accepted Rust sealer. It does not create the replay ROOT or run a census/service. The resulting root-owned runtime command is:

```
sudo -n /usr/bin/python3 -IB /var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-fixture-tools-v1/startup-controller.py qualify
```

Eight metadata tests in `test_startup.py` exercise the production namespace/profile contract and reject foreign identities, missing drain/denial, worker/Bank claims, mount cardinality, missing checkpoint fields and cursor normalization. They do not execute the fixture. Source in this directory is distinct from the frozen guard compiler checkout.
