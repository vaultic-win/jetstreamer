# Retained epoch 227 guard for slot 98265248

This package prepares a separate standalone guard. The accepted 98257605
guard supplies both rustc vectors, six libraries, five source hashes and
the exact regression suite. Only the binary entry point and split-storage
module gain the new checkpoint and tests. The original shared files remain
unchanged. The compiler receives the five sealed sources and an exact recipe.

The starting evidence is startup-prerequisites.json with digest
dc6473232d654032b867aa5294d7a838a0dcea94d5b708ec1876ba5618f46639.
The retained replay spans 47,893 positions and must prove a 40,250-position
strict overlap. The 160 GiB executable tmpfs includes the bootstrap copy and
is charged in the proposed 208 GiB producer. Archive and other home costs
are capped at 20 GiB plus 80 MiB. These are proposals pending the later
full production quote, including guard, controller and actual dependencies.

## Static review and compiler sealing

Run from the clean, published operator checkout. Preserve the exact five
donor source blobs. A later additive merge is permitted if it contains this
operator and leaves its inputs unchanged. The two steps derive the aggregate
from the actual publication, template, immutable prerequisite and artifacts.

```sh
P="$PWD/scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_guard"
R="$(git rev-parse HEAD)"
S=/home/ubuntu/.jetstreamer-private/227-98265248-guard-compiler-stage-dec13-v1
K=/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v1
sudo -n /usr/bin/python3 -IB "$P/test_guard.py" -v
sudo -n /usr/bin/python3 -IB "$P/prepare.py" review --revision "$R"
sudo -n /usr/bin/python3 -IB "$P/prepare.py" seal --revision "$R" --aggregate "$REVIEW_SHA256" --stage "$S"
```

The second command reports the aggregate as `sha256`. The third consumes
that same reviewed value. It writes the stage and seals a new package.
Neither step samples the host or launches a compiler.

## Actual bounded qualification

The guard compiler requires a fresh census through the accepted V4
f6c93bf1 release, a full e38a73d5 fit with 2755ff6a controller accounting
and at least 180 seconds plus 90 seconds of reporting headroom.
It uses CPUs 38–39 with siblings 102–103 excluded, 4 GiB RAM, no swap,
a private 512 MiB temporary directory charged inside the memory limit,
and 128 MiB persistent space. The next report always supersedes its predecessor.

```sh
sudo -n /usr/bin/python3 -IB "$K/qualify.py" run --report "$COMPLETION" --report-sha256 "$COMPLETION_SHA256"
```

For E231 admitted since the cut, append `--registration231` with the
actual registration digest. Match the current owner, guard, watcher and
protected producer release to the original verification release.
For E253 delivery completed since the cut, append `--completion253` with
the exact PID 1 success and readback completion digest. Neither transition
permits substituting a proposal for a real receipt.

The qualifier collects through physical release. If only collection was
interrupted, `qualify.py collect` resumes that step before any drain was
written. Keep every failed generation. Expect seven exact selections,
87 successful tests and one inherited ignored namespace test. The only
future guard authority is the actual accepted-build.json from this package.
An inert startup trial, enrollment and an independent production fit remain
separate requirements.
