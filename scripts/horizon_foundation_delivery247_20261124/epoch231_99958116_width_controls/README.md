# Retained epoch 231 producer quote for slot 99958116

The original admission failed before issuing a quote because the threshold was
eight CPUs. The four replay CPUs 16–19 plus guard 26 and watcher 27 total six.
The same six physical siblings stay protected. Earlier retained routes still
require eight CPUs. This package qualifies only native and fleet. The original
V4 collector, registration schema, installation, and verifier continue to use
the original verification release.

The private build revision is e52553e48fd3be46d680eee16fdfed5a1753b62f.
Its sole change is foundation_roster.rs. The two-parent restored revision
0aca3f9598c1fd5a3786acf11e1826c4cdc4c9a6 adds a byte-identical Rust alias
and width-alias.json. Merge the operator commit into the published branch
and preserve ancestry. Run the commands from the specified checkout so the
generated reviewer path and approved aggregate match.

## Static checks

```sh
W=/home/ubuntu/.jetstreamer-private
D=scripts/horizon_foundation_delivery247_20261124
P="$W/foundation231-width-controls-v1028-dec13/$D/epoch231_99958116_width_controls"
Q="$W/queue-audit-20261210.vrXfEf6g/231-99958116-width-v1028-dec13-v1"
H=0278f1a124b3cb32d38dbda73b738cf2d615026f7986f011b672bd5e1971007d
G=a895685a4d8c6371039a1360abe6b3cb8330197cd60ff389c2d67a1ad97176e4
sudo -n /usr/bin/python3 -IB "$P/test_controls.py" -v
sudo -n /usr/bin/python3 -IB "$P/prepare.py" review --preflight-sha "$H"
```

## Root actions after publication

```sh
sudo -n /usr/bin/python3 -IB "$P/prepare.py" prepare --preflight-sha "$H" --aggregate-sha "$G"
sudo -n /usr/bin/python3 -IB "$Q/seal-kits.py"
```

The prepared pair must hash to 4dcd45c578c4d92ab0f82496103c08f7bcc833ebd71291e5ebf0729d4f7b851e
and joint-review.json to 4e712e425d8113bf7b9afb3f3740d83fe1288e86c001bcab4bbc6c5113975a19.
The compiler packages each contain four read-only members. The width alias
is validated from Git. Any producer deployment must separately bind it.

## Root-timed serial qualification

```sh
sudo -n /usr/bin/python3 -IB "$Q/qualify.py" native fleet
```

The same qualifier accepts each role separately in order. Each stage takes
a fresh full quote under the current V4 release f6c93bf1. Each needs CPUs
8–11, excludes siblings 72–75, charges 6 GiB with no swap and 128 MiB
persistent storage. Timeouts are 180 seconds for native and 240 for fleet.
Acceptance requires PID 1 success and drain, all donor suites and exact tests,
the additional nonignored native width test, 169 native registry names,
and the same dependency maps apart from the one corrected roster digest.
The new native package has 208 exact tests and fleet retains 69.
Acceptance grants no replay or publication authority.
