"""Bind an offline native controls build to the held epoch 264 checkpoint."""

from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


BASE = Path("/var/lib/jetstreamer")
TEMPLATE = BASE / "horizon231-99934488-retained-linked-controls-v3"
KIT = BASE / "horizon264-114079612-retained-linked-controls-v2"
STATE = BASE / "horizon264-114079612-retained-split-v1"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
SCOPE = "264-114079612"


def replace_once(raw, old, new):
    assert raw.count(old) == 1, old
    return raw.replace(old, new)


def main(tree):
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    with HELPER.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    helpers = runpy.run_path(str(HELPER))
    ref, bound, seal = (helpers[key] for key in ("ref", "bound", "seal"))

    def git(*args):
        return subprocess.check_output(["/usr/bin/git", "-c", f"safe.directory={tree}", "-C", tree, *args],
                                       env=os.environ | {"GIT_OPTIONAL_LOCKS": "0"}, timeout=20)

    revision = git("rev-parse", "HEAD").decode().strip()
    git("merge-base", "--is-ancestor", revision, "origin/account-updates")
    assert not git("status", "--porcelain", "--untracked-files=no")
    previous = ref(TEMPLATE / "recipe.json")
    assert previous["sha256"] == "9310d0ae3427bb9de876749f95edc50dcbe904948386dcdd301fdb2ed43176e5"
    inputs = bound(previous)
    assert inputs["replay_admitted"] is inputs["publication_authorized"] is False
    profile, preflight = (ref(STATE / name) for name in ("profile.json", "preflight.json"))
    parsed_profile, parsed_preflight = bound(profile), bound(preflight)
    assert parsed_preflight["profile"] == profile and parsed_preflight["worker_execution"] is False
    assert parsed_profile["schema"] == f"foundation-epoch{SCOPE}-retained-split-profile-v1"
    assert parsed_profile["replay_admitted"] is parsed_profile["publication_authorized"] is False
    assert (parsed_profile["first_slot"], parsed_profile["last_slot"], parsed_profile["expected_positions"]) == (
        114_058_311, 114_079_612, 21_302,
    )
    templates = {
        "compile.py": "8ad9100e36b60fa92d4d990ddf2d368fea8d796842d5e5582683def3ec287870",
        "compile-terminal.sh": "54d60ea91ddddc98cfc7a8031a93551bfa7d6864295d49e66c682eb688fafd9a",
        "admit.py": "306b817d316e20b2b830aeb0374683d4f4861b9baf921886d019ba5938a54f6d",
    }
    for name, digest in templates.items():
        assert ref(TEMPLATE / name)["sha256"] == digest

    source = {}
    for relative in inputs["source"]:
        item = tree / relative
        assert item.is_file() and item.read_bytes() == git("show", f"{revision}:{relative}")
        with item.open("rb") as stream:
            source[relative] = file_digest(stream, "sha256").hexdigest()
    for path, digest in inputs["dependencies"].items():
        with Path(path).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == digest

    build = (TEMPLATE / "compile.py").read_text().replace("231-99934488", SCOPE).replace("controls-v3", "controls-v2")
    build = build.replace("EPOCH231_99934488", "EPOCH264_114079612").replace(inputs["revision"], revision)
    build = build.replace("retained epoch 231", "retained epoch 264")
    admit = (TEMPLATE / "admit.py").read_text().replace("231-99934488", SCOPE).replace("controls-v3", "controls-v2")
    admit = admit.replace("retained epoch 231", "retained epoch 264")
    admit = replace_once(admit, 'ROSTER_RELEASE=BASE/"horizon264-114072666-retained-split-fleet-v1/acceptance.json"',
                         'ROSTER_RELEASE=BASE/"horizon231-99934488-retained-fleet-v1/acceptance.json"')
    admit = replace_once(admit, "5ee2c402d2b3878eab4b580755cd7bc7aa511703b227404b9351e1f492399ca5",
                         "42973958eb97d16015a786a74755149aff009b9af17270c4b8b860823954c974")
    admit = admit.replace("horizon264-114079612-retained-runtime-v1", STATE.name)
    admit = replace_once(admit, '    try:\n        cohort = ops["supplemental"](remaining - {selector, VERIFY264}, {}, {})',
                         '''    watcher = "epoch231-99934488-retained-terminal-v1.service"
    try:
        cohort = ops["supplemental"](remaining - {selector, VERIFY264, watcher}, {}, {})''')
    admit = replace_once(admit, '    if VERIFY264 in remaining:', '''    if watcher in remaining:
        state = BASE / "horizon231-99934488-retained-runtime-v1"
        reference = ref(state / "terminal-watcher.json")
        proof = bound(reference)
        actor = props(watcher)
        if actor["ActiveState"] != "active" or any(actor[key] != val for key, val in proof["watcher"].items()):
            raise NotReady("epoch 231 terminal watcher changed")
        assert proof["unit"] == watcher and proof["registration"] == ref(state / "cadence-registration.json")
        assert proof["publication_authorized"] is False
        assert (actor["AllowedCPUs"], actor["MemoryMax"], actor["MemorySwapMax"]) == ("9", str(2 << 30), "0")
        out[watcher] = {"owner": actor, "receipt": reference, "home_bytes": 64 << 20}
    if VERIFY264 in remaining:''')
    terminal = (TEMPLATE / "compile-terminal.sh").read_text().replace(inputs["tree"], str(tree))
    compile(build, str(KIT / "compile.py"), "exec")
    compile(admit, str(KIT / "admit.py"), "exec")
    subprocess.run(["/usr/bin/bash", "-n"], input=terminal, text=True, check=True, timeout=10)

    KIT.mkdir(mode=0o700)
    (KIT / "output").mkdir(mode=0o700)
    for name, body in (("compile.py", build), ("admit.py", admit), ("compile-terminal.sh", terminal)):
        with (KIT / name).open("x") as stream:
            os.fchmod(stream.fileno(), 0o400)
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
    result = {
        "schema": f"foundation-epoch{SCOPE}-retained-linked-controls-recipe-v1",
        "profile_reference_recipe": previous,
        "revision": revision, "tree": str(tree), "source": source, "dependencies": inputs["dependencies"],
        "scope": {"first": 114_058_311, "last": 114_079_612, "slots": 21_302},
        "qualified_profile": profile, "qualified_preflight": preflight,
        "terminal": ref(KIT / "compile-terminal.sh"),
        "commands": [[arg.replace(inputs["tree"], str(tree)) for arg in row] for row in inputs["commands"]],
        "env": inputs["env"] | {
            "JETSTREAMER_BUILD_REVISION": revision,
            "JETSTREAMER_EPOCH264_114079612_PROFILE_SHA256": profile["sha256"],
            "JETSTREAMER_EPOCH264_114079612_PREFLIGHT_SHA256": preflight["sha256"],
        },
        "tests": inputs["tests"],
        "build_admitted": False, "replay_admitted": False, "publication_authorized": False,
    }
    print(json.dumps(seal(KIT / "recipe.json", result)), flush=True)


if __name__ == "__main__":
    assert len(sys.argv) == 2
    main(Path(sys.argv[1]).resolve())
