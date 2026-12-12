# E264 original scratch qualification

This kit allows one bounded build followed by five independent read-only classifiers.
It adapts the accepted E230 v2 qualification without changing that package. Source is
based on `f1bf31d69f89dbeebc4a622b864753834eee02cc`. The actor, fitter handoff, admission
lock release and PID1/drain acceptance retain the accepted donor design. The E227
projector is the current qualified `8a3e00b4` variant, which also handles E227 after its
controller closes.

## Root-owned sequence

1. Review and integrate the local source commit into `origin/account-updates`; fetch and
   verify remote containment and unchanged package inputs. Use a clean checkout. No
   production build or classification may use unpublished required source.
2. Run the offline metadata tests, then prepare and seal the new no-clobber kit.
3. Supply the current qualified native release and latest accepted routine report. Admit
   the build only after all current owner/guard, CPU, RAM, held-input and disk checks pass.
4. After actual build termination, accept its exact PID1 success, output and physical
   drain. Six named native tests must really pass before the final binary is accepted.
5. Schedule each literal classification separately. Each phase needs another fresh full
   fit and its own exact success/drain acceptance. Never reuse a saved fit or launch an
   unregistered phase alongside another actor that would invalidate the next census.

Concrete commands below are proposals for the controller; no command has been executed
as part of source preparation. Set report/release bindings from current accepted evidence,
and retain each prior phase's artifacts. The known baseline native release is
`3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab` at
`/var/lib/jetstreamer/horizon266-115155416-controls-union-v989-dec12-v1-native/native-roster-release.json`.
Its accepted build is `ca9ec836`, binary `0f72c8dd` and source revision `858a99b9`.
A later release must retain the baseline test union and match all current compiled inputs.

```sh
E264_TREE=/home/ubuntu/.jetstreamer-private/foundation264-failed-scratch-v991-dec12
E264_Q="$E264_TREE/tools/epoch264-failed-scratch/qualification"
E264_K=/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-qualification-dec12-v1
E264_STAGE=/home/ubuntu/.jetstreamer-private/epoch264-original-failed-scratch-qualification-dec12-v1
sudo -n /usr/bin/python3 -IB "$E264_Q/test_metadata.py"
sudo -n /usr/bin/python3 -IB "$E264_Q/prepare.py" --stage "$E264_STAGE" --seal
sudo -n /usr/bin/python3 -IB "$E264_K/admit.py" build \
  --release "${CURRENT_RELEASE_PATH:?}" "${CURRENT_RELEASE_SHA256:?}" \
  --report "${CURRENT_REPORT_PATH:?}" "${CURRENT_REPORT_SHA256:?}"
# After the exact build unit has exited and physically drained:
sudo -n /usr/bin/python3 -IB "$E264_K/finish.py" build

# Independently schedule one of classify-0, classify-1, classify-2, classify-3, classify-4.
E264_PHASE=classify-0
sudo -n /usr/bin/python3 -IB "$E264_K/admit.py" "$E264_PHASE" \
  --release "${CURRENT_RELEASE_PATH:?}" "${CURRENT_RELEASE_SHA256:?}" \
  --report "${CURRENT_REPORT_PATH:?}" "${CURRENT_REPORT_SHA256:?}"
# After that exact classifier unit has exited and physically drained:
sudo -n /usr/bin/python3 -IB "$E264_K/finish.py" "$E264_PHASE"
```

Preparation uses the accepted E266 Rust 1.98 compiler and six exact rlibs without Cargo
resolution or downloads. Both compiled modules (`main.rs`, `evidence.rs`) must appear in
the test and final executable's linker depfiles. The build has eight commands: one test
compile, six individual tests and one final compile. Five tests cover numeric bounds,
unsafe metadata, unsupported verbs, descriptor traversal/mount aliases and failed-only
evidence mutations. The sixth reads only approved small original control receipts and
tests stored held-input binding mutations. It performs no leaf scan, payload verification
or live unit observation. Test filesystem objects exist only inside the admitted ext4
output. No consumer or retirement module is compiled.

Each phase proposes CPUs 32–33 with siblings 96–97 charged, 2 GiB RAM, zero swap,
512 MiB persistent allowance, private 128 MiB noswap `/tmp` charged within RAM and a
240-second limit. **There is no current reservation or fit.** E230 may occupy that CPU
group; the controller must select a genuinely free window or prepare a separately
qualified assignment. This package is independent of E229's CPU 0–7 fixture. Full-roster
fitting preserves current producers, their guards and held/auxiliary RAM (including the
existing 26 GiB charge), rather than assuming a fixed owner count. The final locked check
requires the entire 240-second bound plus 90 seconds before the next reporting deadline.

The admission creates the actor under the cycle lock, writes an invocation-bound release
and opens its atomic gate only after releasing that lock. The classifier then takes the
cycle and local mutation locks itself. The sandbox has a private network, read-only
system/home and one writable phase output. Accepted build/classification receipts bind
all command vectors and output hashes, same-boot PID1 success and an absent cgroup.

The unknown candidate leaf sizes cannot be quoted until these exact classifiers finish.
The old guard's whole-tree sample of 412,978,851,840 bytes is not their measured sum.
Every accepted classifier must report `bytes_retired: 0`, `payloads_opened: false`,
`consumers_scanned: false`, and `disposition_authorized: false`. A busy lock, unexpected
leaf, inode drift, stale roster, CPU overlap, timeout or incomplete drain leaves that
phase unresolved. Preserve the phase evidence; any retry needs a new generation.
