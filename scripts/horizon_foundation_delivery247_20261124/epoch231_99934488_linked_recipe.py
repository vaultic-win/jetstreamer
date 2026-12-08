"""Seal the native build recipe with the qualified epoch 231 profile digests."""

import fcntl
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


BASE = Path("/var/lib/jetstreamer")
KIT = Path(__file__).resolve().parent
RUNTIME = BASE / "horizon231-99934488-retained-runtime-v1"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
REVISION = "cf5f316509017befc30118bef985b24e5b489fc3"


def main():
    assert os.geteuid() == 0 and __debug__
    assert sys.argv[1:] in ([], ["--check-draft"])
    with HELPER.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
    ops = runpy.run_path(str(HELPER))
    ref, bound, seal = (ops[key] for key in ("ref", "bound", "seal"))
    draft_ref = ref(KIT / "recipe-awaiting-preflight.json")
    assert draft_ref["sha256"] == "717ed0b3dd26cb06deabb4a72c8bfc5e0216963e25d7eecdcae2de17d855b572"
    draft = bound(draft_ref)
    assert draft["schema"] == "foundation-epoch231-99934488-linked-controls-recipe-without-profile-v1"
    assert draft["revision"] == REVISION and draft["scope"] == {"first": 99_919_375, "last": 99_934_488, "slots": 15_114}
    assert draft["terminal"] == ref(KIT / "compile-terminal.sh")
    tree = Path(draft["tree"])
    def git(*args):
        return subprocess.check_output(["/usr/bin/git", "-c", f"safe.directory={tree}", "-C", tree, *args],
                                       env=os.environ | {"GIT_OPTIONAL_LOCKS": "0"}, timeout=15)
    assert git("rev-parse", "HEAD").decode().strip() == REVISION
    assert not git("status", "--porcelain", "--untracked-files=no")
    if sys.argv[1:]:
        print(json.dumps({"draft": draft_ref, "revision": REVISION, "source_paths": len(draft["source"])}), flush=True)
        return

    with (KIT / "prepare.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        preflight_ref = ref(RUNTIME / "preflight.json")
        preflight = bound(preflight_ref)
        profile_ref = ref(RUNTIME / "profile.json")
        profile = bound(profile_ref)
        assert preflight["schema"] == "foundation-epoch231-99934488-retained-static-preflight-v1"
        assert preflight["profile"] == profile_ref and profile["epoch"] == preflight["epoch"] == 231
        assert (preflight["first_slot"], preflight["last_slot"]) == (99_919_375, 99_934_488)
        assert (profile["first_slot"], profile["last_slot"]) == (99_919_375, 99_934_488)
        assert preflight["production_admission"] is preflight["worker_execution"] is False
        assert preflight["publication_authorized"] is profile["publication_authorized"] is False
        assert preflight["guard_qualification"] == profile["runtime_guard"]
        assert preflight["layout"] == profile["adjacent_layout"] and preflight["namespace"] == profile["namespace"]
        assert ref(profile["node"]["path"]) == profile["node"]
        assert ref(profile["worker"]["path"]) == profile["worker"]
        assert profile["worker"]["sha256"] == "8dd0c4eccfb6cb4878f8e9dc76ab3ff24b48225c76e2ec42ba2613f387973b8c"
        recipe = draft | {
            "schema": "foundation-epoch231-99934488-retained-linked-controls-recipe-v1",
            "draft": draft_ref, "qualified_profile": profile_ref, "qualified_preflight": preflight_ref,
            "env": draft["env"] | {
                "JETSTREAMER_EPOCH231_99934488_PROFILE_SHA256": profile_ref["sha256"],
                "JETSTREAMER_EPOCH231_99934488_PREFLIGHT_SHA256": preflight_ref["sha256"],
            },
            "build_admitted": False, "replay_admitted": False, "publication_authorized": False,
        }
        output = KIT / "recipe.json"
        result = ref(output) if output.exists() else seal(output, recipe)
        assert bound(result) == recipe
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
