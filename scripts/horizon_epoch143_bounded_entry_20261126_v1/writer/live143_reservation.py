"""Measure the third 143 producer under the guard used by its existing admission."""

def process_identity(pid):
    directory = Path('/proc') / str(pid)
    exe = (directory / 'exe').stat()
    return (int((directory / 'stat').read_text().rsplit(') ', 1)[1].split()[19]),
            exe.st_dev, exe.st_ino, (directory / 'cgroup').read_text().strip())


def sample_live_reservation():
    owner = native()
    if not owner or owner['phase'] != 'released':
        return None
    actor = read(owner['actor'])
    progress_path = Path(owner['actor']['path']).with_name('FIRST_PROTECTED_PROGRESS.json')
    if not progress_path.exists():
        return None
    progress_ref = ref(progress_path)
    progress = read(progress_ref)
    telemetry = runpy.run_path(str(Path(__file__).with_name('third143_guard.py')))
    guard_ref, sample = telemetry['latest'](actor, read(actor['guard_plan']))
    parent, worker = actor['producer_pid'], progress['worker_pid']
    need(progress['held_owner'] == owner['actor'] and progress['producer_invocation_id'] == owner['iid']
         and progress['producer_pid'] == parent and [row[0] for row in sample['workers']] == [worker],
         '143 progress and native guard disagree on the worker')
    group_name = '/system.slice/' + owner['unit']
    group = Path('/sys/fs/cgroup' + group_name)
    group_stat = group.stat()
    cap = 40 * GIB

    def counters():
        need(not any(path.is_dir() for path in group.iterdir())
             and (group / 'memory.max').read_text().strip() == str(cap)
             and all((group / key).read_text().strip() == '0' for key in ('memory.swap.max', 'memory.swap.current'))
             and set((group / 'cgroup.procs').read_text().split()) == {str(parent), str(worker)}
             and os.path.samestat(group_stat, group.stat()), 'changed third 143 cgroup or limits')
        values = dict(line.split() for line in (group / 'memory.stat').read_text().splitlines())
        return [int(values['anon']), int((group / 'memory.current').read_text())]

    first = counters()
    rows = []
    for pid, ticks in ((parent, actor['start_ticks']), (worker, progress['worker_start_ticks'])):
        process = process_identity(pid)
        need(process[0] == ticks and process[3] == '0::' + group_name, 'changed 143 process identity')
        if pid == worker:
            exe = Path(progress['worker_path']).stat()
            need(process[1:3] == (exe.st_dev, exe.st_ino), 'foreign 143 worker image')
        values = {}
        for line in (Path('/proc') / str(pid) / 'smaps_rollup').read_text().splitlines():
            key, _, data = line.partition(':')
            if key in ('Pss_Anon', 'Anonymous', 'SwapPss'):
                number, unit = data.split()
                need(unit == 'kB' and number.isdecimal(), 'invalid 143 process memory')
                values[key] = int(number) * 1024
        need(0 <= values['Pss_Anon'] <= values['Anonymous'] and values['SwapPss'] == 0
             and process == process_identity(pid), 'changed 143 process during residency measurement')
        # The first sample passes through the native roster's JSON interface.
        rows.append(dict(pid=pid, identity=list(process), pss_anon=values['Pss_Anon']))
    last = counters()
    resident = min(*first, *last, cap, sum(row['pss_anon'] for row in rows))
    need(resident >= 0, 'negative 143 residency')
    return dict(owner=owner, guard=guard_ref, progress=progress_ref, group=[group_stat.st_dev,group_stat.st_ino],
                processes=rows, counters=[first,last], resident=resident, cap=cap, closure=actor['closure'])


def live_runway(quote, dormant, remaining, sample):
    raw = quote['base_169']['native']['raw']
    owner = raw['third_hourly_143_owner']
    observed = sample['owner']
    prefix = read(sample['closure'])
    need(owner and (owner['iid'],owner['actor'],owner['phase'],owner['floor']) ==
         (observed['iid'],observed['actor'],'released',observed['floor'])
         and not raw['replacement143'] and raw['hourly_ram_resident'] == 0 and not quote['resource_credit_bytes']
         and prefix['reader_drained'] and not prefix['publication_authorized']
         and prefix['terminal'] == quote['closed_143']['original_second_success']
         and prefix['archive_bytes'] == 1_759_789_770 and prefix['terminal_slot'] == 61_794_627
         and quote['closed_143']['retained_home'] == 64 * GIB + EVIDENCE
         and dormant and remaining == 64 * GIB - dormant['physical_bytes'],
         'closed second 143 custody or live third allocation changed')
    occupied = min(owner['physical'], observed['physical'])
    need(0 < occupied < TREE, 'third 143 tree outside paid cap')
    return dict(first=sample, prior_runway=remaining, retained_bytes=dormant['physical_bytes'],
                early_occupied=occupied, floor=owner['floor'], acceptance=sample['closure'], terminal=prefix['terminal'])


