"""Price the sixth private 162 interval with the complete 143/162/169/170 growth and startup allowance."""


def geometry(whole, phase, held, free, available_ram, drawdown, *, proposal=False):
    need(phase in ("prestart", "postguard") and drawdown == MEASURED and whole["resource_credit_bytes"] == 0,
         "invalid sixth 162 phase or measured startup drawdown")
    older = whole["fifth_162_third_accounting"]
    owner = older["owner"]
    need(older["charged"] and older["writer_enrolled"] and older["phase"] == "terminal"
         and older["additional_home"] == OUTPUT + CONTROL and older["resident_credit"] == older["additional_ram"] == 0
         and owner["invocation_id"] == PRIOR_IID and owner["actor"] == PRIOR_HELD and owner["lease"] == PRIOR_LEASE
         and whole["sixth_162_predecessor"] == PRIOR_TERMINAL, "fifth checkpoint custody or retained output is underfunded")
    lane = whole["sixth_162_accounting"]
    remaining = lane["remaining_output"]
    guard = lane["observed_floor"]
    need(lane["charged"] and (lane["writer_enrolled"] or proposal and phase == "prestart" and not lane["enrollment"])
         and 0 <= remaining <= OUTPUT and lane["additional_home"] == remaining + CONTROL
         and lane["additional_ram"] == lane["additional_cpu"] == lane["resident_credit"] == 0
         and lane["previous"]["terminal"] == PRIOR_TERMINAL and lane["previous"]["grant"] == PRIOR_GRANT,
         "unbooked sixth 162 image or donor")
    joint = whole["fifth162_simultaneous_runways"]
    growth = joint["total"]
    inclusive = joint["minimum_floor"]
    need(joint["epoch162"] == remaining and growth == sum(joint["epoch" + str(i)] for i in (143, 162, 169, 170))
         and whole["fifth162_joint_guard_requirement"] >= inclusive + growth, "incomplete simultaneous replay growth")
    if phase == "prestart":
        need(held is None and lane["phase"] == "precharged" and not lane["owner"] and guard == 0
             and remaining == OUTPUT, "sixth 162 producer is already occupied")
        fair = inclusive
    else:
        row = lane["owner"]
        need(lane["phase"] == "held" and lane["enrollment"] and row["invocation_id"] == held != PRIOR_IID
             and row["phase"] == "held" and row["unit"]["Id"] == UNIT and row["lease"] != PRIOR_LEASE
             and row["actor"] != PRIOR_HELD and row["actor"] and row["guard_plan"] and not row["release"] and guard > 0,
             "different held sixth 162 producer")
        compare = runpy.run_path(str(Path(__file__).with_name("held_guard_floors.py")))["compare"]
        fair = compare(whole, UNIT, held, guard)
    result = headroom(whole, fair, growth, free, available_ram, guard, held, drawdown)
    need(result["required_home"] >= inclusive + growth, "incomplete inclusive HOME requirement")
    return dict(result, remaining=remaining, inclusive_runway_floor=inclusive, protected_143_runway=joint["epoch143"],
                protected_169_runway=joint["epoch169"], protected_170_runway=joint["epoch170"], drawdown_evidence=HISTORY)


def quote(phase, held_invocation, profile, enrollment):
    layout = runpy.run_path(str(ROOT / "operator-54-v3/layout.py"))
    spec = layout["bound"](enrollment)
    module = provider(layout, spec)
    info = layout["bound"](INTERFACE)
    scope = layout["scope"]()
    need(os.geteuid() == 0 and __debug__ and spec["interface"] == INTERFACE and spec["operator"] == info["provider"]
         and info["scope"] == SCOPE and info["previous"] == spec["fifth_terminal"] == scope["previous"] == PRIOR_TERMINAL
         and scope["previous_collection"] == spec["previous_collection"] == COLLECTION and spec["held_indexes"] == INDEX
         and spec["bootstrap"] == scope["bootstrap"]["verified_local_custody"]
         and spec["donor"] == dict(path=str(layout["DONOR"]), sha256=layout["DONOR_SHA"])
         and profile == layout["profile"](36), "different sixth registration or profile")
    whole = module["complete_roster"](False, sixth162=(phase == "prestart"), active143_for_retry=True)
    need(whole["package"] == spec["whole_roster"] and whole["writer"] == spec["writer_active"]
         and whole["donor"] == spec["donor"] and layout["bound"](whole["fleet"])["owner"] == "/root"
         and not whole["preparation_only"], "superseded 162 roster or writer")
    cap = whole["base_169"]["native"]["fourth162_effective_cap"]
    need(cap["selected"] and cap["producer_max"] == profile["producer_memory_max"] == 54*G
         and cap["guard_max"] == profile["guard_memory_max"] == G and cap["donor_ram"] == 63*G
         and cap["replaced_reserved_bytes"] == 8*G and cap["qualification"] == scope["kernel_qualification"]
         and not cap["resource_credit_bytes"], "unfunded compact 162 kernel profile")
    if phase == "postguard":
        actor, binding = layout["pinned"](layout["DATA"] / "HELD_OWNER.json")
        need(whole["sixth_162_accounting"]["owner"]["actor"] == binding and actor["producer_invocation_id"] == held_invocation
             and layout["manager"](UNIT)["InvocationID"] == held_invocation
             and actor["mounts"]["image"] == layout["identity"](layout["IMAGE"])[:3], "different sixth gate or output inode")
    else:
        need(not os.path.lexists(layout["IMAGE"]), "existing sixth output at prestart")
    current_169 = runpy.run_path(str(Path(__file__).with_name("fifth162_runways.py")))["report169"](whole, layout["bound"])
    history = layout["bound"](HISTORY)
    disk = os.statvfs(ROOT)
    free = disk.f_bavail * disk.f_frsize
    ram = next(int(s.split()[1])*1024 for s in Path("/proc/meminfo").read_text().splitlines() if s.startswith("MemAvailable:"))
    result = geometry(whole, phase, held_invocation, free, ram, history["worst_observed_90s_free_byte_decrease"])
    return dict(schema="horizon-162-split-fleet-price-v1", phase=phase, unit=UNIT, scratch_gib=36, profile=profile,
                held_invocation=held_invocation, donor=whole["donor"], enrollment=enrollment, exclusive_166_lease=True,
                peers={"169":current_169}, boot_id=layout["BOOT"].read_text().strip(), fleet=whole["fleet"], writer=whole["writer"],
                sixth_162_predecessor=PRIOR_TERMINAL, whole_roster=whole, available_ram=ram, current_free_home=free,
                recorded_unix=time.time(), resource_credit_bytes=0, **result)
