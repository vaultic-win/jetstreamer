"""Render the epoch 271 registration into the sealed Foundation cadence."""

import argparse
import hashlib
from pathlib import Path


CONTROL = Path("/var/lib/jetstreamer/horizon-seven-publication-controller-v222")
PREVIOUS = CONTROL / "cycle-epoch258-current-recovery-measured-timing-v3.py"
PREVIOUS_SHA = "66aaa97a07a1d5e1e02d3dbc321f892a951ff4c951d2f2a458b002604a336e8f"
PREVIOUS_ADAPTER = CONTROL / "delivery261_258_current_recovery.py"
PREVIOUS_ADAPTER_SHA = "f024111cea4661507c4f9c901f1d8a641bedee275ee9b30fac0c231a2e4c7357"
PREVIOUS_BINDING = CONTROL / "native_binding_replays_260_checkpoint227_v1.py"
PREVIOUS_BINDING_SHA = "456137fb0103584aecd8fdb78eeb9fc4f55e67081268d14a23e614496f5e7f6b"
RELEASE = CONTROL.parent / "horizon271-ordinary-delivery-cadence-v2/acceptance.json"
CONTROLLER = "epoch271_delivery_cadence_v2.py"
ADAPTER = "delivery261_271_v2.py"
CYCLE = "cycle-epoch271-ordinary-delivery-v2.py"
BINDING = "native_binding_epoch271_ordinary_delivery_v2.py"


def replace_once(code, original, replacement):
    if code.count(original) != 1:
        raise ValueError(f"Missing or ambiguous cadence anchor {original!r}")
    return code.replace(original, replacement, 1)


def render_cycle(raw):
    if hashlib.sha256(raw).hexdigest() != PREVIOUS_SHA:
        raise ValueError("Foundation cadence predecessor changed")
    code = raw.decode()
    edits = [
        ("import delivery261_258_current_recovery as delivery261", f"import {ADAPTER.removesuffix('.py')} as delivery261"),
        ("delivery_262 = delivery261.registered(262)\ncurrent_reader_deliveries = {258:",
         "delivery_262 = delivery261.registered(262)\ndelivery_271 = delivery261.registered(271)\n"
         "current_reader_deliveries = {271: delivery_271, 258:"),
        ("def observe_image():\n    if cfg.get(\"delivery258_claim\"):",
         "def observe_image():\n    if cfg.get(\"delivery271_claim\"):\n"
         "        return Path(delivery261.image(\"observer\", \"jetstreamer-horizon-observe\", 271))\n"
         "    if cfg.get(\"delivery258_claim\"):"),
        ("    retained288_resource.register(plan, out, ref(obs), record)\n",
         "    retained288_resource.register(plan, out, ref(obs), record)\n"
         "    if delivery_271 is not None:\n"
         "        delivery261.register_fleet(plan, delivery_271, bool(cfg.get(claim_key(271))) and 271 not in closed, add, 271)\n"
         "        cohort += \"-delivery271-\" + delivery_271[0][\"sha256\"]\n"),
        ("        if e in focused_foundation_status.REGISTRATIONS and e not in replays:\n",
         "        if e in focused_foundation_status.REGISTRATIONS and e not in replays and not (e == 271 and cfg.get(claim_key(e))):\n"),
        ('str(T / "epoch258_current_recovery_native_status_v2.py"),\n           "--run-native-binding",',
         f'str(T / "{CONTROLLER}"),\n           "--run-native-binding",'),
    ]
    for original, replacement in edits:
        code = replace_once(code, original, replacement)
    compile(code, CYCLE, "exec")
    return code.encode()


