# Epoch 264 current producer and dispatcher

This source preserves the original V3 producer, profile `c98249c8`, collector `1bfcf5fd`,
worker scope `8cde570e`, input custody and full/strict verification. The new dispatcher
uses the combined E212/E230/E264/E266 native/fleet pair. The source map keeps all eight
canonical paths and historical copies. The combined private build must be a direct child
of `2673bd68`; its published operator tip must also contain restored `02bef229`.

Root owns all commands below. No qualification, seal, quote, installation or launch was
performed by this source task. First publish the combined restored source and this operator,
qualify the three controls with the additional native selector, then use their real receipts.

```
sudo -n /usr/bin/python3 -IB PACKAGE/prepare.py dispatch \
  --operator-revision PUBLISHED_OPERATOR_TIP --private COMBINED_PRIVATE \
  --published PUBLISHED_OPERATOR_TIP --native NATIVE_ACCEPTANCE_PATH NATIVE_SHA256 \
  --fleet FLEET_ACCEPTANCE_PATH FLEET_SHA256 \
  --native-release NATIVE_RELEASE_PATH RELEASE_SHA256 --stage FRESH_ABSOLUTE_STAGE
```

Run the returned native sealer command. With every E264 unit unused, run:

```
sudo -n /usr/bin/python3 -IB \
 /var/lib/jetstreamer/horizon264-114149276-retained-after212-dispatch-v1/install.py SCOPE_SHA256
```

The installer preserves the original dispatcher symlink inode at a distinct retained name,
changes only that inactive dispatcher link, leaves the collection link unchanged, reloads
PID 1 and records exact returned properties and readbacks. A failure never starts a worker.
The immutable original installation, scope, actor and units remain unchanged.

```
sudo -n /usr/bin/python3 -IB PACKAGE/prepare.py producer \
 --operator-revision PUBLISHED_OPERATOR_TIP --stage FRESH_ABSOLUTE_PRODUCER_STAGE
```

Run its native sealer command. Use `launch.py check RELEASE_SHA256` and `quote` first;
`launch` must use the returned 512 MiB no-swap startup scope command. It repeats the current
native focused quote, full live owner/guard/held-RAM fit and old turnover checks under the
existing cycle lock before releasing the producer. Its budget remains 484 GiB whole-tree,
10 GiB sampling, 128 MiB evidence and 147.5 GiB combined RAM, CPUs 28–35 plus siblings.

Reporting must bind the actual new registration under the original V3 runtime. The actual
watcher continues using the retained V3 collector; the new shared collector does not replace
that image. New verification dispatch receipts live in the separate after212 state, while
worker admission, full/strict results and collection remain in the original V3 verifier state.

The root's 23:17:30 native price `fa7b22bd` accepted the exact budget, with 898,870,546,432
bytes of remaining disk margin. This historical quote is not launch authority; production
uses a fresh fit. No disposition is needed on that evidence.

Offline tests: `python3 -IB PACKAGE/test_dispatch.py` and `test_operator.py`.
The new native selector is
`native262::foundation_roster::verification_handoff::tests::retained264_after212_dispatch_preserves_original_worker_and_collect`.
Its actual execution is still required in the combined native build.
