"""E212 verification integration for E256 delivery. No replay or verifier launch."""
from pathlib import Path
import hashlib
import json
import runpy

source=Path(__file__).resolve().with_name("transition.py")
assert hashlib.sha256(source.read_bytes()).hexdigest()=="c1faf2d79ed57c44966da91d4897bc989179f36192b0d084b43825731f901c26"
operator=runpy.run_path(str(source),init_globals={"EPOCH":212})
evidence=operator["evidence"]
if __name__=="__main__":
    print(json.dumps(operator["main"](),sort_keys=True))
