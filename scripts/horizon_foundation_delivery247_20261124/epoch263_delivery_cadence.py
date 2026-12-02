"""Enroll the epoch 263 current-reader uploader in the Foundation cadence."""

import argparse
import hashlib
from pathlib import Path


CONTROL = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
PREVIOUS = {
    "cycle-epoch227-98118328-v1.py": "c91e22aa75b858d6e1706dff1201abf44f03617300133892346fdc3bbc25d066",
    "delivery261_271_v2.py": "e8d60ff07aff47fdb8c8dcf40b0c179067f0b10e227559dc86d304643781e46a",
    "native_binding_epoch271_ordinary_delivery_v2.py": "819e52166a50d16620b8f7e941d8361deca5ec3d9353e84cb019692be45f5876",
}
CYCLE = "cycle-epoch263-ordinary-delivery-v1.py"
ADAPTER = "delivery261_263_v1.py"
BINDING = "native_binding_epoch263_ordinary_delivery_v1.py"
CONTROLLER = "epoch263_delivery_cadence.py"
RELEASE = CONTROL.parent / "horizon263-ordinary-delivery-cadence-v1/acceptance.json"


def read_predecessor(name):
    raw = (CONTROL / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PREVIOUS[name]:
        raise ValueError(f"Cadence predecessor changed at {name}")
    return raw.decode()


def replace(code, old, new, *, count=1):
    if code.count(old) != count:
        raise ValueError(f"Unexpected cadence predecessor count for {old!r}")
    return code.replace(old, new)


def render_cycle(code):
    edits = (
        ("import delivery261_271_v2 as delivery261", "import delivery261_263_v1 as delivery261"),
        ("delivery_271 = delivery261.registered(271)\ncurrent_reader_deliveries = {271:",
         "delivery_271 = delivery261.registered(271)\ndelivery_263 = delivery261.registered(263)\n"
         "current_reader_deliveries = {263: delivery_263, 271:"),
        ("def observe_image():\n    if cfg.get(\"delivery271_claim\"):",
         "def observe_image():\n    if cfg.get(\"delivery263_claim\"):\n"
         "        return Path(delivery261.image(\"observer\", \"jetstreamer-horizon-observe\", 263))\n"
         "    if cfg.get(\"delivery271_claim\"):"),
        ('    if delivery_271 is not None:\n        delivery261.register_fleet',
         '''    if delivery_263 is not None:
        delivery261.register_fleet(plan, delivery_263, bool(cfg.get(claim_key(263))) and 263 not in closed, add, 263)
        cohort += "-delivery263-" + delivery_263[0]["sha256"]
    if delivery_271 is not None:
        delivery261.register_fleet'''),
        ("not (e == 271 and cfg.get(claim_key(e)))", "not (e in (263, 271) and cfg.get(claim_key(e)))"),
        ('str(T / "epoch227_following_cadence_v1.py"),\n           "--run-native-following",',
         f'str(T / "{CONTROLLER}"),\n           "--run-native-binding",'),
    )
    for old, new in edits:
        code = replace(code, old, new)
    return code


def render_adapter(code):
    edits = (
        ("\n\ndef scope(epoch):\n", '''

STATE263 = V / "horizon263-current-reader-delivery-v1"
PLAN263 = V / "horizon263-current-reader-delivery-prepare-v2/reader-plan.json"
UNIT263 = "horizon-upload-263-current-reader-v1.service"
RELEASE263 = V / "horizon263-ordinary-delivery-cadence-v1"


def scope(epoch):
    if epoch == 263:
        return STATE263, STATE263, UNIT263, ref(PLAN263)
'''),
        ('    if epoch == 271:\n        handoff = bound(booking["handoff"])', '''    if epoch == 263:
        fit = bound(booking["storage_quote"])
        handoff = bound(booking["handoff"])
        terminal = bound(booking["closed_producer"])
        assert booking["schema"] == "foundation-epoch263-delivery-booking-v1"
        assert launch["schema"] == "foundation-epoch263-current-reader-delivery-launch-v1"
        assert fit["schema"] == "foundation-epoch263-delivery-roster-binding-v1" and fit["capacity"]["fits"]
        quote = fit["delivery_quote"]
        assert (quote["handoff"], quote["reader_plan"], quote["archive_copy_bytes"]) == (booking["handoff"], reader, 0)
        assert handoff["terminal"] == terminal and terminal["archive"] == quote["archive"]
        assert booking["staging_copy_required"] is False and launch["argv"] == booking["argv"]
    if epoch == 271:
        handoff = bound(booking["handoff"])'''),
        ('    if epoch == 271:\n        release = bound(ref(RELEASE271', '''    if epoch == 263:
        release = bound(ref(RELEASE263 / "acceptance.json"))
        assert release["schema"] == "foundation-epoch263-ordinary-delivery-cadence-v1"
        assert release["unit"] == unit and release["reader_plan"] == reader and not release["publication_authorized"]
        return publication_handoff.checked_image(release[kind])
    if epoch == 271:
        release = bound(ref(RELEASE271'''),
        ("if epoch in (258, 260, 262):", "if epoch in (258, 260, 262, 263):"),
    )
    for old, new in edits:
        code = replace(code, old, new)
    return code


def render_binding(code):
    code = replace(code, "import delivery261_271_v2 as delivery261", "import delivery261_263_v1 as delivery261")
    return replace(code, "(226, 252, 258, 260, 261, 262, 271)",
                   "(226, 252, 258, 260, 261, 262, 263, 271)", count=3)


def run_binding(previous, version):
    import runpy
    import sys

    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    from ordinary249.delivery248 import bound, ref
    import epoch227_following_cadence_v1 as predecessor

    release = bound(ref(RELEASE))
    assert release["schema"] == "foundation-epoch263-ordinary-delivery-cadence-v1"
    assert release["controller"] == ref(Path(__file__)) and not release["publication_authorized"]
    assert release["binding"] == ref(CONTROL / BINDING) and release["adapter"] == ref(CONTROL / ADAPTER)
    original = runpy.run_path
    ran = False

    def use_delivery_binding(path, *args, **kwargs):
        nonlocal ran
        if Path(path) == CONTROL / "native_binding_epoch271_ordinary_delivery_v2.py":
            assert not ran
            path = str(CONTROL / BINDING)
            ran = True
        return original(path, *args, **kwargs)

    runpy.run_path = use_delivery_binding
    try:
        predecessor.run_following_native_binding(previous, version)
        assert ran, "Epoch 263 cadence did not select the enrolled status binding"
    finally:
        runpy.run_path = original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--render", type=Path)
    mode.add_argument("--run-native-binding", nargs=2, metavar=("PREDECESSOR", "VERSION"))
    args = parser.parse_args()
    if args.run_native_binding:
        run_binding(*args.run_native_binding)
        return
    products = zip(PREVIOUS, (CYCLE, ADAPTER, BINDING), (render_cycle, render_adapter, render_binding), strict=True)
    args.render.mkdir(mode=0o700)
    for predecessor, name, render in products:
        code = render(read_predecessor(predecessor))
        compile(code, name, "exec")
        with (args.render / name).open("xb") as stream:
            stream.write(code.encode())


if __name__ == "__main__":
    main()