def bracket_live_reservation(whole, owner, evidence, last):
    first = evidence['first']
    for row in (first, last):
        need(row and row['owner']['iid'] == owner['iid'] and row['owner']['actor'] == owner['actor']
             and row['owner']['phase'] == owner['phase'] == 'released'
             and row['owner']['floor'] == owner['floor'] == evidence['floor']
             and row['cap'] == 40 * GIB, '143 producer changed across the full roster')
    need(first['group'] == last['group'] and first['progress'] == last['progress']
         and first['closure'] == last['closure'], '143 cgroup or sealed progress changed')
    need([(p['pid'],p['identity']) for p in first['processes']] ==
         [(p['pid'],p['identity']) for p in last['processes']], '143 process identities changed')
    need(whole['closed143_compute_return']['retained_ram'] == RETAINED
         and whole['base_169']['native']['raw']['hourly_ram_resident'] == 0,
         '143 resident pages already attributed')
    occupied = min(evidence['early_occupied'], last['owner']['physical'], owner['physical'])
    resident = min(first['resident'], last['resident'], REBOOK_RAM)
    need(0 < occupied < TREE and resident >= 0, 'invalid 143 tree or RAM bounds')
    return occupied, resident


RECORDER_UNIT = 'horizon-capture-143-third-hourly-exit-20261128-v1.service'
RECORDER_ARM = dict(path=str(BASE/'guard-retry-v2/terminal-capture-v1/ARMED.json'),
                    sha256='6f27b37b1b39ccbc1ca1381053a8679586d40da9324bfea52c201af53e882bec')
RECORDER_BOOKING = dict(path=str(Path(RECORDER_ARM['path']).with_name('CAPTURE_PRICE_1795894323696444605.json')),
                        sha256='29d8110689af1dbe2254c3f9a744644e87f38b794801404dcd0f6da5c1396682')


def recorder_status(owner):
    armed = read(RECORDER_ARM)
    binding = armed['bindings']
    booking = read(RECORDER_BOOKING)
    who = armed['actor']
    need(binding['booking'] == RECORDER_BOOKING and armed['pidfd_bound'] and armed['unit_reference_held']
         and not armed['publication_authorized'] and armed['native']['InvocationID'] == who['producer_invocation_id']
         and read(binding['actor']) == who and binding['interval_ordinal'] == 3 and binding['last_slot'] == 61_801_662
         and booking['fits'] and booking['only_passive_exit_observation'] and booking['unit'] == RECORDER_UNIT
         and (booking['additional_memory_bytes'],booking['additional_home_bytes'],booking['cpu_micros']) ==
             (48 << 20, 1 << 20, 50_000), 'different 143 exit recorder booking')
    state = manager(RECORDER_UNIT)
    result = dict(unit=RECORDER_UNIT, armed=RECORDER_ARM, booking=RECORDER_BOOKING,
                  invocation=armed['watcher_invocation'], memory=48 << 20, home=1 << 20, cpu=50_000)
    if state['ActiveState'] in ('failed','inactive'):
        need(not state['Job'] and not state['ControlGroup'] and state['MainPID'] == state['ControlPID'] == '0',
             '143 exit recorder is still draining')
        return dict(result, active=False)
    pid = int(state['MainPID'])
    need(owner and owner['actor'] == binding['actor'] and owner['iid'] == who['producer_invocation_id']
         and pid > 1 and state['ActiveState'] == 'active' and state['SubState'] == 'running'
         and state['InvocationID'] == result['invocation'] and state['ControlPID'] == '0' and not state['Job']
         and state['ControlGroup'] == '/system.slice/'+RECORDER_UNIT and state['MemoryMax'] == str(result['memory'])
         and state['MemorySwapMax'] == '0' and state['CPUQuotaPerSecUSec'] == '50ms',
         'foreign 143 exit recorder or resource ceiling')
    root = Path('/proc')/str(pid)
    target_pid = who['producer_pid']
    impl = Path(binding['watcher_implementation']['path'])
    identity = process_identity(pid)
    group = Path('/sys/fs/cgroup'+state['ControlGroup'])
    fds = [fd for fd in (root/'fd').iterdir() if str(fd.readlink()) == 'anon_inode:[pidfd]']
    need(identity[3] == '0::'+state['ControlGroup'] and (group/'cgroup.procs').read_text().split() == [str(pid)]
         and (root/'exe').samefile('/usr/bin/python3') and ref(impl) == binding['watcher_implementation']
         and os.fsencode(impl) in (root/'cmdline').read_bytes().split(b'\0') and len(fds) == 1
         and re.search(r'^Pid:\s*'+str(target_pid)+r'$', (root/'fdinfo'/fds[0].name).read_text(), re.M)
         and process_identity(target_pid)[0] == who['start_ticks'] and process_identity(pid) == identity,
         'unbound 143 exit recorder process or pidfd')
    return dict(result, active=True, pid=pid, start_ticks=identity[0], target_pid=target_pid)


def charge_recorder(whole, recorder):
    need('third143_exit_recorder' not in whole, 'duplicate 143 exit recorder reservation')
    whole['required_home'] += recorder['home']
    whole['home_margin'] = min(whole['home_margin']-recorder['home'], whole['available_home']-whole['required_home'])
    whole['required_ram'] += recorder['memory']
    whole['ram_margin'] = whole['available_ram']-whole['required_ram']
    donor = whole['donor_compute']['usable_166_cpu_micros']
    # The issued donor is gross. Its existing replay, compiler and capture reservations stay charged.
    cpu_remaining = donor - 3_000_000 - 500_000 - 150_000 - recorder['cpu']
    need(cpu_remaining >= 0, 'unfunded 143 exit recorder CPU')
    whole['third143_exit_recorder'] = dict(recorder, remaining_donor_cpu_micros=cpu_remaining)
    whole['fits'] = whole['fits'] and min(whole['ram_margin'],whole['home_margin']) >= 0
    return whole
