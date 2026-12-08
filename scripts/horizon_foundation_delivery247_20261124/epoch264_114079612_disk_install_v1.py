"""Stage, fit and install the qualified epoch 264 ext4 controls."""

import json
import os
from pathlib import Path
import sys
import time

sys.path[:0] = ["/var/lib/jetstreamer/horizon-seven-publication-controller-v222",
                "/var/lib/jetstreamer/horizon249-delivery-v214-tools"]

import epoch264_114079612_disk_launch as launch
import epoch264_114079612_disk_prepare as production
import foundation_264_114079612_disk_cadence as adapter


PRIOR_INSTALLATION = {
    "path": str(adapter.previous.RELEASE.with_name("installation.json")),
    "sha256": "dcdbf019842e6e48f93effb1d22bec0b338407cee405bff381da0ebe2ca33d84",
}
PRIOR_RELEASE = {
    "path": str(adapter.previous.RELEASE),
    "sha256": "1b06491de4f9e7e11b465f25498ac364199527a732df8a8a4ea148f290236275",
}
MODULES = (production, launch, adapter)
SOURCE_ROOT = "scripts/horizon_foundation_delivery247_20261124"
TIMER_FIELDS = "ActiveState,InvocationID,Unit,NextElapseUSecMonotonic"
BINDING = adapter.CONTROL / f"{adapter.__name__}.py"


def create(path, data, mode=0o400, group=None):
    if path.exists():
        info = path.lstat()
        assert path == path.resolve() and info.st_uid == 0 and (info.st_mode & 0o777) == mode
        assert group is None or info.st_gid == group
        assert path.read_bytes() == data, path
        return
    with path.open("xb") as stream:
        if group is not None:
            os.fchown(stream.fileno(), 0, group)
        os.fchmod(stream.fileno(), mode)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def predecessor(ops, require_idle=True):
    props = ops["props"]
    manager = props(ops["CADENCE"], ops["CADENCE_FIELDS"])
    if require_idle:
        assert (manager["ActiveState"], manager["Job"], manager["Result"]) == ("inactive", "", "success")
    install, release, parent = ops["live_release"](manager)
    assert install == PRIOR_INSTALLATION and release == PRIOR_RELEASE
    assert parent == adapter.previous.checked_release()
    return manager, parent


def stage(ops):
    predecessor(ops)
    bundle = production.bundle()
    assert production.reference(production.STATE / "profile.json", bundle["profile.json"]) == launch.PROFILE
    assert production.reference(production.STATE / "preflight.json", bundle["preflight.json"]) == launch.PREFLIGHT
    assert not production.ROOT.exists() and not (production.STATE / "admission.json").exists()
    for directory in (production.STATE, production.STATE / "assets"):
        directory.mkdir(mode=0o750, exist_ok=True)
        assert directory.resolve() == directory and directory.stat().st_uid == 0
        os.chown(directory, 0, 1000)
        os.chmod(directory, 0o750)
    for name, data in bundle.items():
        create(production.STATE / name, data, 0o440, group=1000)
    return {"profile": launch.PROFILE, "preflight": launch.PREFLIGHT, "admission_issued": False}


def qualified(ops, parent, reference):
    ref, bound = (ops[k] for k in ("reference", "bound"))
    proof = bound(reference)
    assert proof["schema"] == "foundation-epoch264-114079612-disk-fleet-qualification-v1"
    assert proof["previous_release"] == PRIOR_RELEASE and proof["same_cutoff_equivalent"] is True
    assert proof["admission_issued"] is proof["publication_authorized"] is False
    assert proof["profile"] == launch.PROFILE == ref(launch.PROFILE["path"])
    assert proof["preflight"] == launch.PREFLIGHT == ref(launch.PREFLIGHT["path"])
    assert ref(launch.STARTUP["path"]) == launch.STARTUP
    drain = bound(proof["build_drain"])
    assert drain["pid1_success_cursor"]
    build = bound(drain["build"])
    assert build["invocation_id"] == drain["invocation_id"]
    assert bound(build["recipe"])["previous_release"] == PRIOR_RELEASE
    assert build["compiled_sources"][adapter.OVERLAP_SOURCE] == adapter.OVERLAP_SHA
    assert build["compiled_sources"][adapter.RECOVERED_230_SOURCE] == adapter.RECOVERED_230_SHA
    assert adapter.VERIFIER_266_SOURCE in build["compiled_sources"]
    assert adapter.NATIVE_SOURCE in build["compiled_sources"]
    for key, name in (("roster", "horizon-native262-foundation-roster"), ("fleet", "jetstreamer-r2"),
                      ("collector", "horizon266-overlap-compare")):
        assert proof[key] == build["artifacts"][name] == ref(proof[key]["path"])
    if "previous_fleet" in proof:
        assert proof["previous_fleet"] == parent["fleet"]
    return proof


def fit(ops, proof):
    ref, bound = (ops[k] for k in ("reference", "bound"))
    directory = production.BASE / f"horizon262-foundation-roster-264-114079612-install-{time.time_ns()}"
    native_ref = json.loads(ops["run"](proof["roster"]["path"], str(directory), launch.FLAG, timeout=75))
    assert native_ref == ref(directory / "roster.json")
    quote = bound(native_ref)
    profile = bound(launch.PROFILE)
    launch.protected_floor(quote, profile)
    turnover, holder = launch.require_turnover(ops, quote)
    fixture = bound(profile["exact_disk_namespace_fixture"])
    return native_ref, {"turnover_230": turnover, "turnover_296_prefix_release": holder,
                        **launch.match_live(ops, quote, fixture)}



def stable_owners(fit):
    guards = set(fit["guard_units"])
    return guards, {unit: record for unit, record in fit["owners"].items() if unit not in guards}

