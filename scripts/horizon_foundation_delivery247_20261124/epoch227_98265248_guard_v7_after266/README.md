# Exact E227 V7 bootstrap guard source

V6 reached executable no-swap private tmpfs and the intended readonly/noexec
input mounts, then the existing V4 guard rejected its unknown producer unit.
The genuine failure is `afe972c3`; no guarded worker started. V7 adds the exact
new producer, roots, fixture/output receipt scopes and private alias to the
accepted V4 source. All earlier guard routes remain unchanged. The rendered
entry and split-storage modules change; handoff, native227 and root modules
remain byte-identical to the donor.

`render.py` reconstructs the accepted V4 sources from exact input hashes, adds
four V7 route tests and one regression using the actual V6 guard plan and full
mount observation. That regression must reject V6, accept the exact V7 mapping,
and reject noexec/swap/wrong-filesystem and foreign-generation substitutions.
The required future native qualification is 24 individually selected tests,
then the complete suite of 104 passed and one historical ignored test. Offline
Python tests and Rustfmt parsing do not establish that native qualification.

`recipe.prepare(checkout, revision, authenticated_reader)` returns all prospective
kit files and the exact recipe in memory. The two rustc commands and all six
rlibs come from accepted V4 build `814e613d`, changing only the kit path. The
bounded child is `build.py`: CPUs38–39, siblings102–103 excluded, 4 GiB no-swap
RAM including 512 MiB private no-swap `/tmp`, 128 MiB evidence and 180 seconds
plus 90 seconds report headroom. Kit and compiler service are:

- `/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v7`
- `qa-foundation-227-98265248-retained-guard-build-dec13-v7.service`

This package does not provide a new operational admission/sealing wrapper.
The parent must integrate the recipe and child with its qualified admission
path, a fresh full-roster fit, current reporting deadline and exact active266/
closed264 control bindings before any compiler service. Source publication,
immutable deployment, private-tmpfs setup, launch, PID1 success and physical
drain remain parent-owned operations. No fixed historical observation can
admit a new compiler. Additional owners must be accounted for before admission.

`recipe.accepted` assembles the future build/launch/drain references;
`guard_binding.validate` authenticates those documents, all source hashes,
retained compiler/dependencies, all 24 tests/full suite, changed executable,
exact invocation, PID1 closure and physical cgroup drain. The parent must
rehash actual output and seal these receipts before startup can consume them.
Its returned four-field binding is the V7 `runtime_guard_qualification`; the
historical V4 `guard_qualification` in the EOF prerequisite is retained unchanged.
No source-only result authorizes an inert fixture or production.
