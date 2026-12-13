"""Reprice the focused quote, retaining the E227 supervisor and all held memory."""
from pathlib import Path
import hashlib
import os
import runpy
from datetime import datetime
import time

T=runpy.run_path(str(Path(__file__).resolve().with_name('operator.py')))
ROOT,UNIT,BASE,VERIFY=(T[k] for k in ('ROOT','UNIT','V','VERIFY'))


def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def receiver_charge(mounts,owners):
    return sum(r['application_ram_bytes'] for unit,r in mounts.items() if not r['active'] or unit not in owners)


def projector():
    io=T['I']
    actor=VERIFY/'verify-private.py'
    assert io['read'](io['ref'](VERIFY/'installation.json'))['actor']==io['ref'](actor)
    assert io['identity'](actor)['mode']==0o400 and digest(actor)==T['JOINT_ACTOR_SHA']
    declared=runpy.run_path(str(actor))['PROJECTORS']
    assert declared['account_controller.py']=='8764662b89645f9f9ad351f1d08e83cdc380b398a8c9cd782e6082ebf3350aff'
    for name,sha in declared.items():
        item=VERIFY/name
        info=io['identity'](item)
        assert (info['uid'],info['gid'],info['mode'])==(0,0,0o444) and digest(item)==sha
    adapter=runpy.run_path(str(VERIFY/'account_controller.py'))
    path=adapter['CAPTURE']
    info=io['identity'](path)
    assert info['uid']==0 and not info['mode']&0o222 and digest(path)==adapter['CAPTURE_SHA']
    return adapter,runpy.run_path(str(path))


def authorized_config(quote,release):
    # Run the original V7 source and release gate once per new focused census.
    # Its authenticated immutable references are read again at every live capture.
    adapter,helper=projector()
    assert quote['active_diagnostic_227_registration']==release['compiler_controls']['activation']['registration']
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert boot==T['C']['BOOT']
    config=adapter['config'](quote,helper['bound'],boot.replace('-',''))
    assert config['controller_memory_bytes']==512<<20
    assert config['producer_launch']==quote['active_diagnostic_227_registration']
    return config


def project(census,config,adapter,capture):
    controller=adapter['CONTROLLER']
    assert config['delivery_booking']==census['capacity']['delivery_booking']
    assert controller not in census['owners']
    identity=capture(config)
    result=adapter['project'](census,config,identity)
    assert result['owners'].keys()==census['owners'].keys()|{controller}
    assert {k:v for k,v in result.items() if k!='owners'}=={k:v for k,v in census.items() if k!='owners'}
    assert all(result['owners'][k]==v for k,v in census['owners'].items())
    assert result['owners'][controller]==dict(systemd=census['checkpoint_227_controllers'][0],
                                             process_start_ticks=identity['process_start_ticks'])
    assert capture(config)==identity
    return result,identity


def report_bound(quote,read,now):
    completion=read(quote['completion'])
    assert completion['observer']==quote['observer'] and completion['fleet']==quote['fleet']
    fleet=read(quote['fleet'])
    entries=fleet['inventory']['entries']
    assert (fleet['first_epoch'],fleet['last_epoch'])==(201,300)
    assert len(entries)==100 and {item['epoch'] for item in entries}==set(range(201,301))
    [row]=[item for item in entries if item['epoch']==231]
    assert row['state']=='missing' and quote['epoch']==231
    stamp=datetime.fromisoformat(read(quote['observer'])['recorded_at_utc'].replace('Z','+00:00'))
    assert stamp.utcoffset().total_seconds()==0
    deadline=stamp.timestamp()+1800
    assert int(stamp.timestamp())<=quote['recorded_unix_seconds']<=now<deadline
    return row,deadline


def booked(roster):
    capacity=roster['capacity']
    quote=roster['focused_231_quote']
    assert quote['candidate_memory_bytes']==capacity['candidate_total_memory_bytes']==T['RAM']
    assert quote['candidate_disk_bytes']==capacity['candidate_disk_bytes']==T['DISK']
    assert capacity['required_disk_bytes']==capacity['protected_existing_disk_bytes']+T['DISK']
    assert capacity['checkpoint_227_controller_memory_bytes']==512<<20
    hard=growth=T['RAM']+capacity['combined_host_and_periodic_memory_reserve_bytes']
    for name,value in roster['owners'].items():
        service=value['systemd']
        assert service['Id']==name and service['MemorySwapMax']=='0'
        maximum,used=int(service['MemoryMax']),value['memory_current_bytes']
        assert 0<=used<=maximum and maximum>0 and value['process_start_ticks']>0
        hard+=maximum
        growth+=maximum-used
    assert hard==capacity['required_hard_memory_bytes']
    assert growth==capacity['required_remaining_memory_bytes']
    return hard,growth


