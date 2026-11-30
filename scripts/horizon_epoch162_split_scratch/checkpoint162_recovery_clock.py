"""Carry the accepted 18:18 fleet across its recorded missed RSS census."""
from pathlib import Path


def inherit(api, head, fleet, config, timer, clock):
    from evidence import bound, checked, need
    original = api["sealed"](config)
    if head["sha256"] != "f4edfec4aa870bd833f8ca7253ac9cacf732da98815436134f64a50ec870c631":
        return clock(api, fleet, original, timer, config), None
    need(config["sha256"] == "7563b0458bdaaf7329e704b4c2d98863c9be3d7a5280f64c431505bfb3f94207"
         and checked(head) == fleet and fleet["sole_next_observer"] == config and fleet["sole_next_timer"] == timer,
         "different accepted epoch 162 recovery predecessor")
    folder = api["ROOT"] / ("recover-" + config["sha256"][:20])
    registered = bound(folder / "REGISTERED.json")
    need(registered["sha256"] == "ec48e27b3f6567c0a536a317fc5e58790fdd22ecebb995d2dee7672c6eb94c89",
         "different native recovery registration")
    recovery = checked(registered)
    end = checked(recovery["terminal"])
    need(recovery["terminal"] == bound(folder / "TERMINAL.json")
         and end == dict(fleet=head, prior_config=config, failed_sample=bound(Path(original["output"])),
                         error="native HOST RSS unavailable")
         and api["resident_clock"].incomplete(checked(end["failed_sample"])), "different rejected native sample")
    replacement = recovery["config"]
    repaired = api["sealed"](replacement)
    names = api["names"](repaired["not_before_utc"])
    need(replacement["path"] == str(folder / "sealed-next/observer.json")
         and repaired["not_before_utc"] == "2026-11-30T19:18:08Z"
         and repaired == dict(original, not_before_utc=repaired["not_before_utc"], output=str(names["sample"]))
         and repaired["previous_sample"] == fleet["observer"]["path"], "changed observer in recovery")
    physical = dict(fleet, sole_next_observer=replacement, sole_next_timer=names["timer"])
    observed = clock(api, physical, repaired, names["timer"], replacement)
    need(observed is None, "let the incumbent commit a completed recovery observation")
    return None, dict(fleet=head, original=config, registration=registered, config=replacement, timer=names["timer"])
