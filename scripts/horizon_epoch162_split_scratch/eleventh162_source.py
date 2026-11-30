"""Bind the eleventh epoch 162 source to the actual tenth checkpoint and compact range."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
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


def inputs():
    prior, held, grant = map(read, (SCOPE, HELD, GRANT))
    need(prior["unit"] == held["producer_unit"] == PRIOR_UNIT and prior["last_slot"] == BOOT
         and held["producer_invocation_id"] == grant["iid"] == INVOCATION and grant["held"] == HELD,
         "different tenth interval custody")
    boot_read = read(BOOT_READ)
    boot = boot_read["source"]
    source = read(SOURCE)
    end = source["terminal"]
    need(source["epoch"] == 162 and (source["first"], source["last"]) == (FIRST,LAST)
         and (boot["generation"],end["generation"]) == ("1634787243872607","1634787239959337"),
         "different generation-pinned checkpoint pair")
    catalog = Path(VERSION_LIST["path"])
    need(reference(catalog) == VERSION_LIST, "versioned catalog changed")
    prefix = "gs://mainnet-beta-ledger-us-ny5/69983760/hourly/snapshot-"
    candidates = []
    for line in catalog.read_text().splitlines():
        line = line.strip()
        if line.startswith(prefix) and ".tar.zst#" in line:
            boundary = line[len(prefix):].split("-",1)[0]
            if boundary.isdecimal() and BOOT <= int(boundary) <= LAST:
                candidates.append((int(boundary),line))
    need(sorted(candidates) == [(BOOT,boot["storage_url"]),(LAST,end["storage_url"])],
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
    offset = (FIRST - 162 * 432000) * 12
    positions = LAST - FIRST + 1
    rows = raw[offset:offset + positions * 12]
    entries = [(i,start,length) for i,(start,length) in enumerate(struct.iter_unpack("<QI",rows), FIRST) if length]
    length = sum(length for _,_,length in entries)
    need(len(rows) == positions * 12 and positions == source["positions"]
         and len(entries) == source["encoded_positions"] and (entries[0][0],entries[-1][0]) == (FIRST,LAST)
         and all(a[1] + a[2] <= b[1] for a,b in zip(entries,entries[1:]))
         and length == source["indexed_bytes"] and sha256(rows).hexdigest() == source["interval_sha256"],
         "different eleventh interval coverage")
    return dict(schema="horizon-162-eleventh-source-v1", epoch=162, first=FIRST, last=LAST,
                positions=positions, bootstrap=boot, terminal=end, source=SOURCE, bootstrap_read=BOOT_READ,
                prior_held=HELD, prior_grant=GRANT, prior_scope=SCOPE, version_list=VERSION_LIST,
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


def verified_inputs():
    pair = inputs()
    bootstrap = verify_bank(BOOT_READ, pair["bootstrap"], BOOT)
    end = reference(END_READ)
    terminal = verify_bank(end, pair["terminal"], LAST)
    need(terminal["schema"] == SCHEMA, "different independent Bank reader")
    return dict(pair, bootstrap_witness=read(BOOT_READ)["receipt"],
                bootstrap_sha256=bootstrap["raw_archive_readback"]["sha256"], terminal_read=end,
                terminal_witness=read(end)["receipt"], terminal_sha256=terminal["raw_archive_readback"]["sha256"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("check","verify"))
    mode = cli.parse_args().mode
    os.umask(0o077)
    result = inputs() if mode == "check" else save(PACKET / "VERIFIED_INPUTS.json", verified_inputs())
    print(json.dumps(result,sort_keys=True))