def install(ops, before, parent, reference, proof, quote, live):
    ref, bound, props, run, publish = (ops[k] for k in ("reference", "bound", "props", "run", "publish"))
    cadence = ops["CADENCE"]
    timer_unit = ops["CADENCE_TIMER"]
    timer = props(timer_unit, TIMER_FIELDS)
    assert timer["ActiveState"] == "active" and timer["Unit"] == cadence
    on_success = set(props(cadence, "OnSuccess")["OnSuccess"].split())
    prior_installation = bound(PRIOR_INSTALLATION)
    prior_dropin = Path(prior_installation["dropin"]["path"])
    assert ref(prior_dropin) == prior_installation["dropin"]
    assert prior_dropin.stem.endswith("h")
    dropin = prior_dropin.with_name(prior_dropin.stem[:-1] + "i.conf")
    assert len(dropin.name) <= 255
    with ops["cycle_lock"]():
        assert predecessor(ops) == (before, parent) and ops["time_to_cadence"]() > 90
        assert props(timer_unit, TIMER_FIELDS) == timer
        assert set(props(cadence, "OnSuccess")["OnSuccess"].split()) == on_success
        profile = bound(launch.PROFILE)
        assert stable_owners(launch.match_live(
            ops, bound(quote), bound(profile["exact_disk_namespace_fixture"])
        )) == stable_owners(live)
        tip = ops["git"]("rev-parse", "origin/account-updates").decode().strip()
        for module in MODULES:
            local = Path(module.__file__).resolve()
            assert ops["git"]("show", f"{tip}:{SOURCE_ROOT}/{local.name}") == local.read_bytes()
            create(adapter.CONTROL / local.name, local.read_bytes())
        create(adapter.CYCLE, adapter.render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), BINDING))
        assert not dropin.exists() and all(p.name < dropin.name for p in dropin.parent.glob("*.conf"))
        release = dict(
            schema="foundation-epoch264-114079612-disk-fleet-release-v1",
            previous_release=PRIOR_RELEASE, previous_binding=parent["cadence_entry"],
            previous_roster=parent["roster"], previous_fleet=parent["fleet"],
            status_adoption=parent["status_adoption"], file_cache=parent["file_cache"], tools=parent["tools"],
            qualification=reference, binding=ref(BINDING), cadence_entry=ref(BINDING), cycle=ref(adapter.CYCLE),
            admission_authorized=False, publication_authorized=False,
            **{key: proof[key] for key in ("roster", "fleet", "collector", "profile", "preflight", "build_drain")},
        )
        adapter.RELEASE.parent.mkdir(mode=0o755, exist_ok=True)
        collector = Path(release["collector"]["path"])
        image = collector.read_bytes()
        assert production.sha(image) == release["collector"]["sha256"]
        create(launch.COLLECTOR, image, 0o500)
        launch.trusted_collector(ops, release)
        accepted = publish(adapter.RELEASE, release)
        checked = run("/usr/bin/python3", "-B", "-c",
                      f"import sys; sys.path[:0] = {[str(adapter.CONTROL), str(adapter.BASE / 'horizon249-delivery-v214-tools')]!r}; "
                      f"import {adapter.__name__}; {adapter.__name__}.checked_release()", timeout=30)
        assert not checked
        create(dropin, f"[Service]\nExecStart=\nExecStart=/usr/bin/python3 -B {BINDING} run\n".encode(), 0o444)
        try:
            run("systemctl", "daemon-reload", timeout=30)
            after = props(cadence, ops["CADENCE_FIELDS"])
            assert f"{BINDING} run ;" in after["ExecStart"] and not after["Job"]
            assert props(timer_unit, TIMER_FIELDS) == timer
            assert set(props(cadence, "OnSuccess")["OnSuccess"].split()) == on_success
            assert stable_owners(launch.match_live(
                ops, bound(quote), bound(profile["exact_disk_namespace_fixture"])
            )) == stable_owners(live)
            return publish(adapter.RELEASE.with_name("installation.json"), dict(
                schema="foundation-epoch264-114079612-disk-installation-v1", acceptance=accepted,
                prior_installation=PRIOR_INSTALLATION, same_cutoff_qualification=reference,
                standing_binding=ref(BINDING), dropin=ref(dropin), same_timer_and_hooks=True,
                native_quote=quote, owner_fit=live, admission_authorized=False, publication_authorized=False,
            ))
        except BaseException:
            dropin.unlink()
            run("systemctl", "daemon-reload", timeout=30)
            raise


def main():
    assert os.geteuid() == 0 and __debug__
    ops = production.common()
    if sys.argv[1:] == ["render"]:
        _, parent = predecessor(ops, require_idle=False)
        rendered = adapter.render_cycle(parent, Path(parent["cycle"]["path"]).read_bytes(), BINDING)
        print(json.dumps({"previous_release": PRIOR_RELEASE,
                          "cycle": production.reference(adapter.CYCLE, rendered), "admission_issued": False}))
    elif sys.argv[1:] == ["stage"]:
        with ops["cycle_lock"]():
            print(json.dumps(stage(ops)))
    else:
        assert len(sys.argv) == 4 and sys.argv[1] in ("fit", "install")
        before, parent = predecessor(ops)
        reference = {"path": sys.argv[2], "sha256": sys.argv[3]}
        proof = qualified(ops, parent, reference)
        quote, live = fit(ops, proof)
        if sys.argv[1] == "fit":
            print(json.dumps({"native_quote": quote, "fit": live, "admission_issued": False}))
        else:
            print(json.dumps(install(ops, before, parent, reference, proof, quote, live)))


if __name__ == "__main__":
    main()