def check_fit(ops,roster,profile,release,config,held=False):
    props, run, cpus = ops["props"], ops["run"], ops["cpus"]
    original = roster
    booked(original)
    adapter,helper=projector()
    roster, controller = project(original,config,adapter,helper['capture'])
    capacity = roster["capacity"]
    assert not roster["admission_issued"] and not roster["candidate_held"]
    assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
    assert roster["focused_231_quote"]["preflight"] == release["preflight"]
    assert capacity["fits"] and capacity["candidate_disk_bytes"] == 26038239232
    assert capacity["candidate_total_memory_bytes"] == 209916526592
    stage = capacity["protected_226_suffix_state"]
    assert stage in ("verified-closed", "outside-quote")
    if stage == "outside-quote":
        fleet = ops["bound"](roster["fleet"], sealed=False)
        [pair] = [row for row in fleet["inventory"]["entries"] if row["epoch"] == 226]
        assert pair["state"] == "ready-pair" and pair["sidecar_sha256"] == pair["archive_metadata_sha256"]
        assert capacity["pending_suffix226_disk_bytes"] == capacity["pending_suffix226_memory_bytes"] == 0
        assert all(roster[key] is None for key in ("active_delivery_226_claim", "active_suffix_226_registration",
            "active_assembly_226_registration", "active_verification_226_launch", "active_holding_226_launch"))
    selected = {16,17,18,19,26,27}
    physical = selected | {cpu + 64 for cpu in selected}
    assert cpus(capacity["cpus"]) == selected
    assert set(roster["focused_231_quote"]["candidate_cpus"]) == selected
    for cpu in selected:
        assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
    owners = {unit: props(unit) for unit in roster["owners"]}
    for unit, owner in owners.items():
        assert owner == {key: roster["owners"][unit]["systemd"][key] for key in owner}
    guards = {}
    for guard in roster["periodic_guards"].values():
        assert props(guard["timer"], "ActiveState,InvocationID,Unit") == {
            "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"],
        }
        guards[guard["unit"]] = props(guard["unit"], "AllowedCPUs")
    assert profile['guard_unit']==T['GUARD'] and profile['guard_cpu']==26
    assert UNIT not in owners and T['GUARD'] not in guards
    live = {row.split()[0] for row in run("systemctl", "list-units", "--type=service",
            "--state=running,activating", "--plain", "--no-pager", "--no-legend").splitlines()
            if row.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-", "jetstreamer-", "gent-foundation"))}
    if held:
        live.discard(UNIT)
    assert all(cpus(row["AllowedCPUs"]).isdisjoint(physical)
               for unit, row in (*owners.items(), *guards.items()) if unit != profile["guard_unit"])
    assert live <= set(owners)|set(guards)|({UNIT} if held else set()), ('unregistered live owner',live-set(owners)-set(guards))
    held_groups = {f"0::/system.slice/{unit}" for unit in (UNIT,)} if held else set()
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            affinity = os.sched_getaffinity(int(task.name))
            if len(affinity) == os.cpu_count() or affinity.isdisjoint(physical) or not (task / "cmdline").read_bytes():
                continue
            cgroup = (task / "cgroup").read_text().strip()
            assert cgroup in held_groups, f"unbooked task on an epoch 231 CPU sibling: {task}"
        except (FileNotFoundError, ProcessLookupError):
            continue
    receiver=BASE/'horizon229-98979572-parent-compiler-controls-dec10-v2/price-aux.py'
    assert digest(receiver)=='4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c'
    mounts=runpy.run_path(str(receiver))['receivers']()
    held_ram=receiver_charge(mounts,owners)
    margins=price(roster,held_ram)
    assert helper['capture'](config)==controller
    assert 0<=time.time()-original["recorded_unix_seconds"]<90
    return {"registered_controller_227":controller,"margins":margins,"ram_custody":mounts,
            "held_receiver_ram_bytes":held_ram,"startup_memory_bytes":512<<20,"owners":owners,"guards":guards}


def price(roster,extra_ram):
    capacity=roster["capacity"]
    fs = os.statvfs(ROOT if ROOT.exists() else ROOT.parent)
    assert (ROOT if ROOT.exists() else ROOT.parent).stat().st_dev == roster["filesystem_device"]
    available = {line.split()[0]: int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                 if line.startswith(("MemAvailable:", "MemTotal:"))}
    assert capacity['host_total_memory_bytes']==available['MemTotal:']
    margins = {
        "home": min(fs.f_bavail * fs.f_frsize, capacity["available_disk_bytes"]) - capacity["required_disk_bytes"],
        "hard_ram": available["MemTotal:"] - capacity["required_hard_memory_bytes"] - extra_ram,
        "live_ram": min(available["MemAvailable:"], capacity["available_memory_bytes"]) - capacity["required_remaining_memory_bytes"] - extra_ram,
    }
    assert min(margins.values()) >= 0, margins
    return margins


def guarded(ops,quote,config,previous):
    # The complete task, CPU, owner and receiver check just ran under the same lock.
    # Check all service identities, guard timers and current capacity again before release.
    props,run=ops['props'],ops['run']
    adapter,helper=projector()
    roster,identity=project(quote,config,adapter,helper['capture'])
    assert identity==previous['registered_controller_227']
    owners={unit:props(unit) for unit in roster['owners']}
    assert owners==previous['owners']
    guards={}
    for guard in roster['periodic_guards'].values():
        assert props(guard['timer'],'ActiveState,InvocationID,Unit')==dict(
            ActiveState='active',InvocationID=guard['timer_invocation_id'],Unit=guard['unit'])
        guards[guard['unit']]=props(guard['unit'],'AllowedCPUs')
    assert guards==previous['guards']
    current=props(T['GUARD'],'AllowedCPUs,MemoryMax,MemorySwapMax')
    assert current==dict(AllowedCPUs='26',MemoryMax=str(1<<30),MemorySwapMax='0')
    guards[T['GUARD']]={'AllowedCPUs':'26'}
    live={row.split()[0] for row in run('systemctl','list-units','--type=service',
            '--state=running,activating','--plain','--no-pager','--no-legend').splitlines()
          if row.startswith(('horizon-','epoch','foundation-','qa-','archive-','jetstreamer-','gent-foundation'))}
    assert UNIT in live and live<=owners.keys()|guards.keys()|{UNIT}
    assert helper['capture'](config)==identity
    margins=price(roster,previous['held_receiver_ram_bytes'])
    assert 0<=time.time()-quote['recorded_unix_seconds']<90
    return dict(previous,margins=margins,guards=guards)
