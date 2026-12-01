"""Continue native status reconciliation with the sealed split-227 adapter."""
import hashlib
import json
from pathlib import Path
import runpy
import sys


def run_native_binding(path, version):
    control = Path(__file__).resolve().parent
    release = Path("/var/lib/jetstreamer/horizon227-split-native-status-binding-v1/acceptance.json")
    assert release.stat().st_uid == 0 and not release.stat().st_mode & 0o222
    record = json.loads(release.read_bytes())
    path = Path(path)
    assert path == control / "native_binding_replays_260_split227.py"
    assert path.resolve() == path and path.stat().st_uid == 0 and not path.stat().st_mode & 0o222
    assert {"path":str(path), "sha256":hashlib.sha256(path.read_bytes()).hexdigest()} == record["successor_binding"]
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import diagnostic296_meter
    import epoch266_extension_cadence_v3
    import epoch266_115013869_cadence
    import epoch266_115021104_cadence
    import delivery261_staged
    epoch266_extension_cadence_v3.install_meter(diagnostic296_meter)
    epoch266_115013869_cadence.install_meter(diagnostic296_meter)
    epoch266_115021104_cadence.install_meter(diagnostic296_meter)
    sys.modules["delivery261"] = delivery261_staged
    sys.argv = [str(path), version]
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    command, path, version = sys.argv[1:]
    assert command == "--run-native-binding"
    run_native_binding(path, version)
