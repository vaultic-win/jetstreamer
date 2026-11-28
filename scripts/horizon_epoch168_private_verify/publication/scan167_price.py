"""Enroll the exact V3 reader, its reserved successor slot and its event receiver."""
import os
from pathlib import Path
import re
import stat

RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
ROOT = RT / "epoch167-exact-private-verification-20261128-v1"
STATE = RT / "epoch167-assembly-20261127-v1/assembly-turnover-v1"
SCOPE = dict(path=str(ROOT/"scope-v2.json"),sha256="4f6a2577e5f437466a89b28671d0234c2b39a85a6f793f1812d41d2d1f25cd7d")
QUAL = dict(path=str(ROOT/"QUALIFICATION.json"),sha256="690b224f6fd75dec8edce796f2c41ae5143df00930c958d99f04525277f2bd7c")
IMAGE = dict(path=str(ROOT/"tools-v1/verify"),sha256="287af0c8aa4027fd7a55132480c2ae255a1631ac744ab0a4812165a4e703316d")
BOOK = dict(path=str(STATE/"BOOKED.json"),sha256="76196db58c045a44b3b910823a60ae16db769302c4bff681ccd1598eb3b856e9")
DRAIN = "84f37a4cb4886968c932b624b47a7863fde5b115eff2bbd11a4255f4c5f4bee9"
SERIAL = Path("/run/lock/horizon-epoch140-suffix-compiler.lock")
SCAN = re.compile(r"horizon-167-private-archive-verify-([0-9]+)\.service")
RECEIVER = "horizon-167-private-verification-events-20261128-v1.service"
EVENTS_SHA = "4993bb91614be432c86cfdf0298357d81434af37c9a6dda3da5662ce6b83f252"
RECEIVER_SHA = "4dd7a50394493907208609f62f1812b8faf01f238e5fb823c548319276b43d52"
SCAN_RAM = 2 << 30
SCAN_CPU = 1000000
CONTROL = 384 << 20
EVIDENCE = 16 << 20
RETURN = 22682796032
FIELD = "private_verification167"
RETURN_FIELD = "post_assembly_167_ram_return"
UNASSIGNED_RETURN = 6 << 30
NAMED = {
    "source_qualification": (4 << 30, "ab8147b379d144a696b1d210127ea866"),
    "epoch168_classifier_build": (768 << 20, "9ea5ace532d34416afe0a678ef51a437"),
    "checksum_read": (128 << 20, "e88bd2815ad54ea4aef39c4f59adfcbb"),
}
SECOND_RETURN = UNASSIGNED_RETURN + sum(size for size, _ in NAMED.values())
BASELINE = RT / "epoch143-third-hourly-20261128-v1/THIRD_143_REFUSED_1795884864864864119.json"
BASELINE_SHA = "6840d18d560aded2bc76853a1f119e525be18d956cb6a1fe75e5657243053548"
STATIC = RT / "epoch167-exact-publication-v1/PUBLICATION_STATIC_INPUTS.json"
STATIC_SHA = "8e51ccd961efc8b3f3edbaf7db1b0526d45512f2eabdc7d75e7f8d7bf7568f0a"

def need(c, msg):
    if not c:
        raise ValueError("private 167 roster: "+msg)

