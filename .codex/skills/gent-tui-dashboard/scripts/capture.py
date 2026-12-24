"""Capture five private, read-only TUI views from one live supervisor generation."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import time


TABS = ("Lanes", "Entire plan", "Storage", "Repairs", "Forecast history")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Expected --binary ABS_BIN --state ABS_STATE --out ABS_FRESH_PRIVATE_DIR\n")


def unresolved(db, intake):
    """Match View::in_scope and Epoch::delivery_complete. Export no free text."""
    cases = []
    for n, inventory, phase, held, idle in db.execute("""
        SELECT epoch, json_extract(data,'$.inventory'), json_extract(data,'$.phase'),
               json_extract(data,'$.held'), json_extract(data,'$.operation') IS NULL
               AND json_extract(data,'$.owner') IS NULL FROM epochs ORDER BY epoch
    """):
        if (intake and intake['revision'] and not intake.get('follow_growth')
                and n not in intake['carry']
                and not any(lo <= n <= hi for lo, hi in intake['ranges'])):
            continue
        if inventory == 'missing' or (not held and idle and (
                phase == 'landed' or inventory == 'ready-pair' and phase in ('ready_pair', 'reconcile'))):
            continue
        if inventory not in ('archive-only', 'sidecar-only', 'invalid-sidecar',
                             'metadata-mismatch', 'ready-pair'):
            inventory = 'unknown'
        cases.append([n, inventory])
    return cases


def repairs(db, generation):
    """Export only public epoch numbers and fixed states, never conversation text."""
    result = []
    rows = db.execute("""
        SELECT t.epoch, json_extract(s.v,'$.generation'), json_extract(s.v,'$.status'),
               json_extract(s.v,'$.turns'), json_extract(s.v,'$.context'),
               json_extract(e.data,'$.operation') IS NULL AND json_extract(e.data,'$.owner') IS NULL,
               x.kind='diagnostic' AND x.result IS NULL AND json_extract(e.data,'$.owner.matched')=1
        FROM tickets t JOIN epochs e ON e.epoch=t.epoch
        LEFT JOIN settings s ON s.k='lane-agent:' || t.id
        LEFT JOIN effects x ON x.id=json_extract(e.data,'$.operation') AND x.epoch=t.epoch
        WHERE t.result IS NULL ORDER BY t.epoch
    """)
    for n, owner, status, turn, context, idle, replay in rows:
        active = owner == generation and status in ('working', 'checking merge')
        state = 'open'
        if replay:
            state = 'diag'
        elif active:
            state = 'thinking'
        elif idle and owner is None and status == 'continuing' and context and turn:
            # Match the current turn, not an earlier blocked reply on the same epoch.
            last = db.execute("""
                SELECT json_extract(data,'$.body.message.role'),
                       json_extract(data,'$.body.message.epoch'),
                       json_extract(data,'$.body.message.turn'),
                       json_extract(data,'$.body.message.context'),
                       json_extract(data,'$.body.message.coordinator'),
                       json_extract(data,'$.body.message.reply.goal_status')
                FROM evidence WHERE epoch=? AND kind='lane_conversation_v1'
                ORDER BY rowid DESC LIMIT 1
            """, (n,)).fetchone()
            if last == ('agent', n, turn, context, status, 'blocked'):
                state = 'blocked'
        result.append([n, state, active])
    return result


def snapshot(state):
    # One short snapshot including the WAL. Never hold a reader across tmux waits.
    uri = (state / "state.db").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
        db.execute("BEGIN")
        rows = dict(db.execute(
            "SELECT k,v FROM settings WHERE k IN "
            "('generation','controller','owners_checked','disk_inventory_v1','intake_v1')"
        ))
        cases = unresolved(db, json.loads(rows.get('intake_v1', 'null')))
        tickets = repairs(db, json.loads(rows['generation']))
    gen = json.loads(rows["generation"])
    ctl = json.loads(rows["controller"])
    owners = json.loads(rows["owners_checked"])
    if (any(type(n) is not int or n <= 0
            for n in (gen, ctl["generation"], ctl["pid"], ctl["start"]))
            or ctl["generation"] != gen
            or ctl["boot"] != Path("/proc/sys/kernel/random/boot_id").read_text().strip()):
        raise ValueError
    proc = Path("/proc") / str(ctl["pid"])
    # Field 22 follows a parenthesized comm that can itself contain spaces and ')'.
    if int((proc / "stat").read_bytes().rsplit(b")", 1)[1].split()[19]) != ctl["start"]:
        raise ValueError
    os.readlink(proc / "exe")
    now = int(time.time())
    if (not isinstance(owners, list) or len(owners) != 2
            or any(type(n) is not int for n in owners)
            or owners[0] != gen or not 0 <= now - owners[1] <= 125):
        raise ValueError
    disk_age = None
    try:
        disk = json.loads(rows.get("disk_inventory_v1", "null"))
    except ValueError:
        disk = None
    if isinstance(disk, dict) and disk.get("complete") is True:
        finished = disk.get("finished")
        if type(finished) is int and 0 <= now - finished <= 900:
            disk_age = now - finished
    return ctl, dict(generation=gen, captured=now, owners_age=now - owners[1],
                     disk_age=disk_age, unresolved=cases, repairs=tickets,
                     disk_partial=isinstance(disk, dict) and disk.get('complete') is False)


def views(binary, state):
    with tempfile.TemporaryDirectory(prefix="tui-", dir="/tmp") as private:
        def tmux(*args):
            return subprocess.run(
                ["/usr/bin/tmux", "-f", "/dev/null", "-S", private + "/s", *args],
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "TERM": "xterm-256color"},
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                check=True, timeout=5, encoding="utf-8",
            ).stdout

        frames = {}
        try:
            tmux("new-session", "-d", "-s", "capture", "-x", "215", "-y", "305",
                 "--", str(binary), "--state", str(state), "tui")
            time.sleep(2)
            for key in "23451":
                tmux("send-keys", "-t", "=capture:", "-l", key)
                title = "╭─ " + TABS[int(key) - 1] + " · "
                for _ in range(4):
                    time.sleep(0.6)
                    frame = tmux("capture-pane", "-pt", "=capture:")
                    if any(line.startswith(title) for line in frame.splitlines()):
                        frames[key] = frame
                        break
                else:
                    raise ValueError
        finally:
            tmux("kill-session", "-t", "=capture")
        return frames


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    for arg in ("--binary", "--state", "--out"):
        parser.add_argument(arg, required=True, type=Path)
    args = parser.parse_args()
    if not all(p.is_absolute() and ";" not in str(p) for p in vars(args).values()):
        raise ValueError
    os.umask(0o077)
    before, initial = snapshot(args.state)
    args.out.mkdir(mode=0o700)
    frames = views(args.binary, args.state)
    after, facts = snapshot(args.state)
    if before != after or any(initial[k] != facts[k] for k in ('unresolved', 'repairs')):
        raise ValueError
    files = {f"view-{key}.txt": frame for key, frame in frames.items()}
    files["facts.json"] = json.dumps(facts) + "\n"
    for name, body in files.items():
        fd = os.open(args.out / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(body)


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt):
        raise SystemExit("Capture unavailable. Check live controller, owner freshness and private paths.") from None
