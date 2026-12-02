"""Render the existing Foundation cadence with the exact epoch 258 recovery owner."""

import hashlib
from pathlib import Path
import sys


CONTROL = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
PREVIOUS = CONTROL / "cycle-epoch227-98103492-repair-v1.py"
PREVIOUS_SHA = "3d978384e1228d614d69dad4d46b22eed66ded8b7d06393c5f6a7501fc133df9"


def render(raw):
    assert hashlib.sha256(raw).hexdigest() == PREVIOUS_SHA
    source = raw.decode()
    changes = (
        ("import delivery261_258_retry as delivery261",
         "import delivery261_258_recovery as delivery261"),
        ('        return retry258.observer(cfg["delivery258_claim"])',
         '        claim = cfg["delivery258_claim"]\n'
         '        if claim.get("retry_unit") == delivery261.RECOVERY_UNIT258:\n'
         '            return Path(delivery261.image("observer", "jetstreamer-horizon-observe", 258))\n'
         '        return retry258.observer(claim)'),
        ('    assert repair_release["cycle"] == sealed_226_file(Path(__file__))',
         f'    assert repair_release["cycle"] == sealed_226_file(Path({str(PREVIOUS)!r}))'),
    )
    for old, new in changes:
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    compile(source, "cycle-epoch258-staged-recovery-v1.py", "exec")
    return source.encode()


if __name__ == "__main__":
    destination = Path(sys.argv[1])
    with destination.open("xb") as stream:
        stream.write(render(PREVIOUS.read_bytes()))