def reader(core, name, limits, check_file):
    token=SCAN.fullmatch(name)[1]
    path=ROOT/("scan-"+token)
    a,ad=core.read(path/"ADMISSION.json")
    s,started=core.read(path/"STARTED.json")
    run,dispatch=core.read(path/"DISPATCH.json")
    qa=core.bound(QUAL)
    quote=core.bound(a["whole_roster"])
    lease=quote[FIELD]
    need(lease["phase"]=="reserved" and lease["for_exact_admitter"] and lease["qualification"]==QUAL and
         lease["source_booking"]==BOOK and lease["scope"]==SCOPE and lease["private_terminal"]==a["assembly_receipt"]
         and lease["reserved_scan_ram"]==SCAN_RAM and lease["reserved_scan_cpu_micros"]==SCAN_CPU and
         quote["package"]==a["provider"] and quote["closed_167_suballocations"]["private_scan167"]==lease and
         quote["closed_167_suballocations"]["unassigned"]["ram_bytes"]==lease["unassigned_to_other_owners"]["ram_bytes"]+SCAN_RAM
         and quote["closed_167_suballocations"]["unassigned"]["cpu_micros_per_second"]==
             lease["unassigned_to_other_owners"]["cpu_micros_per_second"]+SCAN_CPU,
         "scanner admission lacks its exact pre-debit V43 reservation")
    native=core.state(name)
    pid=native["MainPID"]
    group=Path("/sys/fs/cgroup/horizonaudit.slice")/name
    limits(core,native,group,100000,SCAN_RAM,96)
    check_file(core,IMAGE,ROOT/"tools-v1/verify")
    proc=Path("/proc")/pid
    need(qa["scope"]==SCOPE and qa["binary"]==IMAGE and qa["native_fixture_passed"]
         and s["scope"]==a["scope"]==run["scope"]==SCOPE and s["admission"]==run["admission"]==ad and s["assembly"]==run["archive"]==a["assembly"]
         and run["unit"]==a["scan_unit"]==s["scan_unit"]==name and s["pid"]==int(pid)
         and s["invocation"]==native["InvocationID"] and not a["canonical_writes"] and a["fits"]
         and a["ram_bytes"]==s["ram_bytes"]==SCAN_RAM and s["exclusive_serial_lock"]
         and a["assembly_booking"]==BOOK and a["qualified"]==QUAL
         and a["assembly_receipt"]==core.read(STATE/"PRIVATE_TERMINAL.json")[1]
         and a["output"]==str(path) and proc.joinpath("exe").samefile(IMAGE["path"])
         and proc.joinpath("cmdline").read_bytes().split(b"\0")==[os.fsencode(v) for v in
             (IMAGE["path"],"run",SCOPE["path"],SCOPE["sha256"],ad["path"],ad["sha256"],str(path),"")],
         "different native scan")
    serial=SERIAL.lstat()
    identity=f"{os.major(serial.st_dev):02x}:{os.minor(serial.st_dev):02x}:{serial.st_ino}"
    need(stat.S_ISREG(serial.st_mode) and serial.st_uid==0 and not serial.st_mode&0o022 and
         any(line.split()[1:8]==['FLOCK','ADVISORY','WRITE',pid,identity,'0','EOF']
             for line in Path("/proc/locks").read_text().splitlines()),"native scanner lost the exclusive serial slot")
    need(core.state(name)==native,"scanner changed during census")
    return dict(native=native,admission=ad,started=started,dispatch=dispatch,serial_inode=serial.st_ino)

def controls(core,limits,check_file):
    row=core.state(RECEIVER)
    active=row["ActiveState"]=="active"
    if active:
        r=core.read(ROOT/"EVENTS.json",EVENTS_SHA)[0]
        path=ROOT/"events-v1/receiver"
        need(r["qualification"]==QUAL and r["receiver"]==dict(path=str(path),sha256=RECEIVER_SHA),"different event registration")
        check_file(core,r["receiver"],path)
        limits(core,row,Path("/sys/fs/cgroup/system.slice")/RECEIVER,50000,CONTROL,64)
        proc=Path("/proc")/row["MainPID"]
        need((proc/"exe").samefile(path) and (proc/"cmdline").read_bytes().split(b"\0")==[os.fsencode(path),b"watch",b""],"different event receiver")
    else:
        need(row["ActiveState"] in ("inactive","failed") and not row["ControlGroup"] and not row["Job"]
             and row["MainPID"]==row["ControlPID"]=="0","receiver transition")
    if not (ROOT/"ACCEPTED.json").exists():
        return dict(receiver=row,accepted=None,ram=CONTROL)
    v,record=core.read(ROOT/"ACCEPTED.json")
    proof=core.bound(v["acceptance"])
    match=SCAN.fullmatch(v["scan_unit"])
    need(match and v["epoch"]==167 and v["scope"]==SCOPE and v["qualification"]==QUAL and not v["canonical_writes"]
         and v["acceptance"]["path"]==str(ROOT/("scan-"+match[1])/"ACCEPTANCE.json") and proof["epoch"]==167
         and proof["scope"]==SCOPE and not proof["fixture"] and not proof["canonical_writes"]
         and proof["counters"]["slots"]==432000 and proof["counters"]["blocks"]==378884 and proof["counters"]["transactions"]==206441591
         and core.bound(proof["native_terminal"])["unit"]==v["scan_unit"],"unqualified private close")
    core.inactive(v["scan_unit"])
    return dict(receiver=row,accepted=record,ram=CONTROL if active else 0)

