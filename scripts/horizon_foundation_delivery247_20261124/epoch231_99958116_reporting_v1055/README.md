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
