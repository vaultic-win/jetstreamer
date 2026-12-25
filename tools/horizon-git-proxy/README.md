# Git through a coordinator

Use this opt-in transport when a publication server can run Git locally but only a paired coordinator can reach GitHub. The client never receives the coordinator’s GitHub key or agent socket. The original reader still checks its configured origin, ancestry and qualified source bytes locally. Existing installations keep their ordinary SSH transport until you select this helper for a dedicated reader repository.

The helper handles only Jetstreamer’s `account-updates` branch. There are two paths.

* **Reads** run through Git’s SSH transport. A paired coordinator performs a new fetch and a separate exact remote ref query for *every* request, including when the client already has the tip.
* **Changes** travel as staged source diffs. The coordinator checks each proposal in a temporary index. Review, tests, a normal configured-identity commit and a non-forced push take place on the connected coordinator. A successful review receipt does not authorize a merge, deployment or retry.

The two operators or their authorized Gent agents carry files between the private directories. This is an attended exchange. The tool does not read Gent credentials, run a background service or send files on its own. Confirm that the designated coordinator is responding **before** starting a delivery. Leave direct repair pushes disabled on the client.

## Prepare a pair

Build the standalone tool on a trusted Linux host. The separate Cargo workspace avoids changing the reader’s locked dependencies.

```sh
cd tools/horizon-git-proxy
cargo test --locked --offline -- --test-threads=1
cargo build --release --locked --offline
sha256sum target/release/horizon-git-proxy
```

Use a reviewed, pinned executable on each side. A local test Git identity must already be configured. Each proxy needs a full SHA-1 repository with the exact SSH origin for this project. The coordinator uses its existing same-user SSH agent and trusted GitHub host keys. Its fetch connects to github.com with strict host checking, ignores user SSH overrides and never forwards the agent. Confirm the coordinator knows the client base commit. For review, use a dedicated checkout at that base. Neither side needs to alter a running service or its remote URL.

Run the following separately as each repository owner. Choose a fresh canonical private path outside the repository, campaign, Gent outbox and any shared directory. Use the installed executable’s absolute path.

```sh
umask 077
proxy=/opt/horizon/horizon-git-proxy
pair="$HOME/.local/state/jetstreamer-reader-pair"
mkdir -p "$(dirname "$pair")"
mkdir -m 700 "$pair" "$pair/spool"
"$proxy" keygen "$pair/signing-key"
```

The output is the public verification key. Exchange and confirm only those two public values over the authenticated, designated Gent route. Use a different signing key per role and pair. Keep the 32-byte private files on their original hosts. A compromised signing key or same-UID process defeats local trust. Stop, investigate and re-pair with a new spool if either host is compromised.

Create `$pair/config.json` with mode 0600 on each host. Substitute the actual absolute paths, literal existing origin and **other side’s** verified public key. Use `coordinator` for the connected side and `client` on the publication server. The origin aliases may differ between sites. Both must address the same project.

```json
{
  "role": "client",
  "repository": "/srv/reader/jetstreamer",
  "origin": "git@github.com:vaultic-win/jetstreamer.git",
  "spool": "/home/operator/.local/state/jetstreamer-reader-pair/spool",
  "identity": "/home/operator/.local/state/jetstreamer-reader-pair/signing-key",
  "peer": "<64 lowercase hex characters>"
}
```

The repository root must be canonical, owned by the caller and free of group or other write permission. Use a single raw and effective origin of the form `git@HOST:vaultic-win/jetstreamer.git`, with a DNS-style alias. URL rewrites, shallow history and divergent bases are refused. Check the repository configuration and any environment overrides first. Use a dedicated client checkout, since linked worktrees normally share local Git config. Do not overwrite existing transport settings. Keep the executable and config paths free of shell metacharacters.

### Reader with shallow history

The **proxy cache** needs complete history. The checkout already pinned by the uploader can remain shallow. Point the client configuration’s `repository` at a separate private bare cache, with HEAD at the same initial reader commit and the same literal origin. Put the three transport settings in the uploader checkout. Use separate configuration and a full working checkout for proposals.

To seed a cache, first confirm the agreed full base hash exists on the connected coordinator and is an ancestor of the freshly verified upstream branch. Use a clean, complete checkout at that exact base. Create a private single-ref bundle there, outside the checkout.

```sh
test "$(git rev-parse HEAD)" = "$base" && test "$(git rev-parse --is-shallow-repository)" = false || exit 1
git bundle create --version=2 "$private/reader-base.bundle" HEAD
git bundle verify "$private/reader-base.bundle"
git bundle list-heads "$private/reader-base.bundle"
sha256sum "$private/reader-base.bundle"
```

This one-time seed contains private history reachable from that commit. Only send it to an authorized repository host using an encrypted Gent file transfer. For a large seed, use the native file offer, verify the sender and original message ID before accepting and verify completion and the independent digest. Never share the coordinator’s Git directory, reflogs, credentials or unrelated refs.

On the receiving host confirm the complete digest, single `HEAD` label and exact pinned base before import. Use a fresh empty location and the existing reader origin. The following commands run under `set -eu` and a private umask.

