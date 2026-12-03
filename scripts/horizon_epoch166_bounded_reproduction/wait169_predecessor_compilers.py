"""Book, build and seal the two exact workers after the pending replay handoffs."""

import json
from pathlib import Path
import subprocess
import sys
import time

recipe = Path(sys.argv[1])
operator_sha = sys.argv[2]
pricing = recipe.parent / "pricing-source/scripts/horizon_epoch166_bounded_reproduction"
sys.path.insert(0, str(pricing))
import restore169_predecessor as capacity

PRIORITY = (
    "horizon-control-thirtyseventh-live-turnover-20261203-v2.service",
    "horizon-control-147-seventh-after-verified-prefix-20261203-v3.service",
    "horizon-control-native-stage-guard-retry-72057246-20261203-v2.service",
    "horizon-control-replay-turnover-after-native-72057246-20261203-v1.service",
)
SEALER = "/usr/local/lib/jetstreamer/horizon-deployment-sealer-umask-20261021-v1/jetstreamer-seal-deployment"
SEALER_SHA = "e0d565f4450b25b527ffd4455a52e1861568548b826e86a6894a1ae127e811f3"
LIMIT = time.monotonic() + 13800


def window():
    try:
        for unit in PRIORITY:
            values = subprocess.check_output(
                ["/usr/bin/systemctl", "show", unit, "-pActiveState", "-pSubState", "--value"],
                timeout=12, text=True).split()
            if values and values[0] in ("active", "activating", "deactivating") and "exited" not in values:
                return False
        return capacity.restore_tool.deadline({"fleet": capacity.capture.latest_fleet()}) - time.time() > 690
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False


for slot in (73177185, 73224757):
    while not window():
        if time.monotonic() >= LIMIT:
            raise TimeoutError("no campaign window for the next epoch 169 worker build")
        time.sleep(10)
    result = subprocess.run([sys.executable, "-IB", str(recipe), "book", str(slot), operator_sha],
                            check=True, capture_output=True, text=True, timeout=900)
    print(result.stdout, end="", flush=True)
    plan = json.loads(result.stdout.splitlines()[-1])
    document = capacity.read(plan["plan"])
    destination = capacity.RUNTIME / f"epoch169-predecessor-{slot}-worker-20261203-v1"
    argv = [SEALER, plan["plan"]["path"], "--plan-sha256", plan["plan"]["sha256"], "--self-sha256", SEALER_SHA]
    if document["destination"] != str(destination) or plan["sealer_argv"] != argv or plan["replay_authorized"]:
        raise ValueError("different reviewed worker deployment")
    subprocess.run(argv, check=True, timeout=100)
    print(json.dumps(capacity.reference(destination / "deployment-seal-receipt.json")), flush=True)
