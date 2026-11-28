"""Specialize the accepted held launcher and journal recorder for the next hourly Bank."""
import ast
from pathlib import Path

RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
BASE = RT / "epoch143-fourth-hourly-20261128-v1"
THIRD = RT / "epoch143-third-hourly-20261128-v1"
SEAL = "75f93998cbbc57370cb97f522127b7cdd37552ea4ff8a7a213144bbc4d840ea8"
LAUNCH = "38a3f001a66e8c2c1764e799843e58b3dc3da146227ee71afd6d7faac36e8580"
CAPTURE = "89c5c5e81f1c9252cde080b54d8487f7ca21173a739f54371c10a592381173e9"
GUARD_READER = "8e378d99868a593d57d0e29f3c51db0a0b70c9b04cd2df26b1c0fa8ce37df9e9"


def once(body, old, new):
    if body.count(old) != 1:
        raise ValueError("unexpected sealed operator before " + old)
    return body.replace(old, new)


def section(body, start, end, replacement):
    a = body.index(start)
    b = body.index(end, a)
    return body[:a] + replacement + body[b:]


def names(body):
    return (body.replace("143-third-hourly", "143-fourth-hourly")
            .replace("143-private-third-hourly", "143-private-fourth-hourly")
            .replace("third143_guard", "fourth143_guard")
            .replace("third_hourly143", "fourth_hourly143")
            .replace("third_hourly_143_accounting", "fourth_hourly_143_accounting")
            .replace("third143_roster", "fourth143_roster")
            .replace("THIRD_143_REFUSED", "FOURTH_143_REFUSED")
            .replace("third 143", "fourth 143").replace("third interval", "fourth interval"))


def derive(launcher, recorder, telemetry, image):
    body = names(launcher)
    body = once(body, "ORIGINAL = telemetry.BASE\nBASE = telemetry.RETRY", "BASE = telemetry.BASE")
    body = body.replace('ORIGINAL / "', 'BASE / "')
    body = once(body, 'route["additional_ram"] == 36 * GIB', 'route["additional_ram"] == 0')
    body = once(body, '         and ready["fourth143_guard_retry"] == booking["retry_scope"]\n', '')
    body = section(body, "    scope = ref(BASE/", '    need(contract["unit"]', '''    operator = contract["operator"]
    need(contract_ref["path"] == str(BASE / "contract-v1/LAUNCH_PROFILE.json")
         and operator["path"] == str(BASE / "operator-v1/deployment-seal-receipt.json")
         and member(Path(__file__).parent, Path(__file__).name, operator) == ref(Path(__file__))
         and member(Path(__file__).parent, "fourth143_guard.py", operator) == ref(Path(telemetry.__file__))
         and guard_seal == contract["tools_seal"], "different fourth operator or native tools")
''')
    body = body.replace('    booking["retry_scope"] = scope\n', '')
    body = once(body, 'actor.update(retry_scope=scope, first_guard_inode=sample_inode)',
                'actor["first_guard_inode"] = sample_inode')
    body = section(body, '    previous = telemetry.archived', '    enrollment(booking)\n    started', '''
    fd = telemetry.private_dir(RECEIPTS)
    try:
        need(not os.listdir(fd), "fourth guard directory is occupied")
    finally:
        os.close(fd)
''')
    body = once(body, 'samples = sorted((p for p in RECEIPTS.glob("sample-*.json") if p.name != telemetry.FIRST),',
                'samples = sorted(RECEIPTS.glob("sample-*.json"),')
    body = once(body, '("prefix_acceptance", "prefix_acceptance_original", "source_packet", "prior_compute_return")',
                '("prefix_acceptance", "prefix_acceptance_original", "source_packet", "predecessor_terminal", "qualified_parent")')
    body = once(body, 'paid["owner"]["floor"] == paid["minimum_sibling_floor"] == floor',
                'paid["owner"]["floor"] == floor and paid["minimum_sibling_floor"] <= floor')
    body = once(body, "replaced_first_interval=True", "predecessor_invocation=contract['predecessor_iid']")
    body = once(body, 'Launch the guarded second private epoch 143 interval', 'Launch the guarded fourth private epoch 143 interval')
    # Input was read back during intake. Bind the exact retained path, size and inode before slicing the payload.
    body = once(body, '    need(ref(Path(custody["snapshot"]["path"])) == custody["snapshot"], "bootstrap payload changed")',
                '''    snap = Path(custody["snapshot"]["path"])
    source = read(contract['source_packet'])['local_file']
    snapshot_stat = snap.lstat()
    need((str(snap), snapshot_stat.st_dev, snapshot_stat.st_ino, snapshot_stat.st_size, snapshot_stat.st_nlink) ==
         (source['path'], source['device'], source['inode'], source['size'], 1)
         and snap.resolve(strict=True) == snap and ref(snap) == custody['snapshot']
         and contract['read_only_bind_map'][str(snap)] == str(snap), "single-copy bootstrap changed")''')
    recv = names(telemetry)
    recv = section(recv, "RETRY = ", "UNIT = ", "")
    recv = section(recv, "IMAGE = ", "TREE = ", f"IMAGE = {image!r}\n")
    recv = section(recv, "    omit = ", "    # Native samples", "    paths = directory.glob('sample-*.json')\n")
    recv = section(recv, "# Immutable evidence", "def immutable(", "")
    cap = names(recorder)
    cap = once(cap, '    if item.name == telemetry.FIRST:\n        return None\n', '')
    cap = once(cap, 'START = 61_794_628\nEND = 61_801_662', 'START = 61_801_663\nEND = 61_808_486')
    cap = once(cap, "at slot 61794627 before replay entries", "at slot 61801662 before replay entries")
    cap = once(cap, 'and ticks(worker) == worker_ticks and not (RECEIPTS / "stop-intent.json").exists(),',
               '''and ticks(pid) == actor["start_ticks"] and ticks(worker) == worker_ticks
             and worker in {int(value) for value in (cgroup / "cgroup.procs").read_text().split()}
             and not (RECEIPTS / "stop-intent.json").exists(),''')
    cap = once(cap, '        if not before or not after:', '''        if not before or not after:
            continue
        if after[0]["sample_unix_seconds"] - before[-1]["sample_unix_seconds"] > 30:''')
    output = {"launch_fourth_hourly143.py": body, "capture_fourth_hourly143.py": cap,
              "fourth143_guard.py": recv}
    for name, text in output.items():
        ast.parse(text, filename=name)
    return output