def early(base):
    audits=base["accounting"]["verification168_listener"]["audits"]
    ctl=audits["controls167"]
    need(FIELD not in base and ctl["ram"] in (0,CONTROL) and not base["resource_credit_bytes"],"duplicate controller charge")
    before=base["ram_margin"]
    need(type(before) is int and base["fits"]==(min(before,base["home_margin"])>=0),"unknown base RAM gate")
    base["ram_margin"]-=ctl["ram"]
    base["fits"]=min(base["ram_margin"],base["home_margin"])>=0
    base[FIELD]=dict(previous_ram_margin=before,controller_ram=ctl["ram"],receiver=ctl["receiver"],accepted=ctl["accepted"])


def price_post_assembly(base, core):
    """Carry the settled RAM through all inherited fit gates. Reconcile the live balance before returning."""
    recorded, baseline = core.read(BASELINE, BASELINE_SHA)
    preparation, static = core.read(STATIC, STATIC_SHA)
    source = recorded["closed_167_suballocations"]
    need(RETURN_FIELD not in base and "returned_unassigned_167_ram" not in base
         and not base["resource_credit_bytes"] and core.bound(base["fleet"])["owner"] == "/root"
         and source["native_drain"]["sha256"] == DRAIN and source["ram_return_to_fleet"] == RETURN
         and source["unassigned"]["ram_bytes"] == UNASSIGNED_RETURN
         and recorded[FIELD]["phase"] == "active" and recorded[FIELD]["reserved_scan_ram"] == SCAN_RAM
         and recorded["publication168_allocation"]["memory_max"] == 8 << 30
         and preparation["epoch"] == 167 and preparation["private_preparation_only"]
         and not preparation["publication_authorized"], "different baseline 167 allocation")
    before = base["ram_margin"]
    need(type(before) is int and base["fits"] == (min(before, base["home_margin"]) >= 0),
         "unknown base fit predicate")
    base[RETURN_FIELD] = dict(baseline=baseline, publication_preparation=static, returned_bytes=SECOND_RETURN,
                              previous_ram_margin=before, previous_home_margin=base["home_margin"])
    base["ram_margin"] += SECOND_RETURN
    base["fits"] = min(base["ram_margin"], base["home_margin"]) >= 0


