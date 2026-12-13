# E253 fleet qualification for the staged status plan

This package prepares the one private E253 status executable. It issues no
authority to publish, check or delete a status. The independent root operator
owns the genuine collection, final V8 plan and remote checks.

Use the published operator checkout containing the E229 V4 and E253 restored
merge `dcd7d27767cea676c84fa8fa16ba912f3bc9c98e` and these scripts. Keep the
separate clean checkout at
`/home/ubuntu/.jetstreamer-private/foundation253-periodic-ready-private-dec13-v1`
on `9abbe9618b6d825ae77f42690ebc8b7372cb7ce8`. Its direct child
`1c7c9ee071973cd7211dd4a00d026083173f50c6` restores the public files.

## Source and metadata review

The two tests below run without a service, compiler, credential or payload.
The complete review authenticates the E256 fleet donor and registry, 929
historical compiled paths, 1,029 published files, 77 reader inputs, 28 reader
scopes, 6,036 source paths and the three compiler vectors. Only one wrapper
and one additional Rust module differ among the projected 745 fleet inputs.

```sh
directory=scripts/horizon_foundation_delivery247_20261124
package=$directory/epoch253_staged_periodic_compiler_v1
sudo -n env METADATA_V1050=1 /usr/bin/python3 -IB "$directory/epoch256_peer_lifecycle_v1/test_lifecycle.py"
sudo -n /usr/bin/python3 -IB "$package/test_compiler.py"
```

## Root qualification sequence

The first two commands create new exclusive metadata at the audit directory
and deploy 30 members with the existing Rust sealer. They leave the compiler
idle. The third command performs the full live admission. Supply the latest
completed observation path and SHA-256 rather than a forecast or a working
copy. If collection has already completed, also pass `--completion253` and
the exact SHA-256 of the Rust staged completion. Omit it during live delivery.

```sh
driver=$package/qualify.py
sudo -n /usr/bin/python3 -IB "$driver" prepare
sudo -n /usr/bin/python3 -IB "$driver" seal
sudo -n /usr/bin/python3 -IB "$driver" fleet --completed-report "$report" "$report_sha256"
```

The deployed actor uses the approved E256 release 3148ea00, fleet cfaad3cb
and the two after256 installation receipts. Admission requires a fresh full
owner census, the held RAM and disk charges, the actual E212 and E266 phase
and a second check under the cycle lock. The E253 owner must be charged or
genuinely closed. No E256 delivery or E227 controller may already be running.
Allow more than 330 seconds before the reporting boundary. CPUs 0–3 exclude
siblings 64–67. The limits are 6 GiB of memory, zero swap, a 1 GiB private
tmpfs within that memory, 128 MiB of persistent storage and 240 seconds.

Unit `qa-foundation-253-periodic-ready-dec13-v1-fleet.service` runs
`/usr/bin/python3 -IB /var/lib/jetstreamer/horizon253-periodic-ready-dec13-v1-fleet/build.py`.
The launch records its exact systemd invocation, PID, cgroup, CPU and memory
properties. The Rust tests must retain all 84 donor selectors, two dedicated
fleet fixtures, the earlier focused and periodic suites, and the 266 native
registry prerequisites. All six new regular tests and the ignored genuine
V1049/V1050 fixture also run separately. Physical drain and PID 1 success are
required. No native or collector build is scheduled.

Within the kit, follow `admission.json`, `launch.json`, `output/build.json`,
`verified-drain.json` and `accepted-build.json`. The last SHA-256 is available
only after a real build. The command prints it in the final `fleet` reference
and the executable hash in `artifact`. The independent recheck below reads
these immutable records, verifies the exact executable and reproduces
`qualified-fleet.json` in the audit directory. It never restarts a compiler.

```sh
sudo -n /usr/bin/python3 -IB "$driver" finish
```

## Final status boundary

The build can precede staged playback closure. The fixture proves the
published historical status inputs only. After full E253 playback and
physical drain, use the actual Rust completion and archive receipt and the
last authenticated status record of one cut. The operator must require the
new executable's pinned `status-delete-fallback-ready` plan and self hashes,
perform its separate `--check-only` and verify the ready pair and current
conditional status before acting. No build receipt substitutes for that step.
The optional `evidence253.py` helper checks local JSON metadata only.
