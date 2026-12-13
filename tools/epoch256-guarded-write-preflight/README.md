# Epoch 256 R2 write check

This standalone Rust target checks whether the publication identity can begin and abort an empty multipart upload for the missing epoch 256 archive. A successful check gives no credit for uploading parts, completing the archive, public playback, publishing a checksum or deleting local material.

The helper uses the same request sequence as the accepted epoch 253 build. It reads a bounded private input pipe. Only the approved native dispatcher may issue a fresh gate, hold the cadence and output locks, and supply the same identity to inventory, this check and the normal uploader. Keep endpoint and credential values out of unit properties, arguments, logs and receipts.

The helper validates the committed 178,812,904,553-byte archive and its 80-byte checksum record against the immutable local handoff and both failed delivery records. The first attempt failed during the source fetch. The second completed local playback of 432,000 positions before R2 denied multipart creation. Each record must retain its own invocation and launch digest, unchanged file identities, an unsuccessful exit, physical drain and no publication credit. The second attempt used the same canonical launch path, so the first record is verified by its retained digest. The ordinary delivery must independently check custody and current reader qualification.

## Qualification

Use the existing isolated AWS and Tokio compiler inputs with the source hashes and all 16 exact test selectors in `qualification.json`. Run the complete suite and every selector separately. Verify both depfiles against all three sources and record actual compiler arguments and all nine library identities. Retain PID 1 exit and cgroup drain evidence. Seal the deployment with the verified Rust sealer.

The helper requires a new native dispatcher, a current full admission, a custody check, a current matched fleet and an unexpired gate before any network request. There is no standalone launch authority.

## Failure and recovery

Each key must return authenticated absence. A successful probe writes and syncs an exclusive intent, attempts one create, journals its own returned upload ID, aborts that ID, records the result, and checks both keys again. It sends zero parts. Any pre-existing journal prevents a repeat create. No upload ID may enter an argument or a non-private record.

Only the original durable ID permits the separate abort-only operation. An interrupted create with no durable ID is ambiguous and must remain blocked for independent reconciliation. Never guess an ID, operate on another upload, erase the prior intent or treat a missing public object as proof that no multipart upload exists.
