def geometry(whole, phase, held, free, available_ram, profile, *, proposal=False):
    need(phase in ("prestart", "postguard") and whole["resource_credit_bytes"] == 0,
         "invalid twelfth epoch 162 phase")
    prior, lane = (whole[name] for name in ("eleventh_162_accounting","twelfth_162_accounting"))
    owner = prior["owner"]
    need(prior["charged"] and prior["writer_enrolled"] and prior["phase"] == "terminal"
         and prior["additional_home"] == OUTPUT + CONTROL and not prior["resident_credit"]
         and owner["invocation_id"] == PRIOR_IID and owner["actor"] == PRIOR_HELD
         and owner["lease"] == PRIOR_LEASE and whole["twelfth_162_predecessor"] == PRIOR_TERMINAL,
         "different retained eleventh checkpoint")
    remaining = lane["remaining_output"]
    need(lane["charged"] and (lane["writer_enrolled"] or proposal and phase == "prestart" and not lane["enrollment"])
         and 0 <= remaining <= OUTPUT and lane["additional_home"] == remaining + CONTROL
         and not lane["additional_ram"] and not lane["additional_cpu"] and not lane["resident_credit"]
         and lane["previous"]["terminal"] == PRIOR_TERMINAL and lane["previous"]["grant"] == PRIOR_GRANT,
         "unbooked twelfth epoch 162 output")
    if phase == "prestart":
        need(held is None and lane["phase"] == "precharged" and not lane["owner"]
             and remaining == OUTPUT and not lane["observed_floor"], "unexpected twelfth prestart owner")
    else:
        live = lane["owner"]
        need(lane["phase"] == "held" and lane["enrollment"] and live["invocation_id"] == held != PRIOR_IID
             and live["unit"]["Id"] == UNIT and live["actor"] != PRIOR_HELD and live["guard_plan"] and not live["release"],
             "different twelfth held owner")
    directory = Path(__file__).resolve().parent
    physical = runpy.run_path(str(directory/"twelfth162_physical.py"))["calculate"](
        directory/"physical170_price.py",whole,profile,held_invocation=held, unit=UNIT,
        boundary=(70_061_148, 70_068_166), predecessor=PRIOR_TERMINAL)
    if phase == "postguard":
        need(lane["observed_floor"] == physical["guard_floor"], "installed guard floor differs from the inventory")
    head = min(free, physical["available_home"]) - physical["required_home"]
    mem = min(whole["ram_margin"], available_ram - whole["required_ram"])
    return dict(physical_disk=physical, guard_floor=physical["guard_floor"], required_home=physical["required_home"],
                required_ram=whole["required_ram"], home_margin=head, ram_margin=mem, remaining=remaining,
                fits=bool(head >= 0 and mem >= 0 and physical["fits"]))
