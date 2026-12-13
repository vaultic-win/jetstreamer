# Current E227 and the joint E231/E229 report

This generator transforms eleven authenticated report sources in memory. It does not run a reporter. Use the original additive E227 V7 packet with its genuine launch and installation. Add the joint packet only after the dispatcher transition, as described in [the joint packet instructions](../epoch231_99958116_after227_dec13/REPORTING.md). The historical phase CLI alone does not supply those packets.

## Source rendering

Start with the independently verified name-to-SHA mapping for the exact eleven role files and a dictionary of their unchanged UTF-8 text. For the original V1055 input, use only the names ending in `-joint227v7c.py` from `outputs-v1055-joint227v7c.json` (SHA-256 `62f522a04ac36baec737ffad9fdeb03e8f5f4c0b2b2fb1393bf931312241e58a`). The generator pins its sorted mapping. For the E227 repair alone set `joint=False`. Use a new destination and preserve all source files.

```python
import runpy
t = runpy.run_path(str(directory / 'adapt.py'))
new = t['adapt'](roles, pins, joint=True)
receipt = t['inspect'](roles, new, joint=True)
```

For a separately authenticated roll of the E227-only repair, pass the exact suffix and independently authenticated SHA of the sorted, JSON-encoded filename-to-hash map to both functions. Rolling the cut number, history and external role references remains a separate operation.

```python
settings = dict(joint=True, suffix='-joint227v7d.py', expected=verified_manifest_sha)
new = t['adapt'](roles, pins, **settings)
receipt = t['inspect'](roles, new, **settings)
```

V1055 original sources yield the following SHA-256 values for the sorted output maps from `inspect`.

| Transform | Suffix | SHA-256 |
| --- | --- | --- |
| E227 | `-joint227v7d.py` | `b06155787c97a2c82fab5bf1592b0648946eb0c6127ee7f53367d52d79cdde38` |
| Joint, directly or after E227 | `-joint231229b.py` | `0fc271073c9845c6f14536dcea6206bbf90d456c3ba557488c635c3ae49ceaf6` |

## Evidence and tests

Each substituted producer must match its registration, process, invocation and active fleet row. The permitted activation sequence is a completed dispatcher transition with no new producer, then E231, then E231 plus E229. A closed owner retains its registration. Fresh verification evidence remains mandatory for progress credit.

The fleet reads evidence as JSON. The E227 review independently hashes the four supplemental files and two original verifier actors, keeping their references under `checked_source_files`. The joint review also verifies the 19 original and replacement non-JSON members and one verifier actor per registered replacement. The JSON scopes, seals, and all existing acceptance evidence stay bound.

Run `test_live.py` and `test_joint_live.py` with `/usr/bin/python3 -IB` for ten offline cases. These use source and synthetic metadata only. The resulting tests and static hashes do not establish an observed cut, a dispatcher change, replay progress or completed verification.

## Use the E227 split-worker supplement

For V1056g use only the eleven entries ending in `-joint227v7g.py` in
`outputs-v1056-joint227v7g.json`, SHA-256
`05ed8da6c17a64275a5c31b2f3b359a629b8c51d170b487bbc1ddce309fe081f`.
The independent digest of their sorted source map is
`71a43996405da2df09f4b4cd43affff7646136390651f7a716404ca810fb508b`.

```python
new, receipt = t['adapt_split'](roles, pins)
```

This is an in-memory static test vector. V1056 retains its own reuse-only
and late-publication branches. For a genuine subsequent cadence, first
perform the ordinary roll, removing the V1056-only branches. Independently
authenticate the new source map and pass its exact suffix and digest.

```python
new, receipt = t['adapt_split'](roles, pins, suffix=approved_suffix, expected=approved_digest)
```

The split source stays byte-identical to the V1056g module, SHA-256
`d913f94ec0f427ad55959c709b0b4b2494f4f5b467e3e1782ba94f272560a2b5`.
Both the original historical recheck and current outer check are required.
The verified E227 launch, original unavailable diagnostic, two guard
samples, process and archive identities, log prefix and same-cut progress
remain mandatory. The V1055 vectors above are for historical regression
tests only. They predate both the historical recheck correction and the
E227 supplement.
