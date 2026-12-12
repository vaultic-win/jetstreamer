# Failed epoch 230 scratch qualification

This package builds and tests the failed epoch 230 utility and allows five independent, read-only classifications. Source scope is the original 99689371 retained-v1 generation and failed IID 1d77cf51874f4131bfee8d78491abc84. A classifier receives one literal scope selected by its phase. Its accepted receipt reports candidate files, allocated leaf bytes, directory blocks and the deterministic ledger digest. Count zero bytes as retired. Retain the original and retry roots, inputs, outputs, receipts and workers.

## Source selection and qualification

Integrate this branch including ancestor 1742d7e2556e033bbe52b104ca6dd55019aed404 into account-updates and fetch the published tip. Run the preparer from the clean integrated or ancestor checkout. It checks the remote and verifies repository blobs before emitting the plan. It uses the actual accepted 266 compiler provenance for rustc 1.98 and six exact release rlibs. No Cargo dependency resolution or downloads are needed. The immutable kit includes four Rust source modules and the actor scripts. Both rustc invocations use the admitted build output as their working and output directory so the source package stays read-only. The test binary and final binary each emit dep-info against those four kit-local modules. All ten test commands are required. The final artifact is built after all ten pass.

First run the offline metadata tests. Root can prepare the dedicated no-clobber kit, then dispatch a single phase with a fresh fit:

```sh
P=/home/ubuntu/.jetstreamer-private
V=/var/lib/jetstreamer
Q=$P/foundation-reclaim230-union-v990-dec12/tools/epoch230-failed-scratch/qualification
K=$V/horizon230-99689371-original-failed-scratch-qualification-dec12-v2
N=$V/horizon266-115155416-controls-union-v989-dec12-v1-native/native-roster-release.json
NH=3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab
R=/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v989/completion.json
RH=eb1824d2d446bafd267a932163a1120b90bf0798031cabf1d10e0d2ef06e264b
sudo -n /usr/bin/python3 -IB "$Q/test_metadata.py"
sudo -n /usr/bin/python3 -IB "$Q/prepare.py" --stage "$P/epoch230-original-failed-scratch-qualification-dec12-v2" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build --release "$N" "$NH" --report "$R" "$RH"
# After the exact unit exits:
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

The supplied E266 release binds ca9ec836 (accepted build), 0f72c8dd (roster) and revision 858a99b9. Before each admission supply the **current** qualified release and the latest accepted routine completion with their actual SHA-256 values. A later release must preserve the full E266 selector union, bind current remote compiled inputs and carry actual compiler PID 1 and physical drain evidence. Report freshness uses the reviewed parent controls helper. The final locked check must leave 240 seconds for the unit and 90 seconds before the next routine cut. Serial dispatch with other unregistered actors is necessary because the existing census rejects unknown running services.

The native fitter, E227 projected-controller witness, actual owner/guard checks, held-receiver RAM and filesystem floor calculations come directly from the accepted 266/230 admission. Recheck E227 after pricing. CPUs 32–33 run the unit, with siblings 96–97 charged. Both compiler and classifier use 2 GiB RAM, zero swap, 512 MiB persistent allowance, a private 128 MiB /tmp within RAM and a 240-second limit. Candidate CPU availability is determined at actual admission. Root launches the actor while holding the cycle lock and releases the actor via an atomic gate after the lock is dropped. The classifier then independently takes the original lifecycle locks. No fit, receipt gate or resource booking is carried from one phase to the next.

The unit provides a private network, read-only home/system and a single writable phase output. All temporary Rust test directories are children of the admitted ext4 output on device 66305. Eight nominal/adversarial tests cover names, original lineage, owner/link/mode/alias conflicts, traversal, path substitution and interrupted moves. The ninth reads the genuine failed terminal/guard/control references without opening original payloads. The tenth exercises real ext4 O_TMPFILE/linkat, no-replace descriptor-relative parking, replay of partial moves and recovery of an authorized partial unlink, exclusively within the disposable test directory. It verifies final retirement receipts against synthetic files. The finish command binds every exact selector, captured stdout/stderr and argv, final binary, same-boot/IID PID 1 success and a physically empty cgroup. An actual unit failure leaves its entire output for diagnosis.

## Metadata classification

After genuine compiler acceptance, take a new fit specifically for the phase selected below. Start with the largest measured candidate. Each scope has its own unit, admission, invocation and acceptance. Subsequent scopes repeat the two commands with their own phase and current release/report.

```sh
sudo -n /usr/bin/python3 -IB "$K/admit.py" classify-2 --release "$N" "$NH" --report "$R" "$RH"
# After this exact unit exits:
sudo -n /usr/bin/python3 -IB "$K/finish.py" classify-2
```

| Phase | Actual argument | Target inode | Previously measured directory bytes |
| --- | --- | ---: | ---: |
| classify-2 | accounts-state/2 | 58204265 | 49,998,684,160 |
| classify-1 | accounts-state/1 | 58204264 | 49,550,897,152 |
| classify-0 | accounts-state/0 | 58204261 | 49,547,063,296 |
| classify-3 | accounts-state/3 | 58204267 | 48,965,062,656 |
| classify-4 | unpacked/accounts | 57709246 | 2,630,541,312 |

Only successful classifiers with an accepted receipt at `$K/control/PHASE/accepted.json` establish measured candidate leaf bytes. Unknown/linked/unsafe members, inode drift, busy locks, stale census, CPU collision, timeout or incomplete drain leave that scope unresolved. Preserve any failed phase evidence and continue other independently eligible work. Further full checks require current no-consumer and staged-activation evidence, retained-input rehashes (20,859,659,246 bytes plus controls/binaries), and a separate disposition decision. The optional unpacked scope additionally requires a ledger-complete comparison against the retained bootstrap. This qualification kit exposes only build and classify phases.
