"""Derive the epoch 166 diagnostic registration for the sole Anza cadence."""

from pathlib import Path
import re

SOURCE = Path(__file__).with_name("next166_dashboard.py")
MEMBER = SOURCE.name


def replace(source, anchor, updated):
    if source.count(anchor) != 1:
        raise ValueError("missing or ambiguous 166 cadence integration anchor")
    return source.replace(anchor, updated)


def patch_cycle(cycle, generation):
    """Patch a writer already lifted to the caller's single next generation."""
    if not isinstance(generation, int) or generation <= 215:
        raise ValueError("use the next writer generation with the guarded 166 routes")
    guard = f"if FAILED166_VERSION >= {generation}:"
    anchor = "    import after_verified166_runtime as after_verified166"
    cycle = replace(cycle, anchor, anchor + f"\n{guard}\n    import next166_dashboard")
    anchor = "    owners_by_epoch={r['range']:r for r in original['replays']}"
    registration = f'''    {guard}
        private166 = [after_verified166.observe()]
        successor_adapter = CURRENT.with_name("after_72029823_runtime.py")
        if successor_adapter.is_file():
            private166.append(import_module("after_72029823_runtime").observe())
        original = next166_dashboard.register_observer(original, private166, checked)
'''
    cycle = replace(cycle, anchor, registration + anchor)
    marker = re.findall(rf"^([ \t]*)modules\.append\(transition_v{generation}\)\s*$", cycle, re.M)
    if len(marker) != 1:
        raise ValueError("different cadence member manifest")
    indent = marker[0]
    anchor = f"{indent}modules.append(transition_v{generation})"
    cycle = replace(cycle, anchor, anchor + f"\n{indent}modules.append(next166_dashboard)")
    compile(cycle, "status_cycle.py", "exec")
    return cycle


def project_members(files, generation):
    cycle, mode = files["status_cycle.py"]
    if MEMBER in files:
        raise ValueError("epoch 166 diagnostic registration is already present")
    return {
        "status_cycle.py": (patch_cycle(cycle.decode(), generation).encode(), mode),
        MEMBER: (SOURCE.read_bytes(), 0o444),
    }


def renderer_members(files, *, recover_071808=False):
    """Update the sealed v35 projection while retaining its normal publication rules."""
    raw, mode = files["publish.py"]
    source = raw.decode()
    anchor = "        detailed_lanes = lane_telemetry.with_sampled_advance(detailed_lanes, f)"
    source = replace(source, anchor, anchor + '''
        if same_source and "lane_occupancy_history" in prior_view:
            # Retain the already accepted measured lane on a presentation-only update.
            prior166 = [lane for lane in prior_view["lane_details"] if lane["epoch"] == 166]
            if len(prior166) == 1:
                detailed_lanes = [prior166[0] if lane["epoch"] == 166 else lane for lane in detailed_lanes]''')
    if recover_071808:
        anchor = "        if not same_source or correction166 or current166_correction:"
        source = replace(source, anchor, '''        recover_166 = (
            same_source and q["sampled_at"] == "2026-12-03T07:18:08Z"
            and prior["renderer_sha256"] == "e71ab595efcaa990d2f9b40784197481bc5c804c42b83290aa88677a14805ace"
            and prior["fleet_sha256"] == DIGEST(fraw)
            and not any(lane["epoch"] == 166 for lane in detailed_lanes)
        )
        if not same_source or correction166 or current166_correction or recover_166:''')
        anchor = "            q, detailed_lanes = add_lane(q, detailed_lanes, f, lane_telemetry)"
        source = replace(source, anchor, anchor + '''
            if recover_166 and not any(lane["epoch"] == 166 and lane.get("executing_replay") is True
                                      for lane in detailed_lanes):
                return''')
    compile(source, "publish.py", "exec")
    return {"publish.py": (source.encode(), mode), MEMBER: (SOURCE.read_bytes(), 0o444)}