def settle_post_assembly(q, core):
    """Return the three ended subleases and the post-scan free balance, preserving the serial publisher."""
    shares, lease = q["closed_167_suballocations"], q[FIELD]
    base = q["base_169"]
    grant = base[RETURN_FIELD]
    prior = q["returned_unassigned_167_ram"]
    pub, asm = q["publication168_allocation"], q["epoch167_private_assembly"]
    need(RETURN_FIELD not in q and grant["returned_bytes"] == SECOND_RETURN
         and grant["baseline"] == dict(path=str(BASELINE), sha256=BASELINE_SHA)
         and grant["publication_preparation"] == dict(path=str(STATIC), sha256=STATIC_SHA)
         and prior["previous_ram_margin"] == grant["previous_ram_margin"] + SECOND_RETURN
         and prior["returned_bytes"] == shares["ram_return_to_fleet"] == RETURN
         and shares["remaining_producer_ram"] == (42 << 30) - RETURN
         and prior["assembly_ram"] == 0 and asm["phase"] == "closed"
         and asm["terminal"] == lease["private_terminal"] and lease["source_booking"] == BOOK
         and lease["phase"] in ("reserved", "active", "closed") and lease["scope"] == SCOPE
         and shares["private_scan167"] == lease and shares["native_drain"] == lease["source_drain"]
         and shares["native_drain"]["sha256"] == DRAIN and shares["guard_ram_separate"] == 1 << 30
         and pub["memory_max"] == 8 << 30 and prior["publication_ram"] == ((8 << 30) if pub["charged"] else 0)
         and lease["reserved_scan_ram"] == (0 if lease["accepted"] else SCAN_RAM)
         and lease["receiver_ram"] == base[FIELD]["controller_ram"]
         and not (q["resource_credit_bytes"] or q["epoch157_lanej_rotation"]["sublease"]["ram_bytes"]),
         "foreign donor, occupied lease or repeated 167 return")
    for name, (amount, iid) in NAMED.items():
        phase = shares["phases"][name]
        need(shares[name]["ram_bytes"] == amount and phase["phase"] == "terminal" and phase["invocation"] == iid
             and phase == pub["closed_subleases"][name]["terminal"] and phase["cursor"]
             and phase["manager_message"] == "7ad2d189f7e94e70a38c781354912448", "unsettled named 167 lease " + name)
        row = core.state(phase["unit"], "Id,ActiveState,SubState,MainPID,ControlPID,ControlGroup,Job")
        need(row["Id"] == phase["unit"] and (row["ActiveState"] in ("inactive", "failed")
             or (row["ActiveState"], row["SubState"]) == ("active", "exited"))
             and row["MainPID"] == row["ControlPID"] == "0" and not row["ControlGroup"] and not row["Job"],
             "named 167 lease is occupied " + name)
    reserved_scan = lease["reserved_scan_ram"]
    unassigned = lease["unassigned_to_other_owners"]["ram_bytes"]
    exact_admitter = reserved_scan if lease["for_exact_admitter"] else 0
    need(unassigned >= UNASSIGNED_RETURN and shares["unassigned"]["ram_bytes"] == unassigned + exact_admitter
         and lease["before_debit"]["ram_bytes"] == unassigned + reserved_scan
         and shares["remaining_producer_ram"] == prior["named_subleases_ram"] + prior["publication_ram"] + reserved_scan + unassigned
         and prior["named_subleases_ram"] == SECOND_RETURN - UNASSIGNED_RETURN, "unassigned 167 RAM already spent")
    # The checksum, classifier and source rows remain as history. The scanner's
    # sealed issuer reads a pre-debit view only for its own claim.
    lease["before_debit"] = dict(lease["before_debit"], ram_bytes=unassigned - UNASSIGNED_RETURN + reserved_scan)
    lease["unassigned_to_other_owners"] = dict(lease["unassigned_to_other_owners"], ram_bytes=unassigned - UNASSIGNED_RETURN)
    shares["private_scan167"] = lease
    shares["unassigned"] = dict(shares["unassigned"], ram_bytes=unassigned - UNASSIGNED_RETURN + exact_admitter)
    shares["ram_return_to_fleet"] += SECOND_RETURN
    shares["remaining_producer_ram"] -= SECOND_RETURN
    need(shares["remaining_producer_ram"] == (8 << 30) + SCAN_RAM
         == prior["publication_ram"] + reserved_scan + lease["unassigned_to_other_owners"]["ram_bytes"],
         "remaining 167 roster does not balance")
    q[RETURN_FIELD] = dict(grant, prior_return=RETURN, cumulative_return=shares["ram_return_to_fleet"],
        terminal_sublease_bytes={k: v[0] for k, v in NAMED.items()}, terminal_phases=shares["phases"],
        unassigned_bytes_returned=UNASSIGNED_RETURN, publisher_slot=8 << 30, scanner_slot=SCAN_RAM,
        retained_guard=shares["guard_ram_separate"], returned_cpu_micros=0, returned_home_bytes=0,
        newly_freed_physical_ram=0)
    return q

