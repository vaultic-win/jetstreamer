"""Derive the epoch 147 successor profile from its accepted prefix and restored snapshot."""

from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import successor_inputs as inputs
from following_prepare import need, read, reference


BOOTSTRAP = inputs.pin(inputs.BASE / "BOOTSTRAP_ACCEPTED.json",
                       "70f6eb81a3b2b55c2b5ebd26ff374a10b0842eccbc709f649d045f15112ea85a")
CHECKPOINTS = inputs.pin(inputs.BASE / "qualification-checkpoints.txt",
                         "8c6f1e5a8e606edd029994be618c1702ec4180f87f9c8dae2ce86b238904bba0")
PREFIX = inputs.BASE / "PREFIX_ACCEPTED.json"


def projection(path):
    info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
         and info.st_nlink == 1, "indirect replay input")
    return dict(source=str(path), identity=[info.st_dev, info.st_ino, info.st_size])


def render(prior, source, snapshot, checkpoints):
    alias = inputs.ALIAS
    former_root = prior["root"]
    new_root = str(inputs.RUN)
    argv = [arg.replace(former_root + "/", new_root + "/") for arg in prior["argv"]]
    old_checkpoint = f"--qualification-end-slot={inputs.BOOT}"
    old_snapshot, = (arg for arg in argv if arg.startswith("--snapshot-archive="))
    old_snapshot_path = old_snapshot.split("=", 1)[1]
    new_snapshot_path = str(alias / Path(snapshot["source"]).name)
    checkpoint_path = str(alias / "canonical-hashes.txt")
    need(argv[0] == str(alias / "jetstreamer-node") and argv[1] == str(source["epoch"])
         and argv.count(old_checkpoint) == argv.count(f"--epoch-hashes={checkpoint_path}") == 1
         and prior["first"] < prior["last"] == inputs.BOOT
         and prior["unit"] == inputs.UNIT and prior["archive_publication_authorized"] is False,
         "different predecessor command or interval")
    argv[argv.index(old_checkpoint)] = f"--qualification-end-slot={source['terminal']}"
    argv[argv.index(old_snapshot)] = f"--snapshot-archive={new_snapshot_path}"
    mounts = dict(prior["mounts"])
    need(new_snapshot_path not in mounts and old_snapshot_path in mounts and checkpoint_path in mounts,
         "different predecessor snapshot projection")
    del mounts[old_snapshot_path]
    mounts.update({new_snapshot_path: snapshot, checkpoint_path: checkpoints})
    child_environment = {key: value.replace(former_root, new_root)
                         for key, value in prior["child_environment"].items()}
    return dict(prior, unit=inputs.NEXT_UNIT, root=new_root, first=source["start"], last=source["terminal"],
                argv=argv, mounts=mounts, child_environment=child_environment)


def profile():
    source_ref = reference(inputs.BASE / "SOURCE.json")
    source = read(source_ref)
    bootstrap = read(BOOTSTRAP)
    info = PREFIX.lstat()
    need((info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, 0, 0o400),
         "independent prefix receipt is mutable or has a foreign owner")
    prefix_ref = inputs.exact_file(PREFIX)
    prefix = read(prefix_ref)
    terminal = read(prefix["terminal"])["terminal"]
    report = read(prefix["verification_report"])
    need(prefix["schema"] == "horizon-147-first-hourly-independent-prefix-acceptance-v1"
         and prefix["epoch"] == source["epoch"] == 147
         and prefix["terminal_slot"] == inputs.BOOT
         and prefix["producer_invocation_id"] == source["predecessor_invocation"] == inputs.PREDECESSOR
         and terminal["source"] == source and prefix["archive"] == terminal["archive"]
         and report["archive_sha256"] == prefix["archive"]["sha256"]
         and report["validation"] == "pass" and prefix["reader_drained"]
         and not prefix["replay_launch_authorized"] and not prefix["publication_authorized"],
         "different independent prefix acceptance")
    restored = read(bootstrap["restore"])
    metadata = read(source["bootstrap_source"])
    path = inputs.PACKET / "intake" / Path(metadata["name"]).name
    snapshot = projection(path)
    info = path.stat()
    saved = bootstrap["file"]
    need(source["start"] == inputs.BOOT + 1 and source["terminal"] == inputs.LAST
         and source["next_unit"] == inputs.NEXT_UNIT and source["previous_profile"] == inputs.PROFILE
         and bootstrap["source"] == source_ref
         and bootstrap["predecessor_invocation"] == inputs.PREDECESSOR
         and restored["destination"] == str(path) and restored["file"] == saved
         and [saved[k] for k in ("device", "inode", "size")] == snapshot["identity"]
         and info.st_mtime_ns == saved["mtime_ns"] and metadata["size"] == saved["size"]
         and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (1001, 1003, 0o600)
         and inputs.exact_file(path)["sha256"] == saved["sha256"]
         and metadata["storage_url"] == restored["versioned_uri"]
         and bootstrap["replay_launch_authorized"] is False,
         "different accepted snapshot or successor scope")
    hashes = Path(CHECKPOINTS["path"])
    need(inputs.exact_file(hashes) == CHECKPOINTS
         and sha256(source["native_hashes"].encode()).hexdigest() == CHECKPOINTS["sha256"],
         "different epoch checkpoint file")
    prior = read(inputs.PROFILE)
    for path, row in prior["mounts"].items():
        if not path.startswith(str(inputs.ALIAS / "snapshot-")) and path != str(inputs.ALIAS / "canonical-hashes.txt"):
            need(projection(Path(row["source"])) == row, "changed predecessor replay input " + path)
    return dict(profile=render(prior, source, snapshot, projection(hashes)), source=source_ref,
                predecessor_prefix=prefix_ref, bootstrap=BOOTSTRAP, checkpoints=CHECKPOINTS,
                replay_launch_authorized=False, publication_authorized=False)


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the exact replay evidence owner")
    print(json.dumps(profile(), sort_keys=True))
