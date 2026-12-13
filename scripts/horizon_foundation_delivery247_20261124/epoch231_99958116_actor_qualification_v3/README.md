# E231 frozen-actor closure retry, V3

This isolated source controller preserves the five exact production actor files,
both previous attempts and all their evidence. V2 reached the genuine same-PID
parser rejection, but its controller unloaded the retained terminal service
before a global physical-consumer scan. A second guard then saw the service as
collected and correctly failed. V2 grants no production qualification.

V3 explicitly binds the failed V2 receipt `e2e834df...`, its actor IID
`072e0dc9e14e449aa9368d58185ff3a6`, successful first guard and failed second guard,
plus V1 failure `0750a29c...`. All three historical guard IIDs remain accounted
for in the journal. New actor, guard and controller invocations are required.
The frozen actor fixes its service name and logical V1 metadata paths; V3 keeps
those identifiers and projects only new V3 physical metadata inside its private
namespace, without replacing either previous kit.

## Closure change

Only this new rejected-argv fixture uses `OnActiveSec=1s`,
`OnUnitInactiveSec=10s`, 100 ms timer accuracy and zero randomized delay. The
ordinary production guard is unchanged. The actor still uses the exact first
genuine guard sample, its 192 GiB cgroup, four CPUs, 96 GiB noswap scratch and all
20 existing mount checks. MountFlags=private and both exact read-only/noexec
metadata mirrors are retained from V2.

The controller obtains the armed timer deadline using typed D-Bus
`NextElapseUSecMonotonic`, requires at least eight seconds remaining before
releasing the first token, and records that actual deadline in the token. The
frozen actor's maximum 15-second lease remains unchanged. There is no synthetic
`now + period` deadline.

After the expected parser exit, the controller immediately saves the actual
terminal properties. It retains the successful `RemainAfterExit` unit identity
while the unchanged exhaustive process, fd, maps, mount and namespace-handle
scan runs. It checks that exact terminal identity again, then requires two
seconds of the original timer window for final shutdown. The producer unit is
stopped and its real cgroup absence established while the timer remains armed.
Only then is the timer stopped and any guard drained. The complete consumer scan
runs again after unload. The actual closure is saved before journal/sample
postflight, so any later refusal retains terminal and physical closure evidence.

Acceptance requires actual producer drain and protection retirement before that
first timer deadline, the recorded stop margin, unchanged timer IID, and every
actual new guard IID with its genuine no-trip sample. A terminal guard rollover
is not silently omitted, normalized, or credited; it still refuses. No stop
intent is fabricated. A slow or failed physical scan leaves protection armed;
a completed cleanup outside the required timing window cannot qualify.

## Root sequence

1. Publish the new source and c's V3 compiler/preflight-reader integration. Keep
   the existing V1/V2 packages and all actor bytes unchanged.
2. Use this package's `prepare.py --revision COMMIT --report PATH SHA256 --stage
   NEW_ABSOLUTE_STAGE`. Review its three inert seal plans, all targeting only
   `horizon231-99958116-production-actor-qualification-dec13-v3` and children.
3. Execute the returned 512 MiB noswap controller command only after the usual
   fresh 894c-inclusive roster, source-containment and current observation gates.
   This source task has performed no staging, sealing, service or host operation.
4. Require real V3 acceptance. Feed it through the exact V3 `mapped_reader` for
   compiler/preflight qualification. The launcher retains its V2 helper and adds
   a separate `projection_v3.py`, selected only by the exact receipt schema.
   Continue the normal joint-controls, guard and production-admission workflow.

The new acceptance remains root:1000 mode0440 under the traversable immutable
V3 kit, so the unchanged production actor can read it after dropping privileges.
The explicit seven-file projection includes the real guard token and bootstrap
proof; an additional physical closure reference binds the actual deadline and
the terminal identity. No historical payload or replay output is read here.

## Offline validation

Seven timing/state groups reproduce a four-second consumer scan, verify its
ordering before unit unload and timer retirement, reject exhausted windows,
retain protection on consumer or terminal-identity failure, validate typed timer
replies, preserve the ordinary guard vector, and check durable evidence ordering.
Nine projection, eight controller, six capacity and thirteen launcher groups also
pass. These tests provide no operational acceptance; root must run the real V3
rehearsal and preserve its actual result.
