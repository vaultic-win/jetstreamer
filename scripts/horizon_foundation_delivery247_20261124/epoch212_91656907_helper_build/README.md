# Epoch 212 helper qualification metadata

This prepares only the small runtime helper for 91656907. It never rebuilds the parent
or worker. Source/census/compilation/runtime deployment remain root-controlled.

After publication of the runtime source f0fe4bda and these operator files, prepare a new
metadata stage with `sudo -n python3 -IB prepare.py ABSOLUTE_FRESH_STAGE`. The preparer
pins accepted 231 v2 native release e31dcf21 / artifact 4fa49ff2. If a later donor is
required, qualify an explicit metadata transition before sealing; do not edit sealed kits.
The accepted Bank-aware `live()` function is unchanged. Proposed CPU 30–31 and siblings
94–95, 1 GiB noswap, 128 MiB persistent, 120 s remain unreserved.

Root seals `deployment-plan.json` with the accepted Rust deployment sealer and creates
only the kit's root-owned output directory. Root then runs the sealed `admit.py` once.
The build executes both exact donor rustc vectors with identical features/dependency pins,
all ten normal tests, and both ignored real-receipt tests separately. The real tests read
small private receipts and hash the parent/worker executables; they do not scan archives,
index data or snapshot payloads. Predecessor archive access is stat-only. CAP_DAC_READ_SEARCH
and read-only home/system mounts retain the accepted private receipt access route.

After actual service exit, root runs sealed `verify-drain.py`. It requires actual PID1
success and physical drain, exact source identities/Git bytes, dependencies, ten named
normal executions and both actual ignored executions. Checkout source uses the accepted
231 corrected source custody predicate, not the immutable deployment-file predicate.
No acceptance is produced by source preparation. Any test failure blocks acceptance.

Only after `accepted-build.json` exists may the helper stage namespace/runtime metadata.
See the existing epoch212_91656907_retained/README.md for the exact request and fixture.
Actual namespace remains CPU40+guard44 / 3 GiB / 144 MiB / 90 s, under a separate root fit.
The two real helper tests do not prove namespace UID access or kernel noexec: the actual
fixture must prove both. No replay qualification follows from this helper alone.
