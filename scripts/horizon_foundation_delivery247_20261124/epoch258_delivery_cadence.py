"""Add the closed epoch 258 archive to the existing Foundation delivery cadence."""

import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import sys

BASE = Path("/var/lib/jetstreamer")
CONTROL = BASE / "horizon-seven-publication-controller-v222"
RELEASE = BASE / "horizon258-delivery-cadence-v1/acceptance.json"
PREVIOUS_CYCLE = "cycle-epoch229-98941808-candidate-v1.py"
PREVIOUS_BINDING = "native_binding_replays_260_demotion229_98941808_candidate_v1.py"
CYCLE = "cycle-epoch258-current-reader-delivery-v1.py"
BINDING = "native_binding_epoch258_delivery_v1.py"
PREVIOUS_CYCLE_SHA = "70161bf1dde0a62c98ff05575e783f2bca835688e22f91c78beff9eed384a2a5"
PREVIOUS_BINDING_SHA = "0a5f8916723bf9a2abd05852244a4635b3a37c8fa1b49b32d99e0a1721635bc8"


def render_cycle(raw):
    assert hashlib.sha256(raw).hexdigest() == PREVIOUS_CYCLE_SHA
    code = raw.decode()

    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)

    replace(
        "import delivery261_staged as delivery261\n",
        "import delivery261_258 as delivery261\nimport epoch258_delivery_cadence as delivery258\n"
        "delivery258.checked_release()\n",
    )
    replace(
        "sealed_226_file(Path(delivery261.__file__))",
        'sealed_226_file(T / "delivery261_staged.py")',
    )
    replace(
        "delivery_262 = delivery261.registered(262)\ncurrent_reader_deliveries = {",
        "delivery_258 = delivery261.registered(258)\n"
        "delivery_262 = delivery261.registered(262)\ncurrent_reader_deliveries = {258: delivery_258, ",
    )
    replace(
        "def observe_image():\n",
        "def observe_image():\n"
        "    if cfg.get(\"delivery258_claim\"):\n"
        "        return delivery258.observer()\n",
    )
    replace(
        'candidate229_release["cycle"] == sealed_226_file(Path(__file__))',
        f'candidate229_release["cycle"] == sealed_226_file(T / "{PREVIOUS_CYCLE}")',
    )
    anchor = '    closed_candidate = candidate229.register(plan)\n'
    replace(anchor, anchor + """
    if delivery_258 is not None:
        delivery261.register_fleet(plan, delivery_258, bool(cfg.get(claim_key(258))) and 258 not in closed, add, 258)
        add(plan["gates"]["258"], delivery258.release_reference())
        cohort += "-delivery258"
""")
    replace(
        '    cmd = [sys.executable, "-B", candidate229.__file__,\n'
        '           "--run-native-binding", binding_script, str(n)]\n',
        '    cmd = [sys.executable, "-B", delivery258.__file__,\n'
        '           "--run-native-binding", binding_script, str(n)]\n',
    )
    compile(code, CYCLE, "exec")
    return code.encode()


def render_binding(raw):
    assert hashlib.sha256(raw).hexdigest() == PREVIOUS_BINDING_SHA
    code = raw.decode()
    units = "(226, 252, 260, 261, 262)"
    assert code.count(units) == 3
    code = code.replace(units, "(226, 252, 258, 260, 261, 262)")
    compile(code, BINDING, "exec")
    return code.encode()


def sealed(path, sha=None):
    metadata = path.lstat()
    assert path.resolve(strict=True) == path
    assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0 and metadata.st_nlink == 1
    assert not metadata.st_mode & 0o222
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    assert sha is None or actual == sha, path
    return {"path": str(path), "sha256": actual}


def release_reference():
    return sealed(RELEASE)


def checked_release():
    reference = release_reference()
    loaded = json.loads(RELEASE.read_bytes())
    assert sealed(RELEASE) == reference
    assert loaded["schema"] == "foundation-epoch258-delivery-cadence-release-v1"
    assert loaded["epoch"] == 258 and loaded["publication_admitted"] is False
    assert loaded["previous_cycle"] == sealed(CONTROL / PREVIOUS_CYCLE, PREVIOUS_CYCLE_SHA)
    assert loaded["previous_binding"] == sealed(CONTROL / PREVIOUS_BINDING, PREVIOUS_BINDING_SHA)
    assert loaded["cycle"] == sealed(CONTROL / CYCLE)
    assert loaded["binding"] == sealed(CONTROL / BINDING)
    assert loaded["adapter"] == sealed(CONTROL / "delivery261_258.py")
    assert loaded["controller"] == sealed(Path(__file__))
    return loaded


def observer():
    import publication_handoff

    release = checked_release()
    return Path(publication_handoff.checked_image(release["observer"]))


def run_native_binding(previous, version):
    checked_release()
    assert Path(previous) == CONTROL / PREVIOUS_BINDING
    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    import diagnostic296_meter
    import delivery261_258
    import epoch266_extension_cadence_v3
    import epoch266_115013869_cadence
    import epoch266_115021104_cadence
    import epoch266_115028054_cadence

    for extension in (epoch266_extension_cadence_v3, epoch266_115013869_cadence,
                      epoch266_115021104_cadence, epoch266_115028054_cadence):
        extension.install_meter(diagnostic296_meter)
    sys.modules["delivery261"] = delivery261_258
    path = CONTROL / BINDING
    sys.argv = [str(path), version]
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    if sys.argv[1] == "--run-native-binding":
        run_native_binding(*sys.argv[2:])
    else:
        mode, source, destination = sys.argv[1:]
        render = {"--cycle": render_cycle, "--binding": render_binding}[mode]
        content = render(Path(source).read_bytes())
        with Path(destination).open("xb") as output:
            output.write(content)
