# Epoch 256 claim rollover after the Git preflight repair

Use this renderer while deriving the next report from the v1005 source. It reads the five pinned Python templates, applies the E256 changes in memory, parses them and returns strings. It writes no files, runs no report and issues no admission.

```python
import runpy
from pathlib import Path

operator = Path('scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair')
renderer = runpy.run_path(str(operator/'rollover.py'))
templates = renderer['bundle']('report256-v1006-v1.py')
```

| Key | Use in the new report |
| --- | --- |
| helper | The new report256 helper. Write exactly the returned UTF-8 text so the other four pins match. |
| config | Start from reporting-config-v1005-v3 with the narrow claim transition. |
| accept | Start from accept-native-v1005-v11 with archived evidence and the previous failure's next action scoped to its original claim. |
| root | Start from run-v1005-current-phases-v18 with the old claim opened in its actual custody location. |
| publisher | Start from publish-scheduled-v1005-root-v15 with the old failure display limited to its original claim. |

The four callers still contain v1005 schedule, previous board, facts, other lanes and script names. Apply the reviewed next-cycle changes, pins and normal report wrappers separately. For callers already edited, `renderer['render'](role, source, new_name, previous_name)` requires the v1005 helper digest and the original E256 anchors exactly once. A changed source anchor requires review. Leave the embedded v1004 failed observation and its digest unchanged. Keep existing scheduled generations intact.

For the original inactive failure, use the unchanged original claim and unchanged state. For the accepted retry, supply the real new pipeline claim digest through `--pipeline256` and the actual v1005 reporting pair through `--controls` in native path, native digest, fleet path, fleet digest order. The E266 report pair has native digest 44687f43 and fleet digest cbfc6555. The E256 dispatcher and its Git-aware launch helper remain independently pinned. If the report pair changes, reconcile the new pair in the existing report controls and helper together.

The helper requires a genuine retry claim. It cannot represent a state between failure retention and successful admission. The original failed unit, owner, paths, retained directory entries and intent are bound to the historical failure. Only the original three JSON references can move in the new plan. The operational log stays private. The new service must supply the exact control and build evidence, original qualification, scoped reader preflight and matching invocation. No access token, socket name, environment or key is copied into the report.

Require actual completion before `--completed256`, and verified conditional cleanup before `--deleted256`. The existing report checks for authenticated inventory, unchanged replay status, sidecar races, playback, verified drain and deletion remain in effect.

Run `sudo -n /usr/bin/python3 -IB scripts/horizon_foundation_delivery247_20261124/epoch256_git_repair/test_rollover.py` from the isolated checkout for the offline tests. They use pinned historical controls and the v1004 fleet plan. New retry receipts are synthetic and stay in memory. No actual report, remote service or new uploader is tested.
