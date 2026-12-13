"""E212 verification integration for E227 V7. No replay or verifier launch."""
from pathlib import Path
import hashlib
import json
import runpy

source=Path(__file__).resolve().with_name("transition.py")
assert hashlib.sha256(source.read_bytes()).hexdigest()=="ca012e667bdde08935a8a5440000e062956915e453b2bc1058de5f7a873318f8"
operator=runpy.run_path(str(source),init_globals={"EPOCH":212})
evidence=operator["evidence"]
if __name__=="__main__":
    print(json.dumps(operator["main"](),sort_keys=True))
