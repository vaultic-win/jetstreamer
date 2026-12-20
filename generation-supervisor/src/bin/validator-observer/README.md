# Validator observer

This optional Linux service watches a mainnet Agave validator during historical
replay. It makes read-only observations. It has no command to stop a worker,
change a validator, start a campaign or publish to R2.

Build independently with `cargo build --release --locked --offline --bin validator-observer`.
Run `cargo test --locked --offline --bin validator-observer` for local fixtures.
They perform no RPC calls. The stock supervisor, census and worker commands
are unchanged.

## Service contract

Use a dedicated unprivileged systemd service with a clean environment, no
credentials, `Type=notify`, `NotifyAccess=main`, `StandardOutput=journal`,
`Restart=no`, a 190-second
startup timeout and a six-second watchdog. Supply a separately bounded
runtime and retain the invocation ID, unit properties, exit and journal.
Verify the daemon image, systemctl and the deployed policy independently.
Keep the original site mount namespace and read access to the system
manager, validator process metadata, cgroup v2, procfs, sysfs, and the
mapper directory. A private mount namespace can have different mount IDs.

The command takes `--plan /absolute/plan.json --sha256 HEX`. Pin the exact
file bytes in the launch command. Use a single-link, root-owned regular file
at a canonical path under trusted ancestors, protected from group and other
writes. The plan is limited to 16 KiB. The following values are fictional.

```json
{
  "schema": "validator-observer-v1",
  "mode": "qualify",
  "campaign": "11111111-1111-4111-8111-111111111111",
  "boot": "22222222-2222-4222-8222-222222222222",
  "unit": "foundation-agave-450-mainnet-no-vote.service",
  "iid": "33333333333343338333333333333333",
  "pid": 1234,
  "ticks": 5678,
  "validator_pid": 1237,
  "validator_ticks": 5682,
  "site": {
    "path": "/mnt/example",
    "inode": 123,
    "device": 64512,
    "mount_id": 100,
    "dm_uuid": "LVM-example",
    "floor_bytes": 824633720832
  },
  "expires_unix": 1
}
```

Obtain the service main PID and the distinct validator PID, both boot-relative
start ticks, the manager invocation ID,
campaign identity, boot ID, mount and mapper identity from trusted evidence.
Use the root-owned 0755 site directory. Verify the validator owns the loopback mainnet RPC endpoint on port 18899.
Select an absolute UTC expiry in seconds inside the reviewed interval.
Budget the disk floor from outstanding obligations, with a 768 GiB minimum.
Independently check concurrent CPU, RAM, disk and I/O fit before admission.

## Interpreting the record

Each JSON line identifies the plan, campaign, boot, observer and validator.
Correlate the sequence and boot clock with the owning service and original
journal. A missing observation, a restart or a fault ends continuous coverage.
Watchdog readiness requires 60 seconds with both finalized roots advancing,
lag at most two slots and no elevated memory pressure. Qualification mode
then watches for 30 more seconds and exits successfully. Observe mode runs
until stopped or a fault occurs. Expiry is a fault in either mode.

Rows are sent directly to the journal socket without blocking. A short or
failed write ends coverage. Treat rows as provisional. Confirm the actual
manager readiness and watchdog settings independently. Qualification requires
the complete sequence and matching successful service exit.

The monitor compares local finalized slots with the public Solana mainnet
endpoint about every four seconds. It verifies both genesis hashes at startup.
A missing pair earns no new freshness. The service fails on stale data, a
stalled local root, persistent regression or excess lag. Validator memory
events and rolling direct reclaim are checked separately from worker limits.
The 112 GiB host floor during execution is independent of the initial
admission requirement. CPU and I/O pressure are observational only.

The operator must monitor this service separately, withhold admissions on
loss of coverage, and use the existing control protocol to pause further
work. Pausing preserves running guardians. Assess their live state and
protection before deciding on any separate intervention. No observer result
is a replay approval, release, cleanup authorization or proof of delivery.

## Reclaim failures

On a missing scan, an inefficient rolling window or an elevated or repeated
direct deficit, the observer tries to write one `validator-reclaim-veto-v1`
record to the journal before exiting with the original error. Its
`failed_sequence` identifies the first rejected reading. This record ends
coverage immediately. It never contributes a sample or a watchdog update.
The write is nonblocking. A missing record on a failed exit leaves the cause
unconfirmed if the journal has no other evidence.

The record includes the previous and current cumulative counters, the
rolling baseline, both deltas and the sampling intervals in microseconds.
The ages of the last max event and previous direct deficit are in
nanoseconds, with null for unavailable history. The boot and wall clocks
date the refusal after the reads.
For local and hierarchical events, `oom` lists oom, oom_kill and
oom_group_kill. `pressure` lists low, high and sock_throttled. The pressure
stall averages cover ten seconds. Kernel files are read separately, so a
scan and its corresponding steal can appear in different readings. Equal
tick and window deltas may reflect just one event. Preserve any independent
post-exit readings separately. They cannot reverse a refusal or restore
coverage across a gap.
