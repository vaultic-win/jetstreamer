"""Package the exact native build and qualify its original indexes."""
from hashlib import file_digest
from pathlib import Path
import subprocess

ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch169-from-73375639-20261130-v1")
STAGE = ROOT / "native-controller-source/scripts/horizon_epoch169_hourly_retry/stage169_after_73375639.py"


if __name__ == "__main__":
    completion = ROOT / "native-build-v1/COMPLETED.json"
    with completion.open("rb") as receipt:
        digest = file_digest(receipt, "sha256").hexdigest()
    operator = ["/usr/bin/python3", "-IB", str(STAGE)]
    subprocess.run([*operator, "package", str(completion), digest], check=True)
    subprocess.run([*operator, "indexes"], check=True)
