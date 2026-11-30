"""Enroll the staged 226 owner through the versioned Foundation cadence."""

import hashlib
from pathlib import Path
import sys


PREDECESSOR = "cycle-epoch266-extension-v3.py"
PREDECESSOR_SHA = "e414e84fa37133a4efd38e6c023abd4e3f38b2d5383b379a89db3ae0f744d519"
ADAPTER = "delivery261_staged"


def render_successor(base):
    assert hashlib.sha256(base).hexdigest() == PREDECESSOR_SHA
    code = base.decode("utf-8")

    def replace(old, new, count=1):
        nonlocal code
        assert code.count(old) == count, old
        code = code.replace(old, new)

    replace('extension["successor_cycle"] == sealed_226_file(Path(__file__))',
            'extension["successor_cycle"] == sealed_226_file(T / "' + PREDECESSOR + '")')
    replace('Path(delivery261.__file__)', 'T / "delivery261.py"', count=2)
    replace("import delivery261\n",
            f"import {ADAPTER} as delivery261\nimport epoch226_staged_cadence\n")
    replace("def observe_image():\n", """def observe_image():
    active_226 = cfg.get("delivery226_claim") or {}
    if active_226.get("retry_unit") == delivery261.STAGED_UNIT226:
        return Path(delivery261.image("observer", "jetstreamer-horizon-observe", 226))
""")
    replace("        fleet_image = Path(delivery261.image('fleet', 'jetstreamer-r2', 226))",
            """        historical = bound(sealed_226_file(delivery261.RELEASE226 / "acceptance.json"))
        fleet_image = Path(publication_handoff.checked_image(historical["fleet"]))""")
    anchor = '    cohort = hashlib.sha256(cohort.encode("utf-8")).hexdigest() + "-extension266"\n'
    replace(anchor, anchor + """
    if delivery_226 is not None and delivery_226[1]["unit"] == delivery261.STAGED_UNIT226:
        staged_release = delivery261.staged_release226()
        assert staged_release["controller"] == sealed_226_file(Path(__file__))
        assert staged_release["delivery_adapter"] == sealed_226_file(Path(delivery261.__file__))
        assert publication_handoff.checked_image(staged_release["previous_fleet"]) == str(fleet_image)
        fleet_image = Path(publication_handoff.checked_image(staged_release["fleet"]))
        add(plan["gates"]["226"], staged_release["reader_plan"])
        cohort += "-staged226"
""")
    replace('    cmd = [sys.executable, "-B", epoch266_extension_cadence.__file__,\n',
            '    cmd = [sys.executable, "-B", epoch226_staged_cadence.__file__,\n')
    compile(code, "cycle-epoch226-staged-delivery-v1.py", "exec")
    return code.encode("utf-8")


def run_native_binding(path, version):
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import delivery261_staged
    import epoch266_extension_cadence_v3

    sys.modules["delivery261"] = delivery261_staged
    epoch266_extension_cadence_v3.run_native_binding(path, version)


if __name__ == "__main__":
    if sys.argv[1] == "--run-native-binding":
        run_native_binding(*sys.argv[2:])
    else:
        predecessor, destination = map(Path, sys.argv[1:])
        with destination.open("xb") as output:
            output.write(render_successor(predecessor.read_bytes()))
