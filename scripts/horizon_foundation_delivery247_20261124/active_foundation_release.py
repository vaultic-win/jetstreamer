"""Resolve the installed Foundation cadence from a sealed release chain."""

from pathlib import Path


def installed_release(ops, baseline, successor_paths):
    ref, bound, props = (ops[name] for name in ("ref", "bound", "props"))
    current_ref = baseline
    current = bound(current_ref)
    command = props(ops["CADENCE"], "ExecStart")["ExecStart"]
    chosen = None
    paths = iter((None, *successor_paths))
    for path in paths:
        if path is not None:
            path = Path(path)
            if not path.is_file():
                break
            candidate_ref = ref(path)
            candidate = bound(candidate_ref)
            assert candidate["previous_release"] == current_ref
            assert candidate["previous_binding"] == current["binding"]
            assert candidate["previous_fleet"] == current["fleet"]
            qualifying = bound(candidate["qualification"])
            assert qualifying["baseline_release"] == current_ref
            assert qualifying["previous_fleet"] == current["fleet"]
            current_ref, current = candidate_ref, candidate
        assert current["publication_authorized"] is False
        qualified = bound(current["qualification"])
        assert qualified["same_cutoff_equivalent"] and qualified["admission_issued"] is False
        assert qualified["roster"] == current["roster"] == ref(current["roster"]["path"])
        assert current["binding"] == ref(current["binding"]["path"])
        if current["binding"]["path"] + " run" in command:
            assert chosen is None
            chosen = (Path(current_ref["path"]), current_ref, current)
    return chosen
