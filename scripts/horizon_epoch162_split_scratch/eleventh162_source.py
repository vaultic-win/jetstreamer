"""Bind the eleventh epoch 162 source to the actual tenth checkpoint and compact range."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eleventh162_read import LAST, PACKET, SCHEMA, SOURCE_SHA
from tenth162_source import HOME, RT, VERSION_LIST, identity, need, read, reference, save

PREVIOUS = RT / "epoch162-tenth-replay-20261130-v1"
PRIOR_UNIT = "horizon-qualify-162-tenth-replay-20261130-v1.service"
INVOCATION = "00fcdfd1810542dc8bc17301728b5512"
BOOT = 70_054_025
FIRST = BOOT + 1
SOURCE = dict(path=str(PACKET / "TERMINAL_SOURCE.json"), sha256=SOURCE_SHA)
SCOPE = dict(path=str(PREVIOUS / "SCOPE_54.json"),
             sha256="fb95e1d2ed7a73da5edf76e8e7f7da6121803f391e1dfd012dd32c8a03d12338")
HELD = dict(path=str(PREVIOUS / "split-v1/HELD_OWNER.json"),
            sha256="e4f5c5aeeef7c3c79810b1c3d927f8112a055a8832b035212aa89be79ffa1260")
GRANT = dict(path=str(PREVIOUS / "split-v1/GRANT.json"),
             sha256="d5fbcebf1e6426f9dee76b43fecd655f4a1d3f36255e3439f7e8f89d296d49f7")
BOOT_READ = dict(path=str(RT / "epoch162-tenth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                 sha256="21d9d36e874a532c9737d8c643489cb41440e61ad0e1621f91fa098094326991")
END_READ = RT / "epoch162-eleventh-input-20261130-v1/TERMINAL_READ_COMPLETE.json"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
TENTH_FIRST = 70_046_941


@dataclass(frozen=True)
class CheckpointInterval:
    name: str
    previous: str
    previous_first: int
    boot: int
    last: int
    invocation: str
    source: dict
    scope: dict
    held: dict
    grant: dict
    boot_read: dict
    bootstrap_generation: str
    terminal_generation: str
    bank_schema: str
    version_list: dict | None = None

    @property
    def predecessor(self):
        return Path(self.scope["path"]).parent

    @property
    def packet(self):
        return Path(self.source["path"]).parent

    @property
    def unit(self):
        return f"horizon-qualify-{replay_name(self.previous).removeprefix('epoch')}.service"


def replay_name(interval_name):
    if interval_name in ("thirtyfourth", "thirtyfifth", "thirtysixth", "thirtyseventh", "thirtyeighth"):
        date = "20261203"
    elif interval_name in ("twentyeighth", "twentyninth", "thirtieth", "thirtyfirst", "thirtysecond", "thirtythird"):
        date = "20261202"
    else:
        date = "20261130"
    return f"epoch162-{interval_name}-replay-{date}-v1"


ELEVENTH = CheckpointInterval("eleventh", "tenth", TENTH_FIRST, BOOT, LAST, INVOCATION,
                              SOURCE, SCOPE, HELD, GRANT, BOOT_READ,
                              "1634787243872607", "1634787239959337", SCHEMA)


def inputs(interval=ELEVENTH):
    first = interval.boot + 1
    prior, held, grant = map(read, (interval.scope, interval.held, interval.grant))
    need(prior["unit"] == held["producer_unit"] == interval.unit and prior["last_slot"] == interval.boot
         and held["producer_invocation_id"] == grant["iid"] == interval.invocation and grant["held"] == interval.held,
         "different predecessor interval custody")
    boot_read = read(interval.boot_read)
    boot = boot_read["source"]
    source = read(interval.source)
    end = source["terminal"]
    need(source["epoch"] == 162 and (source["first"], source["last"]) == (first,interval.last)
         and (boot["generation"],end["generation"]) == (interval.bootstrap_generation, interval.terminal_generation),
         "different generation-pinned checkpoint pair")
    version_list = VERSION_LIST if interval.version_list is None else interval.version_list
    catalog = Path(version_list["path"])
    need(reference(catalog) == version_list, "versioned catalog changed")
    prefix = "gs://mainnet-beta-ledger-us-ny5/69983760/hourly/snapshot-"
    candidates = []
    for line in catalog.read_text().splitlines():
        line = line.strip()
        if line.startswith(prefix) and ".tar.zst#" in line:
            boundary = line[len(prefix):].split("-",1)[0]
            if boundary.isdecimal() and interval.boot <= int(boundary) <= interval.last:
                candidates.append((int(boundary),line))
    need(sorted(candidates) == [(interval.boot,boot["storage_url"]),(interval.last,end["storage_url"])],
         "different hourly catalog continuity")
    resident = read(prior["original_inodes"])
    for row in resident["originals"]:
        need(identity(Path(row["source"])) == row["identity"], "changed resident original")
    coverage = read(prior["original_slot_coverage"])
    index = Path(coverage["source"])
    raw = index.read_bytes()
    expected = next(entry["sha256"] for entry in read(coverage["manifest"])["entries"]
                    if entry["epoch"] == 162)
    need(identity(index) == coverage["source_identity"] and len(raw) == 432000 * 12
         and sha256(raw).hexdigest() == expected == coverage["independent_raw_sha256"],
         "different epoch 162 source index")
    offset = (first - 162 * 432000) * 12
    positions = interval.last - first + 1
    rows = raw[offset:offset + positions * 12]
    entries = [(i,start,length) for i,(start,length) in enumerate(struct.iter_unpack("<QI",rows), first) if length]
    length = sum(length for _,_,length in entries)
    need(len(rows) == positions * 12 and positions == source["positions"]
         and len(entries) == source["encoded_positions"] and (entries[0][0],entries[-1][0]) == (first,interval.last)
         and all(a[1] + a[2] <= b[1] for a,b in zip(entries,entries[1:]))
         and length == source["indexed_bytes"] and sha256(rows).hexdigest() == source["interval_sha256"],
         "different checkpoint interval coverage")
    return dict(schema=f"horizon-162-{interval.name}-source-v1", epoch=162, first=first, last=interval.last,
                positions=positions, bootstrap=boot, terminal=end, source=interval.source, bootstrap_read=interval.boot_read,
                prior_held=interval.held, prior_grant=interval.grant, prior_scope=interval.scope, version_list=version_list,
                resident=prior["original_inodes"], source_index=reference(index),
                source_index_manifest=coverage["manifest"], encoded_positions=len(entries),
                indexed_bytes=length, skipped_positions=positions-len(entries),
                interval_sha256=source["interval_sha256"], archive_publication_authorized=False)


def verify_bank(pin, source, slot):
    row = read(pin)
    witness = read(row["receipt"])
    raw = witness["raw_archive_readback"]
    need(row["exit"] == 0 and row["source"] == witness["source"] == source
         and row["pid1"]["MESSAGE_ID"] == SUCCESS and row["pid1"]["INVOCATION_ID"] == witness["invocation_id"]
         and not witness["payload_stored"] and witness["bank"]["epoch"] == 162
         and witness["bank"]["slot"] == slot and witness["bank"]["slot_complete"]
         and raw["bytes"] == source["size"] and all(raw[k] == source[k] for k in ("md5_hash","crc32c_hash")),
         "different independent Bank generation or invocation")
    return witness


def verified_inputs(interval=ELEVENTH):
    pair = inputs(interval)
    bootstrap = verify_bank(interval.boot_read, pair["bootstrap"], interval.boot)
    end = reference(RT / interval.packet.name / "TERMINAL_READ_COMPLETE.json")
    terminal = verify_bank(end, pair["terminal"], interval.last)
    need(terminal["schema"] == interval.bank_schema, "different independent Bank reader")
    return dict(pair, bootstrap_witness=read(interval.boot_read)["receipt"],
                bootstrap_sha256=bootstrap["raw_archive_readback"]["sha256"], terminal_read=end,
                terminal_witness=read(end)["receipt"], terminal_sha256=terminal["raw_archive_readback"]["sha256"])


def bind_previous(interval):
    pair = verified_inputs(interval)
    completion = predecessor_closure(interval, read(pair["bootstrap_witness"]))
    return dict(pair, **{f"{interval.previous}_closure": completion})


def predecessor_closure(interval, bootstrap):
    completion = reference(interval.predecessor / "split-v1/TERMINAL.json")
    closed = read(completion)
    held = read(interval.held)
    grant = read(interval.grant)
    archive = closed["archive"]
    manifest = archive["typed_manifest"]
    terminal = manifest["terminal"]
    need(closed["private_checkpoint_matched"] and not closed["canonical_writes"]
         and not closed["complete_epoch"] and not closed["resource_credit_bytes"]
         and not closed["whole_archive_playback"] and not grant["canonical_publication_authorized"]
         and closed["grant"] == interval.grant and closed["held"] == interval.held
         and manifest["epoch"] == 162 and manifest["output_slot_start"] == interval.previous_first
         and manifest["output_slot_count"] == interval.boot - interval.previous_first + 1
         and terminal["slot"] == interval.boot and terminal["slot_complete"]
         and terminal["bank_hash"] == bootstrap["bank"]["bank_hash"]
         and terminal["accounts_hash"] == bootstrap["accounts_hash"]
         and manifest["archive_sha256"] == archive["sha256"]
         and closed["terminal_bank"]["checkpoint"][:3] == [str(interval.boot),terminal["bank_hash"],terminal["accounts_hash"]],
         "different completed predecessor interval or bootstrap Bank")
    image = Path(closed["image_path"])
    st = image.lstat()
    mounts = held["mounts"]
    need(image == HOME / interval.predecessor.name / "mutable.ext4"
         and image.resolve(strict=True) == image and str(image) == mounts["backing"]
         and stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and not st.st_mode & 0o222
         and [st.st_dev,st.st_ino,st.st_size] == closed["image"] == mounts["image"]
         and archive["kernel_backing"] == "/" + str(image.relative_to("/home/sol")),
         "different retained predecessor image")
    witness = closed["pid1"]
    native = subprocess.check_output(["/usr/bin/journalctl","-q","--no-pager","-o","json",
        "--cursor="+witness["__CURSOR"],"-n","1","_PID=1","_UID=0","UNIT="+interval.unit,
        "INVOCATION_ID="+interval.invocation,"MESSAGE_ID="+SUCCESS], timeout=15)
    event = json.loads(native)
    need(all(event.get(key) == value for key,value in witness.items()), "different native predecessor receipt")
    guard = interval.unit.replace("-qualify-", "-guard-")
    for unit in (interval.unit, guard, guard.removesuffix(".service")+".timer"):
        observed = subprocess.run(["/usr/bin/systemctl","show","--all","--no-pager",
            "-p","Id,ActiveState,Job,ControlGroup,MainPID,ControlPID","--",unit],
            capture_output=True,text=True,timeout=15)
        status = dict(row.split("=",1) for row in observed.stdout.splitlines())
        need(observed.returncode in (0,4) and status["Id"] == unit and status["ActiveState"] == "inactive"
             and not status["Job"] and not status.get("ControlGroup")
             and status.get("ControlPID","0") == status.get("MainPID","0") == "0"
             and not (Path("/sys/fs/cgroup/system.slice") / unit).exists(), "predecessor guard or worker still holds custody")
    return completion


def bind_tenth():
    return bind_previous(ELEVENTH)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("check","verify","bind"))
    mode = cli.parse_args().mode
    os.umask(0o077)
    if mode == "check":
        result = inputs()
    elif mode == "verify":
        result = save(PACKET / "VERIFIED_INPUTS.json", verified_inputs())
    else:
        result = save(PACKET / "CHECKPOINT_PAIR_METADATA.json", bind_tenth())
    print(json.dumps(result,sort_keys=True))
