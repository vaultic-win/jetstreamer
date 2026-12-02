"""Bind the corrected epoch 166 fragment to the capture enrollment receiver."""

import json
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_enrollment as capture
import capture_enrollment_runtime as route


FRAGMENT_SEAL = "2e3ae2a3a08dfe990ab241a3898b8b88dc3a88da8d8f299820e4fdde99e75d0d"
MEMBER_SHA = "58428788726c420bc147aede9f5738c3da9e35ef2ab1e6635f6e3abbc9b3a09e"
OWNER_SEAL = "f37514ca870879c8ae194510e4d55aa155559a51103f51f94d6e9093b87b7b96"


def receiver():
    fragment = route.document(route.STATE / "sealed-private-state-fragment-v1/deployment-seal-receipt.json",
                              FRAGMENT_SEAL)[0]
    owner = route.document(route.STATE / "owner-tools-v3/deployment-seal-receipt.json", OWNER_SEAL)[0]
    operator = route.selected(owner, "horizon-epoch166-reproduction-admission")
    managed = Path(operator["path"])
    route.need(bool(managed.stat().st_mode & stat.S_IXUSR), "capture observer is not executable")
    body = capture.adapter(operator).decode()
    anchor = '    return dict(successor_root=root, input_seal=seal, gate=selected(seal, "gate"),\n'
    extension = f'''    fragment = {fragment!r}
    corrected = selected(fragment, UNIT)
    source = read(selected(fragment, "SOURCE.json"))
    abort = read(source["released_startup_abort"])
    need(source["schema"] == "horizon-166-capture-private-state-fragment-v1"
         and source["original_input"] == seal and source["original_unit"] == selected(seal, UNIT)
         and source["guard_qualification"] == guard and source["unit"] == UNIT
         and source["replay_launch_authorized"] is False
         and abort["release_consumed"] is True and abort["replay_progress_observed"] is False
         and corrected["sha256"] == {MEMBER_SHA!r}, "different corrected epoch 166 fragment")
'''
    body = capture.once(body, anchor, extension + anchor)
    body = capture.once(body, "unit_file=selected(seal, UNIT),", "unit_file=corrected,")
    return operator, body.encode()


if __name__ == "__main__":
    owner, body = receiver()
    check = {"__name__": "_epoch166_private_state_check"}
    exec(compile(body, capture.ADAPTER, "exec"), check)
    prior = route.generation()
    current = check["generation"]()
    route.need(current == dict(prior, unit_file=current["unit_file"]) and current["unit_file"] != prior["unit_file"],
               "corrected fragment changed the original capture generation")
    print(json.dumps(dict(operator=owner, new_fragment=current["unit_file"], verified=True), sort_keys=True))