```sh
test "$(sha256sum < "$seed" | cut -d' ' -f1)" = "$seed_sha256"
test "$(git bundle list-heads "$seed")" = "$base HEAD"
mkdir -m 700 "$pair/cache.git"
git init --quiet --bare --template= --initial-branch=account-updates "$pair/cache.git"
git -C "$pair/cache.git" bundle verify "$seed"
git -C "$pair/cache.git" -c fetch.fsckObjects=true fetch --no-tags --no-write-fetch-head "$seed" HEAD:refs/heads/account-updates
test "$(git -C "$pair/cache.git" rev-parse HEAD)" = "$base"
git -C "$pair/cache.git" fsck --connectivity-only --no-reflogs --no-dangling HEAD
git -C "$pair/cache.git" remote add origin "$origin"
```

Keep the cache at its verified base. The connected side still queries upstream for every exchange. A seed alone can never qualify as fresh branch evidence. If later growth exceeds the incremental transfer budget, review and seed a new cache at a verified descendant before switching the proxy configuration. Keep the original reader and its ancestry checks intact.

## Select the mode on the client

Run from the dedicated reader repository as its owner. First rehearse the transport using the command-scoped options below. Have the other operator ready to answer each exchange.

```sh
cfg="$pair/config.json"
transport="'$proxy' ssh '$cfg'"
git -c ssh.variant=simple -c protocol.version=0 -c core.sshCommand="$transport" \
    ls-remote --refs --exit-code origin refs/heads/account-updates
```

After a successful rehearsal and under the deployment’s change controls, enable the same settings for this repository alone.

```sh
git config --local ssh.variant simple
git config --local protocol.version 0
git config --local core.sshCommand "$transport"
git fetch --no-write-fetch-head --no-tags --no-recurse-submodules --refmap= origin refs/heads/account-updates
git ls-remote --refs --exit-code origin refs/heads/account-updates
```

Verify the advertised commit is locally present and reachable from the expected history. Keep the upstream reader’s own checks enabled. Its normal publication path performs both commands before local verification and again before publishing the sidecar. Each of those four invocations requires its own signed exchange. Allow for the delivery deadline and release expiry. There is no fallback to an old answer. If disabling the mode, first stop admissions and wait for all calls to drain, then restore only the three settings you changed. Do not leave an unattended client using a direct SSH fallback.

## Carry a read over Gent

1. While Git waits, run `"$proxy" pending "$cfg"` as the client operator. It lists pending read nonces, request digests, bases and UTC expiry times in Unix seconds. The uploader can capture Git’s stderr. Use the spool independently. Confirm the invoking job is still active and authorized. An interrupted client may leave an unexpired request.
2. Send only `out-<nonce>/request.json` from the client spool to the pinned coordinator via encrypted native Gent attachments. Use the designated chat and node. Carry the nonce and digest with the work record. Reconcile a queued exchange by its original request ID. Never send the configuration, signing keys, agent environment, R2 data or the whole spool.
3. On receipt verify the sender, attachment status and digest. Copy just the named files as single-link 0600 files into a fresh private 0700 directory. Run `"$proxy" respond "$cfg" "$input"` on the coordinator. The helper validates the request and claims the nonce exclusively before contacting its own origin. A moving ref, missing base, failed fetch, invalid history or mismatched advertisement produces no valid answer.
4. From the emitted `answer-<nonce>` directory send back `answer.json` and, only for an advance, `objects.bundle`. Use the same encrypted route. Preserve the raw bytes. An incremental bundle can contain private repository history. Retain the original Gent transfer IDs and file digests.
5. After verifying receipt into a new private directory, run `"$proxy" deliver "$cfg" "$nonce" "$input"` on the client. The helper checks the signature, exact request, time window and payload digest before exposing the answer. The waiting Git process checks them again. It verifies the pack and prerequisites in a disposable bare repository and exposes only the requested branch and its HEAD. The caller’s normal Git fetch brings objects into its own repository.

The wait limit is 900 seconds per request. The coordinator refuses upstream resolutions taking over 120 seconds. Signed responses expire after 120 seconds, with 10 seconds of future clock tolerance. Keep both clocks synchronized. Attachments are limited to 30 MiB of payload. A refused, interrupted or expired request cannot be used as publication evidence. Preserve its directory and investigate before starting a new operation. Keep nonce records for the lifetime of the pair. A stale response cannot satisfy a later request.

## Send a change for review

In a separate source checkout with its own client configuration, stage only the intended source changes against an agreed base. Inspect the complete staged diff for private data. The path and content checks catch some accidental disclosures and cannot replace review.

```sh
git diff --cached --check
git diff --cached
"$proxy" submit "$cfg" "$(git rev-parse --verify HEAD)"
```

Review the emitted files before sending only `request.json` and `change.patch` together through Gent. The same request deadline applies. A coordinator at the agreed base runs `"$proxy" review "$cfg" "$input"`. Verify the resulting `review.json`, patch digest and exact affected paths. The helper checks the canonical diff in isolation without running the proposed code or touching the working index. It rejects binary patches, symlinks, submodules, mode changes, mixed additions and deletions, and more than 256 paths. It cannot execute a remote shell or handle a Git push.

Review the proposal and its provenance before applying it in a separate clean workspace. Resolve upstream movement through the normal coordinator review process. Test and publish only under the project’s Git policy. Report the verified remote commit through Gent. A later reader check must still obtain fresh independent evidence from the designated coordinator.