def render_adapter(raw):
    if hashlib.sha256(raw).hexdigest() != PREVIOUS_ADAPTER_SHA:
        raise ValueError("Foundation delivery adapter predecessor changed")
    code = raw.decode()
    edits = [
        ('\n\ndef scope(epoch):\n', '''

STATE271 = V / "horizon271-current-reader-delivery-v1"
PLAN271 = V / "horizon271-current-reader-plan-v1/reader-plan.json"
UNIT271 = "horizon-upload-271-current-reader-v1.service"
RELEASE271 = V / "horizon271-ordinary-delivery-cadence-v2"


def scope(epoch):
    if epoch == 271:
        return STATE271, STATE271, UNIT271, ref(PLAN271) if PLAN271.is_file() else None
'''),
        ('    if epoch == 226:\n        assert reader is not None\n', '''    if epoch == 271:
        handoff = bound(booking["handoff"])
        fit = bound(booking["storage_quote"])
        assert booking["schema"] == "foundation-epoch271-delivery-booking-v1"
        assert launch["schema"] == "foundation-epoch271-current-reader-delivery-launch-v1"
        assert handoff["schema"] == "foundation-epoch271-ordinary-reader-plan-preparation-v1"
        assert handoff["reader_plan"] == reader and booking["staging_copy_required"] is False
        assert fit["schema"] == "foundation-epoch271-delivery-roster-binding-v1"
        assert fit["capacity"]["fits"] and fit["delivery_quote"]["handoff"] == booking["handoff"]
        assert fit["delivery_quote"]["candidate"] == handoff["candidate"]
        assert launch["argv"] == booking["argv"] and booking["epoch"] == 271 and booking["unit"] == unit
    if epoch == 226:
        assert reader is not None
'''),
        ('def source_archive(booking, epoch):\n    if epoch == 226:', '''def source_archive(booking, epoch):
    if epoch == 271:
        source = bound(booking["handoff"])["candidate"]
        assert source["path"].endswith("/output/epoch-271.jet")
        return dict(source, identity={"length": source["bytes"]})
    if epoch == 226:'''),
        ('def image(kind, name, epoch=261):\n    _, _, unit, reader = scope(epoch)\n', '''def image(kind, name, epoch=261):
    _, _, unit, reader = scope(epoch)
    if epoch == 271:
        release = bound(ref(RELEASE271 / "acceptance.json"))
        assert release["schema"] == "foundation-epoch271-ordinary-delivery-cadence-v1"
        assert release["unit"] == unit and not release["publication_authorized"]
        assert release[kind]["path"] == str(RELEASE271 / name)
        return publication_handoff.checked_image(release[kind])
'''),
        ('    prior_owner = None\n    if epoch == 252:', '''    prior_owner = None
    if epoch == 271:
        status_owner = bound(bound(statuses[epoch])["intent"])["owner"]
        if status_owner.get("claim") is None:
            measured = bound(booking["storage_quote"])
            terminal = bound(measured["delivery_quote"]["replay_terminal"])
            producer = terminal["producer"]
            assert terminal["epoch"] == 271 and terminal["verification_tail_checkpoint_verified"]
            assert (status_owner["Id"], status_owner["InvocationID"]) == (producer["Id"], producer["InvocationID"])
            prior_owner = status_owner
    if epoch == 252:'''),
    ]
    for original, replacement in edits:
        code = replace_once(code, original, replacement)
    compile(code, ADAPTER, "exec")
    return code.encode()


def render_binding(raw):
    if hashlib.sha256(raw).hexdigest() != PREVIOUS_BINDING_SHA:
        raise ValueError("Foundation status binding predecessor changed")
    code = replace_once(raw.decode(), "import delivery261\n", f"import {ADAPTER.removesuffix('.py')} as delivery261\n")
    roster = "(226, 252, 258, 260, 261, 262)"
    if code.count(roster) != 3:
        raise ValueError("Foundation status binding roster changed")
    code = code.replace(roster, "(226, 252, 258, 260, 261, 262, 271)")
    compile(code, BINDING, "exec")
    return code.encode()


def run_native_binding(previous, version):
    import runpy
    import sys

    sys.path.insert(0, "/var/lib/jetstreamer/horizon249-delivery-v214-tools")
    from ordinary249.delivery248 import bound, ref
    import epoch258_current_recovery_native_status_v2 as predecessor

    release = bound(ref(RELEASE))
    assert release["schema"] == "foundation-epoch271-ordinary-delivery-cadence-v1"
    assert release["binding"] == ref(CONTROL / BINDING)
    assert release["adapter"] == ref(CONTROL / ADAPTER)
    assert release["controller"] == ref(Path(__file__)) and not release["publication_authorized"]
    assert hashlib.sha256(PREVIOUS_BINDING.read_bytes()).hexdigest() == PREVIOUS_BINDING_SHA
    original = runpy.run_path
    ran = False

    def run_path(path, *args, **kwargs):
        nonlocal ran
        if Path(path) == PREVIOUS_BINDING:
            assert not ran
            ran = True
            path = str(CONTROL / BINDING)
        return original(path, *args, **kwargs)

    runpy.run_path = run_path
    try:
        predecessor.run_native_binding(previous, version)
        assert ran, "Epoch 271 cadence did not select the expected native status binding"
    finally:
        runpy.run_path = original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--run-native-binding", nargs=2, metavar=("PREDECESSOR", "VERSION"))
    args = parser.parse_args()
    if args.run_native_binding:
        if args.output is not None:
            parser.error("Choose a render directory or run the existing status binding")
        run_native_binding(*args.run_native_binding)
        return
    if args.output is None:
        parser.error("The render output directory is required")
    cycle = render_cycle(PREVIOUS.read_bytes())
    adapter = render_adapter(PREVIOUS_ADAPTER.read_bytes())
    binding = render_binding(PREVIOUS_BINDING.read_bytes())
    args.output.mkdir(mode=0o700)
    for name, contents in ((CYCLE, cycle), (ADAPTER, adapter), (BINDING, binding)):
        with (args.output / name).open("xb") as stream:
            stream.write(contents)


if __name__ == "__main__":
    main()
