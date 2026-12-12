# Original E230 failed scratch reference review

This separate dry reviewer is scoped to the requested subset of the four numeric AppendVec directories in the original `retained-v1` generation. The failed producer invocation is `1d77cf51874f4131bfee8d78491abc84`. The failed cause, terminal, registration, guards and linked control evidence use the qualified classifier's original pins. The running or completed retry has separate units, profile and run root. `unpacked/accounts` requires its own authenticated contents comparison and is outside this review.

## Build

After integration in a clean, published checkout use the actual original compiler acceptance digest. All commands below belong to the Foundation operator. The checkout path in `Q` must contain the published review source. Finish a phase after its actual systemd exit.

```sh
Q="$PWD/tools/epoch230-failed-scratch/review"
B=/var/lib/jetstreamer/horizon230-99689371-original-failed-scratch-qualification-dec12-v1
K=/var/lib/jetstreamer/horizon230-99689371-original-reference-review-dec12-v1
P=/home/ubuntu/.jetstreamer-private
N=/var/lib/jetstreamer/horizon266-115155416-controls-union-v989-dec12-v1-native/native-roster-release.json
NH=3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab
R=/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v990/completion.json
RH=4373fe03334d481ca4c0f73984ff4019dd46b4f06b4011e62ed10784f67f0195

sudo -n /usr/bin/python3 -IB "$Q/prepare.py" --stage "$P/epoch230-original-reference-review-stage-dec12-v1" \
  --classifier-acceptance "$B/control/build/accepted.json" "$ACTUAL_ORIGINAL_BUILD_SHA" --seal
sudo -n /usr/bin/python3 -IB "$K/admit.py" build --release "$N" "$NH" --report "$R" "$RH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" build
```

For each admission select the actual current qualified native release and accepted routine completion. V990 provides the historical baseline. A newer routine completion supersedes the example when its predecessor is stale. The donor selection validates owner-specific native tests, original linker/compiler inputs at the current published tip, the PID 1 success and physical drain, and the current reporting deadline. The helper may reject an obsolete or incompatible native generation. The six offline rustc dependency bindings and the original compiler artifact come from the accepted classifier manifest. The review binary contains the qualified original classification functions and retained-evidence checks. Its new entry point is `proof PLAN SHA`; the retire, park, unlink and quarantine modules are absent.

The thirteen individually required native selectors are listed in `render.py`. They cover failed-generation evidence, mount aliases, PID 1 and service ownership, observational argv and descriptor/mapping resolution, kernel locks, indirect kernel handles, separate staging authorities and failed receipt substitutions. One opens disposable ext4 descriptors and checks the actual kernel fd flags and inode alias veto. One explicitly selected ignored test reads the genuine small original failed receipts. Synthetic source tests run with `python3 -IB "$Q/test_source.py"` and do not execute any native or live checks.

## Independent staging evidence

A local native census can observe open files and services; admitting a future launch via an indirect registration or opaque external queue requires evidence from the authority controlling it. Before the proof the operator reviews those routes, including paused and inactive launch kits, for the actual boot, observation, selected classifications and failed IID. Use the launch/registration and terminal path graph to distinguish an immutable historical reference from a reachable execution edge. Recursively resolve units, wrappers, transient jobs, template instances, dependency symlinks, environment files, launch arguments, aliases and conditional success/failure hooks. Compare the actual retry's paths and identities with the original. Include queued controller and Gent work, delayed retries, registered watchers/guards, retained mounts and kernel holders that cannot be enumerated solely via process file descriptors. A possible kernel file reference held in an opaque asynchronous facility or SCM_RIGHTS queue requires a resolution from its owner. A missing authority, active reference, unknown edge or uninspectable kernel handle leaves the review open.

The independent reviewer supplies a root-owned, nonwritable, single-link JSON document with these fields.

| Field | Content |
| --- | --- |
| `schema`, `reviewer` | `foundation-230-original-independent-staging-review-v1` and the actual review authority |
| `boot_id`, `invocation_id` | Current hyphenated boot ID and the exact failed producer IID above |
| `current_report`, `native_release` | Exact current `{path,sha256}` references |
| `selected_shards`, `reviewed_classifications` | Sorted unique integers in 0–3 and matching `{shard,acceptance:{path,sha256}}` rows |
| `reviewed_unix_seconds`, `expires_unix_seconds` | Observation validity interval, at most 1,800 seconds, covering the proof through completion |
| `owner_invocations` | Actual native `owners` unit-to-systemd InvocationID mapping before E227 projection |
| `guard_units`, `auxiliary_envelopes`, `held_mounts`, `registered_controller_227` | Exact current fitter `guards`, `auxiliary`, `held_mounts` and projected E227 witness, including a genuine null witness when absent |
| `inactive_original_definitions` | Optional list of `{path,sha256,unit,no_queued_or_indirect_activation:true}` for exact inactive original unit definitions, after individual review |
| `inventory` | One entry per category named in `inputs.py:CATEGORIES` |
| `retirement_authorized`, `publication_authorized` | Both false |

