"""Run the exact same-cutoff reconciliations in the admitted native unit."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys

KIT = Path("/var/lib/jetstreamer/horizon229-98977566-trace-fleet-v1")
UNIT = "qa-foundation-229-98977566-trace-same-cutoff-v2.service"

def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def bound(ref):
    assert digest(ref["path"]) == ref["sha256"]
    return json.loads(Path(ref["path"]).read_bytes())

def main():
    assert __debug__ and os.geteuid() == 0 and os.sched_getaffinity(0) == {24, 25}
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    arg, sha = sys.argv[1:]
    terms = bound({"path": arg, "sha256": sha})
    assert terms["home_bytes"] == 64 << 20 and terms["memory_bytes"] == 4 << 30
    assert terms["publication_authorized"] is False
    scope = Path(arg).parent
    assert scope.parent == KIT and scope.name.startswith("qualify-")
    base = bound(terms["previous_release"])["fleet"]
    next_image = bound(bound(terms["build_drain"])["build"])["artifacts"]["jetstreamer-r2"]
    plan = bound(terms["source_plan"])
    for name, image in (("baseline", base), ("candidate", next_image)):
        assert digest(image["path"]) == image["sha256"]
        path = scope / (name + "-plan.json")
        output = scope / (name + ".json")
        assert json.loads(path.read_bytes()) == plan | {"output": str(output)}
        with (scope / (name + ".log")).open("xb") as log:
            subprocess.run([image["path"], "fleet-reconcile", str(path), "--plan-sha256", digest(path)],
                           stdout=log, stderr=subprocess.STDOUT, timeout=95, check=True)
        assert output.stat().st_size < 8 << 20

if __name__ == "__main__":
    main()
