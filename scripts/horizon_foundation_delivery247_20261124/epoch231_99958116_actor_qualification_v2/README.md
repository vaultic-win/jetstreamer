# E231 frozen-actor metadata projection, V2

This is an inert source package for a separately admitted retry of the real
production startup actor. The five production actor files remain byte-identical
to `1170b252196153ae2a96c48c34351769e29671ef`. The original V1 kit, failed
invocation `0f0fad6c0fa348d6b6c74d5944dbb535`, PID1 evidence and guard receipts stay
at their original paths. No replay or publication is authorized by this package.

The actual V1 failure was a UID-1000 PermissionError opening root-only
`parent-exec-view-dec12-v3/verified-drain.json`. V2 copies only that receipt and
its exact parser-source receipt into a new root-only metadata directory. The
copies are root:1000, mode 0440, new inodes, with the originals' exact digests.
PID1 MountFlags=private makes the namespace private before the first guard; the
frozen actor retains its own later recursive MS_PRIVATE operation and checks.
Private tmpfs parent overlays plus individual read-only/noexec file binds expose
them only at the actor's required paths. The original 18 source views and two
admitted views retain every existing mount/custody check. The two added regular
metadata files require actual ro/noexec mounts and exact immutable 0440 inode
identity; their containing tmpfs is nosuid/nodev. The controller records those
actual file views from this invocation's private namespace before guard release.

The frozen actor also fixes the rehearsal unit and logical evidence root to V1.
V2 therefore reuses only that service name after verifying the prior exact failed
IID is physically closed, and obtains a new IID. New controller files, admission,
tokens, bootstrap proof and all outputs live under
`/var/lib/jetstreamer/horizon231-99958116-production-actor-qualification-dec13-v2`.
Only the actor's namespace projects those files to its fixed V1 logical paths.
All prior guard journal IIDs are explicitly accounted for, never credited to V2.

`projection.py::mapped_reader(accepted, readfn)` validates a complete seven-file
logical/physical map, exact new IID, original failure and two captured metadata
mounts. It reads each physical file and verifies its digest before translating
only the enumerated logical references. The scope, admission, node plan, guard
sample, readable guard plan, guard token and bootstrap proof are covered. No
prefix-only or fallback read of old V1 evidence is permitted. Actual parser
stderr, PID1 exit, guard samples and physical drain remain independent evidence.
The compiler/preflight operator must use this wrapper with the frozen qualifier.
The production launcher includes the byte-identical wrapper, including its
separate release-time scope read.

`accepted-actor.json`, if genuinely earned, is root:1000 0440 under the traversable
sealed V2 kit. That allows the unchanged ordinary production actor to re-read its
acceptance after dropping privileges. It does not make the original failed
receipt readable or change any historical mode.

## Root sequence

1. Merge/publish this source and the separate compiler preflight-reader adaptation.
   Verify exact containment and keep the operator checkout clean. Root owns this
   work; no staging, sealing, mounts, probes or services were performed here.
2. Run this package's `prepare.py --revision COMMIT --report PATH SHA256 --stage
   NEW_ABSOLUTE_STAGE`. It emits three inert seal plans for the new V2 kit,
   controls and production source copies. It verifies the existing canonical
   actor is byte-identical and does not reseal or replace it.
3. Review/seal those three plans. Run the returned controller command under its
   new `foundation231-99958116-production-actor-controller-dec13-v2.scope`, with
   512 MiB and zero swap. A fresh current 894c donor observation, full roster fit,
   same 192 GiB producer envelope, guard CPU 26, producer CPUs 16–19 and all prior
   protection/closure checks remain mandatory. The private scratch remains
   96 GiB noswap, and the rejected-argv actor is bounded to 90 seconds.
4. Require a genuine V2 acceptance and the new source-bound mapped preflight CLI.
   Do not feed the logical V1 references directly to an ordinary host reader.
   Then qualify the joint controls and install the production launcher using the
   unchanged parent-owned workflow. A passing offline test grants no admission.

## Source checks

Nine projection groups cover the actual V1 failure identity, preserved resource
and source bindings, exact mirror permissions/new inodes, all seven same-byte
maps and path/digest/old-IID negatives, captured mount flags, frozen actor source,
first-guard ordering and refusal to unload any live or foreign service. The eight
inherited controller groups, six capacity groups and thirteen production-launcher
groups pass. All are offline; the new actor remains unexecuted by this task.
