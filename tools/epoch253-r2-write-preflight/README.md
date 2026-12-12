# Epoch 253 multipart permission check

This explicit Rust target sits outside Cargo discovery. Its source qualification
record binds all three modules and the 14 network-free Rust test selectors.
`review.py` checks the source surface and selector manifest offline. Building,
deploying, sending credentials and issuing requests require separate operational
approval. No records here certify successful access.

The admitted native dispatcher must hold its cadence lock exclusively and the
exact output directory under a shared lock for the entire probe. It supplies a
root-owned sealed plan and a fresh 30-second admission gate. Both the process
start time and observed locks are checked before issuing the only create.
The fixed plan binds the original committed archive length and SHA-256, reader
plan, registration, preparation, handoff, qualified helper and ordinary uploader.
The SDK uses a single explicit provider with path-style access and region auto.

The dispatcher sends the canonical bucket endpoint and two credential fields in
one bounded JSON tuple on a private stdin pipe. No values belong in argv,
manager properties, logs, receipts or files. Qualify the transport first using a
synthetic tuple. A fixed property allowlist must exclude Environment and all
credential fields. The helper has no general-purpose argument for a target,
URL, key, ID or state directory.

## Operation

1. For `probe PLAN_SHA GATE_SHA`, confirm both exact keys are missing, persist
   and sync a new exclusive intent, then create a multipart upload once on
   `epoch-253.jet` with the ordinary archive metadata and 64 MiB part size.
2. Record and sync the server's own upload ID privately, then abort that ID.
   Even if persistence fails, attempt that same abort once and withhold success.
3. Require both keys still absent and actual successful PID 1 drain. The
   dispatcher must check the acknowledged abort, invocation, bindings and zero
   part, completion and sidecar counters before using this result.

An existing intent blocks another attempt. For an interrupted run with a
durable own-ID journal, `abort-own PLAN_SHA GATE_SHA` accepts only that journal
and a separately admitted recovery gate. It cannot create or complete an
upload. A lost create response can leave an unknown incomplete upload. Never
guess an ID or retry a create after an uncertain result. Recovery cannot serve
as permission proof. Keep all failure evidence and the private ID journal.

These checks cover create and abort only. UploadPart, completion, independent
verification, playback and whole remote readback still require the original
qualified sync and its complete verified results. This target never authorizes
retirement.
