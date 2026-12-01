"""Authenticate the next epoch 170 input pair before replay reaches slot 73,868,047."""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73861391_reader_build as reader
import prepare_73861391_bootstrap as prior
from closed_successor import persist
from following_prepare import git, need, read, reference, save

PRIVATE = prior.PRIVATE.with_name("epoch170-after-73868047-20261201-v1")
TERMINAL = 73_871_796
METADATA_SHA = "b09309ef544785ccbf5aba3650c0f1f13ba67b8e915c389be29dc6f9d608fb64"
VOTE_SHA = "50c7a7d1800b8d603a8e7f779b81f5ff5de95bb5fcaca7984ff1b407c85be207"


def endpoint(slot, metadata, vote):
    data, signed = read(metadata), read(vote)
    attestation = read(signed["native_decode"])
    read(signed["finalized_transaction"])
    need(signed["slot"] == slot and attestation["sigverifyStatus"] == ["pass"]
         and signed["vote_signature"], "different signed checkpoint " + str(slot))
    return dict(slot=slot, name=Path(data["name"]).name, generation=int(data["generation"]),
                length=int(data["size"]), metadata=metadata, vote=vote, storage_url=data["storage_url"],
                crc32c=data["crc32c_hash"], md5=data["md5_hash"], bank_hash=signed["bank_hash"],
                last_blockhash=signed["last_blockhash"])


def authenticate(item, credential):
    path = Path(credential["gcloud_bin"])
    need(reference(path)["sha256"] == credential["gcloud_bin_sha256"], "changed archived GCS client")
    command = ["/usr/sbin/runuser", "-u", "sol", "--", "/usr/bin/env",
               "CLOUDSDK_CONFIG=/home/sol/.config/gcloud", "CLOUDSDK_CORE_DISABLE_FILE_LOGGING=true",
               "CLOUDSDK_CORE_DISABLE_PROMPTS=1", str(path), "storage", "objects", "describe",
               item["storage_url"], "--format=json", "--account=" + credential["gcloud_account"],
               "--billing-project=" + credential["billing_project"]]
    result = subprocess.run(command, check=True, capture_output=True, timeout=50)
    need(json.loads(result.stdout) == read(item["metadata"]), "changed authenticated checkpoint metadata")
    target = PRIVATE / f"GENERATION_{item['slot']}.json"
    persist(target, Path(item["metadata"]["path"]).read_bytes())
    return reference(target)


def stage():
    own = Path(__file__).resolve()
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    need(own.read_bytes() == git(repo, "show", f"{revision}:{own.relative_to(repo)}"),
         "unpublished epoch 170 input preparation")
    bindings = reader.bindings()
    previous = read(prior.PAIR)
    bootstrap = previous["terminal"]
    boot = read(reader.SCOPE)["last"]
    need(bootstrap == endpoint(boot, bootstrap["metadata"], bootstrap["vote"]),
         "different epoch 170 bootstrap endpoint")
    parent = Path(bootstrap["metadata"]["path"]).parent
    terminal = endpoint(TERMINAL, dict(path=str(parent / f"GENERATION_{TERMINAL}.json"), sha256=METADATA_SHA),
                        dict(path=str(parent / "votes" / f"reference-{TERMINAL}.json"), sha256=VOTE_SHA))
    need((boot, bootstrap["generation"], bootstrap["length"], terminal["slot"],
          terminal["generation"], terminal["length"])
         == (73_868_047, 1_634_787_467_637_945, 2_170_067_773,
             TERMINAL, 1_634_787_497_096_150, 2_174_332_007), "different epoch 170 successor geometry")
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    need(PRIVATE.resolve(strict=True) == PRIVATE and PRIVATE.stat().st_uid == 0
         and PRIVATE.stat().st_mode & 0o077 == 0, "foreign epoch 170 source packet")
    credential = read(previous["credential_binding"])
    fresh = [authenticate(item, credential) for item in (bootstrap, terminal)]
    return save(PRIVATE / "NEXT_CHECKPOINT_INPUTS.json", dict(
        schema="horizon-170-adjacent-authenticated-source-v1",
        first=boot + 1, last=TERMINAL, positions=TERMINAL - boot,
        bootstrap=bootstrap, terminal=terminal, authenticated_generation_check=True,
        bootstrap_restored=False, fresh_metadata=fresh,
        # The retained catalog ends at the bootstrap. The later endpoint has its own signed vote.
        predecessor_catalog=previous["catalog"],
        predecessor_iid=bindings["invocation"], predecessor_actor=bindings["actor"],
        predecessor_interface=reader.SCOPE, first_protected_progress=bindings["progress"],
        predecessor_static=reference(reader.ROOT / "STATIC_GUARD_READY.json"),
        credential_binding=previous["credential_binding"]))


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the exact source receipt owner")
    os.umask(0o077)
    print(json.dumps(stage(), sort_keys=True), flush=True)