def claimant(package):
    # Only the sealed V1 admission binary requires its pre-debit account. Every
    # other caller sees the post-reservation pool, including while the slot is idle.
    p=Path("/proc")/str(os.getppid())
    args=(p/"cmdline").read_bytes().split(b"\0")
    return (len(args)==5 and args[0]==os.fsencode(IMAGE["path"]) and args[1] in (b"admit167",b"quote167")
            and args[2:]==[os.fsencode(package["path"]),package["sha256"].encode(),b""]
            and (p/"exe").samefile(IMAGE["path"]))

def allocate(q,own):
    shares=q["closed_167_suballocations"]
    raw=shares["unassigned"]
    asm=q["epoch167_private_assembly"]
    returned=q["returned_unassigned_167_ram"]
    audits=q["base_169"]["accounting"]["verification168_listener"]["audits"]
    actor=audits["private167"]
    ctl=audits["controls167"]
    base=q["base_169"][FIELD]
    accepted=ctl["accepted"]
    need(FIELD not in q and "private_scan167" not in shares and shares["native_drain"]["sha256"]==DRAIN and
         q["resource_credit_bytes"]==returned["newly_freed_physical_ram"]==returned["returned_cpu_micros"]==0
         and shares["ram_return_to_fleet"]==returned["returned_bytes"]==RETURN
         and base["controller_ram"]==ctl["ram"] and q["base_169"]["ram_margin"]==base["previous_ram_margin"]-ctl["ram"]
         and q["epoch157_lanej_rotation"]["sublease"]["ram_bytes"]==q["epoch157_lanej_rotation"]["sublease"]["cpu_micros_per_second"]==0
         and q["base_169"]["accounting"]["rooms"]["build_ram"]==SCAN_RAM
         and set(raw)=={"ram_bytes","home_bytes","cpu_micros_per_second"} and raw["home_bytes"]>=EVIDENCE,
         "incorrect donor balance, repeated release or competing lease")
    if asm["phase"]=="booked":
        need(asm["booking"]==BOOK and returned["assembly_ram"]==8<<30 and not actor and not accepted and not own,"unrelated pre-turnover assembler")
        phase="queued"
        net=dict(raw)
    else:
        need(asm["phase"]=="closed" and asm["terminal"]["path"]==str(STATE/"PRIVATE_TERMINAL.json")
             and returned["assembly_ram"]==0 and not(actor and accepted),"scanner lacks a drained predecessor")
        phase="closed" if accepted else ("active" if actor else "reserved")
        need(not own or phase=="reserved","claimant is not acquiring the unissued scan")
        net=dict(raw)
        if not accepted:
            need(net["ram_bytes"]>=SCAN_RAM and net["cpu_micros_per_second"]>=SCAN_CPU,"scanner exceeds the released assembler reservation")
            net["ram_bytes"]-=SCAN_RAM
            net["cpu_micros_per_second"]-=SCAN_CPU
    net["home_bytes"]-=EVIDENCE
    allocation=dict(phase=phase,source_booking=BOOK,private_terminal=asm.get("terminal"),source_drain=shares["native_drain"],
                    scope=SCOPE,qualification=QUAL,scanner=actor,receiver=ctl["receiver"],accepted=accepted,
                    reserved_scan_ram=0 if accepted else SCAN_RAM,reserved_scan_cpu_micros=0 if accepted else SCAN_CPU,
                    receiver_ram=ctl["ram"],receiver_cpu_micros=500000 if ctl["ram"] else 0,evidence_bytes=EVIDENCE,unassigned_to_other_owners=net,
                    protected_within_assembler=(phase=="queued"),before_debit=dict(raw),for_exact_admitter=bool(own),
                    additional_scan_ram=0,physical_resource_credit=0)
    shares["unassigned"]=dict(net)
    if own:
        # The native issuer validates and stores its V43 quote immediately before
        # forking. Its 2 GiB/one-core claim is the same named reservation above.
        shares["unassigned"]["ram_bytes"]+=SCAN_RAM
        shares["unassigned"]["cpu_micros_per_second"]+=SCAN_CPU
    shares["private_scan167"]=allocation
    q[FIELD]=allocation
    return q