Each inventory entry carries `conclusion="no-selected-shard-consumer"`, an empty `unresolved` list, and at least one exact `records` reference. An observation record contains `category`, `authority`, `boot_id`, `current_report`, `observed_unix_seconds`, `entries`, `unresolved` and `sources`. Attach the actual authenticated capture for each authority as a small sealed JSON source. Include the exact command or endpoint and returned data in these source captures. Keep credentials outside the evidence. Every examined entry specifies its `identity`, the factual `basis`, its zero-based `source_index`, and exactly one resolved `relationship` of `disjoint-current-owner`, `historical-readonly-metadata`, `inactive-no-trigger` or `no-candidate-reference`. An empty queue may have zero entries when the underlying captured query shows it was empty. Supply selected metadata documents under the Foundation private evidence, controls or diagnostics roots. Each is bounded to 4 MiB, with at most 128 observation and source references in total. Summarize larger captured inventories in immutable metadata that retains their original digests, scope and result. The reviewer is responsible for completeness of the authority roster and accurate resolution of each indirect relationship. The utility revalidates bindings and observable identities. It cannot infer the contents of an unobservable queue.

## Dry proof

Compose a plan from **actual** classification acceptances. Supply only the subset jointly covered by the staging document. The example uses all four. `STAGING` and `SH` refer to the actual staging document and its digest. Choose a new `INPUTS` path under a root-owned private evidence directory. `IH` is the digest printed by the composer.

```sh
sudo -n /usr/bin/python3 -IB "$Q/compose.py" \
  --build "$B/control/build/accepted.json" "$ACTUAL_ORIGINAL_BUILD_SHA" \
  --classification "$B/control/classify-0/accepted.json" "$C0H" \
  --classification "$B/control/classify-1/accepted.json" "$C1H" \
  --classification "$B/control/classify-2/accepted.json" "$C2H" \
  --classification "$B/control/classify-3/accepted.json" "$C3H" \
  --independent-staging "$STAGING" "$SH" --output "$INPUTS"
sudo -n /usr/bin/python3 -IB "$K/admit.py" proof --release "$N" "$NH" --report "$R" "$RH" --review-inputs "$INPUTS" "$IH"
sudo -n /usr/bin/python3 -IB "$K/finish.py" proof
```

Each phase gets a distinct current native resource census, locked fit and gate release. Both price CPUs 32/33 and siblings 96/97, 2 GiB hard RAM, zero swap and 512 MiB persistent space. The compiler has a 240-second bound. The dry proof has a 780-second bound, plus 90 seconds of reporting headroom required at admission. The bounds are proposed resource ceilings. Actual throughput and completion time require qualification on this host. Direct rustc and the tests run offline, with private devices, private networking and 128 MiB private tmpfs inside the memory charge. The proof retains private networking and read-only system/home, exposes host procfs and allows loop-device read access for kernel backing-inode status. It uses only `CAP_DAC_READ_SEARCH` and `CAP_SYS_PTRACE` to inspect cross-UID ownership. The actor can write only its admitted output and private temporary storage. Systemd access consists of observational queries. E227, all actual owners and guards, held RAM and future routine deadline are repriced through the donor admission code. Other unregistered workloads require serial admission per the existing census.

The Rust checker acquires both original lifecycle locks. It authenticates the old failed receipts, same-boot classifier build, PID 1 success/drains, chosen class results and original stdout. It recomputes each entire numeric leaf ledger, including inode/link/mode/timestamps and allocated blocks, before and after the review. It performs **one shared 20,859,659,246-byte original-input rehash across all selected shards** (10,500,982,787-byte bootstrap, 15,715,981-byte slot index, 10,342,940,334-byte offset index and 20,144-byte genesis), plus binary and control evidence. All reproduction paths have stable FD/path identities during hashing and an end-of-review metadata recheck. Candidate account data is classified via descriptor metadata.

The live checker examines each surviving task's cwd/root/exe/FD/cgroup and mount view, mapping device/inode, exact unit inactivity (or the original producer’s retained, fully drained SIGTERM under the failed IID) and absence of jobs, scheduled definitions, major/minor/kernel inode for loop, swap, lock and event handles, and active native owners/guard timer IIDs. A read-only metadata FD or mapping is eligible only for the two authenticated historical JSON files with their exact identities. A matching observational command requires the actual installed root-owned executable inode and a restricted read-only argument form. Candidate aliases, even read-only, refuse the check. Incomplete namespace visibility, unexplained registered io_uring files, mismatched staging authorities, source drift and guard/owner changes leave the proof pending. Raw process arguments and mappings are not written into successful evidence.

The per-phase finish records the exact PID 1 event, journal cursor, stdout and physical drain. The proof result covers its observed interval and selected shards only. It carries `bytes_retired=0`, `disposition_authorized=false` and `publication_authorized=false`. Leave the original tree, any failed admission and the original classifier evidence in place.
