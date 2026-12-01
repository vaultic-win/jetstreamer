"""Bind the 73,293,577 Bank and the retained native 169 output to its successor inputs."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"horizon_epoch170_checkpoint_suffix")]
from following_prepare import git, need, read, reference

PRIVATE = Path("/home/sol/.jetstreamer-private")
RT = Path("/var/lib/jetstreamer/horizon_runtime_data")
INPUT = PRIVATE/"epoch169-after-73293577-20261129-v1"
PREV = RT/"epoch169-from-73286733-20261129-v1"
ROOT = RT/"epoch169-from-73293577-20261129-v1"
OP = ROOT/"input-operator-v1"
PARENT_OP = PREV/"input-operator-v1"
PARENT_SEAL = dict(path=str(PARENT_OP/"deployment-seal-receipt.json"),sha256="928302f392d525b952d3faf7e7f9645933d9f5da0b44faaa855710f5828f335b")
PRIOR_PAIR = dict(path=str(PRIVATE/"epoch169-after-73286733-20261129-v1/CHECKPOINT_PAIR.json"),
                  sha256="c9f462fa9aa8aded638c413ac00f9fd02ef3d52524047cfc185c59062b4dc74d")
RUNNING = dict(path=str(INPUT/"RUNNING_PREDECESSOR.json"),sha256="22c50d40aea8ea5558afa9fbbd9717168361d8b1efc14f982d2bcb688cf72669")
META_SHA = "0cf616a8debd670cb1edce316c51a6bfd1eefb8ee9417ee07bac28e1131b1eca"
CLOSE_SEAL = "c92d7f7a4b60dbad7a3ed2117022ea8ea4dc02c489199fd09bf6cc2b8a5d5485"
CLOSE_SHA = "a3fec43771dbf7cc407814c448afcab08b12d27bfdcf958cb0a5f3f61c655dce"
IID = "7e4d7e539b164002a42840e5059fdfa9"
FIRST, LAST = 73_293_578, 73_300_335
SLOTS = LAST-FIRST+1
BOOT_SHA = "47b30b0560fc273914433e8be20344c4d1d38daeda50f5ee12160d339033f3dc"
NAMES_SHA = "d6be17f97ff7bb62dab3d4ddc7702f03837689c781d2c3edbe54c54b250bf9dd"
GOOD = "7ad2d189f7e94e70a38c781354912448"
BANK_FIELDS = ("slot","bank_hash","accounts_hash","last_blockhash","capitalization","transaction_count","tick_height","slot_complete")


def tree_revision():
    repo=HERE.parents[1]
    rev=git(repo,"rev-parse","HEAD").decode().strip()
    git(repo,"merge-base","--is-ancestor",rev,"origin/account-updates")
    shared=HERE.parent/"horizon_epoch170_checkpoint_suffix"
    for source in (Path(__file__).resolve(),HERE/"input169_after_73293577.py",HERE/"input169_after_73286733.py",
                   shared/"following_prepare.py",shared/"closed_successor.py"):
        need(source.read_bytes()==git(repo,"show",rev+":"+str(source.relative_to(repo))),"unpublished "+source.name)
    return rev


def json_bytes(doc):
    return (json.dumps(doc,indent=2,sort_keys=True)+"\n").encode()


def pin_bytes(path,body):
    return dict(path=str(path),sha256=sha256(body).hexdigest())


def persist(path,body,mode):
    need(path.parent.resolve(strict=True)==path.parent and os.geteuid()==0,"use the Root input owner")
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        try:
            tmp.write(body)
            tmp.flush()
            os.fchmod(tmp.fileno(),mode)
            os.fsync(tmp.fileno())
            try:
                os.link(tmp.name,path)
            except FileExistsError:
                need(path.read_bytes()==body,"retained different bytes at "+str(path))
        finally:
            os.unlink(tmp.name)
    d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(d)
    finally: os.close(d)
    m=path.lstat()
    need(stat.S_ISREG(m.st_mode) and m.st_uid==m.st_gid==0 and m.st_nlink==1
         and stat.S_IMODE(m.st_mode)==mode and path.resolve(strict=True)==path
         and reference(path)==pin_bytes(path,body),"unsafe private packet "+str(path))


def package(pin):
    body=read(pin)
    directory=Path(pin["path"]).parent
    need(body["destination"]==str(directory) and not body["remote_mutations"],"foreign package")
    for m in body["members"]:
        path=directory/m["name"]
        s=path.lstat()
        need(path.parent==directory and path.resolve(strict=True)==path and stat.S_ISREG(s.st_mode)
             and s.st_uid==s.st_gid==0 and not s.st_mode&0o222 and s.st_nlink==1 and s.st_size==m["bytes"]
             and reference(path)["sha256"]==m["sha256"],"changed member "+str(path))
    return body


def source_inputs():
    source=read(RUNNING)
    meta=read(source["metadata"])
    track=source["running_predecessor"]
    scope=read(track["scope"])
    interface=read(track["interface"])
    held,grant,lease=(read(track[k]) for k in ("held","grant","lease"))
    stream=read(source["predecessor_stream"])
    complete=read(stream["input_completion"])
    witnessed=read(source["prior_native_bank"])
    boot,terminal=(read(source[k+"_metadata"]) for k in ("bootstrap","terminal"))
    prior=read(PRIOR_PAIR)
    hashes=witnessed["raw_archive_readback"]
    need(source["metadata"]==dict(path=str(INPUT/"NEXT_CHECKPOINT_METADATA.json"),sha256=META_SHA)
         and source["first"]==meta["first"]==FIRST and source["last"]==meta["last"]==LAST
         and source["positions"]==meta["positions"]==SLOTS and not source["canonical_publication_authorized"]
         and boot==meta["bootstrap_identity"]==witnessed["source"]==stream["source"]==complete["source"]
         and terminal==meta["terminal_source"] and source["terminal_metadata"]==meta["terminal"]
         and source["prior_native_bank"]==meta["bootstrap"]==stream["witness"]==complete["receipt"]==interface["terminal"]["witness"]
         and stream["input_completion"]==meta["bootstrap_full_read"] and complete["exit"]==stream["exit"]==0
         and hashes==stream["raw_archive_readback"] and hashes["sha256"]==BOOT_SHA==meta["bootstrap_raw_sha256"]
         and hashes["bytes"]==boot["size"] and all(hashes[k]==boot[k] for k in ("crc32c_hash","md5_hash"))
         and complete["pid1"]["MESSAGE_ID"]==GOOD and complete["pid1"]["_PID"]=="1"
         and complete["pid1"]["INVOCATION_ID"]==witnessed["invocation_id"] and not witnessed["payload_stored"],
         "different generation-pinned bootstrap or native Bank read")
    bank=witnessed["bank"]
    need(interface["scope"]==track["scope"] and (scope["first_slot"],scope["last_slot"],scope["position_count"])==(73_286_734,FIRST-1,6_844)
         and scope["terminal"]["witness"]==source["prior_native_bank"] and scope["terminal"]["bank"]==interface["terminal"]["bank"]==bank
         and bank["slot"]==FIRST-1 and bank["epoch"]==169 and bank["slot_complete"] and bank["tick_height"]==bank["max_tick_height"]
         and grant["held"]==track["held"] and grant["postguard"]==track["postguard"]
         and grant["iid"]==track["invocation"]==held["producer_invocation_id"]==IID and held["producer_unit"]==scope["unit"]==lease["unit"]
         and read(held["intent"])["lease"]==track["lease"] and read(track["postguard"])["held_invocation"]==IID
         and interface["provider"]==dict(path=str(PREV/"operator-48-v1/deployment-seal-receipt.json"),sha256=CLOSE_SEAL),
         "registered producer or expected terminal Bank changed")
    first=read(track["first_protected_transactions"])
    need(first["actor"]["invocation"]==IID and first["actor"]["pid"]==held["producer_pid"] and first["grant"]==track["grant"]
         and first["held"]==track["held"] and first["scope"]==track["scope"] and first["cumulative_transactions"]>0
         and read(track["index_qualification"])["interface"]==track["interface"]
         and track["interface"]==meta["qualified_current_interface"] and track["index_qualification"]==meta["qualified_current_indexes"],
         "different first progress or qualified historical indexes")
    catalog=read(prior["catalog"])
    names=[]
    for pin,slot,generation,size in ((boot,FIRST-1,"1634787437083270",2_112_627_774),(terminal,LAST,"1634787433986566",2_117_944_272)):
        name=Path(pin["name"]).name
        need(re.fullmatch(f"snapshot-{slot}-[1-9A-HJ-NP-Za-km-z]{{32,44}}\\.tar\\.zst",name)
             and pin["name"]=="73007829/hourly/"+name and pin["bucket"]=="mainnet-beta-ledger-us-ny5"
             and pin["storage_url"]=="gs://"+pin["bucket"]+"/"+pin["name"]+"#"+generation and pin["generation"]==generation
             and pin["size"]==size and [(r["generation"],int(r["size"]),r["crc32c"],r["md5Hash"]) for r in catalog if r["name"]==pin["name"]]
             ==[(generation,size,pin["crc32c_hash"],pin["md5_hash"])], "catalog and authenticated pinned object disagree")
        names.append(name)
    names=("\n".join(names)+"\n").encode()
    need(sha256(names).hexdigest()==NAMES_SHA and witnessed["accounts_hash"]==Path(boot["name"]).name.split("-")[-1].split(".")[0],
         "different checkpoint names or accounts hash")
    return source,meta,prior,boot,terminal,names


def pid1(iid,boot):
    need(re.fullmatch("[0-9a-f]{32}",iid),"invalid invocation")
    rows=subprocess.check_output(["/usr/bin/journalctl","--quiet","--no-pager","-o","json","-n","2","_PID=1","_UID=0",
                                   "_BOOT_ID="+boot.replace("-",""),"INVOCATION_ID="+iid,"MESSAGE_ID="+GOOD],text=True,timeout=30)
    records=[json.loads(line) for line in rows.splitlines()]
    need(len(records)==1 and records[0]["INVOCATION_ID"]==iid and records[0]["_PID"]=="1"
         and records[0]["_BOOT_ID"]==boot.replace("-","") and records[0]["MESSAGE_ID"]==GOOD,"missing unique clean PID1 exit")
    return records[0]


def accepted(pair,terminal,doc,*,readback_prefix=None):
    track=pair["running_predecessor"]
    held=read(track["held"])
    scope=read(track["scope"])
    unit,boot=held["producer_unit"],held["boot_id"]
    witness=read(pair["prior_native_bank"])
    need(doc.get("private_checkpoint_matched") and doc.get("grant")==track["grant"] and doc.get("held")==track["held"]
         and not doc["complete_epoch"] and not doc["canonical_writes"] and doc["resource_credit_bytes"]==0,
         "terminal is not the matched private producer")
    captured=pid1(track["invocation"],boot)
    need(captured["UNIT"]==unit and all(captured[k]==v for k,v in doc["pid1"].items()),"different predecessor terminal journal record")
    archive=doc["archive"]
    reader=pid1(archive["reader_invocation"],boot)
    base=Path(track["scope"]["path"]).parent
    prefix = readback_prefix or base.name.replace("epoch169-from-","horizon-169-from-").split("-2026")[0]+"-readback"
    need(re.fullmatch(re.escape(prefix)+r"-[0-9]{19}\.service",reader["UNIT"]),
         "different native output readback unit")
    typed=archive["typed_manifest"]
    bank=typed["terminal"]
    independently=dict(witness["bank"],accounts_hash=witness["accounts_hash"])
    image=PRIVATE/base.name/"mutable.ext4"
    s=image.lstat()
    checkpoint=doc["terminal_bank"]
    need(image.resolve(strict=True)==image and str(image)==doc["image_path"] and stat.S_ISREG(s.st_mode)
         and s.st_nlink==1 and s.st_uid==s.st_gid==0 and not s.st_mode&0o222
         and doc["image"]==held["mounts"]["image"]==[s.st_dev,s.st_ino,s.st_size] and s.st_size==4<<30
         and 0<archive["bytes"]<=s.st_size and re.fullmatch("[0-9a-f]{64}",archive["sha256"]) and archive["sha256"]==typed["archive_sha256"]
         and re.fullmatch("[0-9a-f]{64}",archive["manifest_sha256"]) and archive["mount"]["fstype"]=="ext4"
         and "ro" in archive["mount"]["vfs-options"].split(",") and re.fullmatch(r"7:[0-9]+",archive["mount"]["maj:min"])
         and archive["kernel_backing"] in (str(image),"/"+str(image.relative_to("/home/sol"))),
         "retained read-only backing or its archive differs")
    need(typed["epoch"]==169 and typed["runtime"]["runtime_profile"]=="solana-v1.5.6"
         and typed["runtime"]["runtime_revision"]=="01e4d0a1e9917701d1a148e1043b0ccf545c27f1"
         and typed["worker_executable_sha256"]==scope["capped_worker"]["sha256"]
         and typed["output_slot_start"]==scope["first_slot"] and typed["output_slot_count"]==scope["position_count"]
         and bank["slot"]==scope["last_slot"]==pair["first"]-1 and typed["output_slot_start"]+typed["output_slot_count"]==pair["first"]
         and all(typed["bootstrap"][k]==scope["previous_bank"][k] for k in BANK_FIELDS)
         and all(bank[k]==independently[k] for k in BANK_FIELDS)
         and checkpoint["source"]==pair["prior_native_bank"]["path"] and checkpoint["journal_positions"]
         and checkpoint["checkpoint"]==[str(bank[k]).lower() if isinstance(bank[k],bool) else str(bank[k]) for k in BANK_FIELDS]
         and checkpoint["observed_writes"]==bank["write_count"] and checkpoint["observed_next_write_version"]==bank["next_write_version"]
         and bank["next_write_version"]==typed["emitted_raw_write_versions"]["end"],"terminal Bank or write cursor changed")
    return dict(schema="horizon-169-private-predecessor-custody-v1",terminal=terminal,scope=track["scope"],held=track["held"],grant=track["grant"],lease=track["lease"],
                producer_invocation=track["invocation"],producer_pid1=doc["pid1"],readback_pid1={k:reader[k] for k in ("UNIT","INVOCATION_ID","__CURSOR","MESSAGE_ID")},
                first_slot=scope["first_slot"],last_slot=bank["slot"],slot_count=typed["output_slot_count"],
                terminal_bank={k:bank[k] for k in ("accounts_hash","bank_hash","next_write_version","slot","write_count")},
                next_bootstrap_witness=pair["prior_native_bank"],output=dict(archive_bytes=archive["bytes"],archive_sha256=archive["sha256"],
                identity=doc["image"],manifest_sha256=archive["manifest_sha256"],readback_invocation=archive["reader_invocation"],retained_backing=str(image)),
                published_to_r2=False,resource_credit_bytes=0)


def packet(material,terminal):
    source,meta,prior,boot,last,names=material
    metadata=dict(schema="horizon-169-from-73293577-source-packet-v1",epoch=169,first=FIRST,last=LAST,positions=SLOTS,
                  predecessor_terminal=terminal,bootstrap_read=meta["bootstrap_full_read"],bootstrap=boot,terminal=last,
                  terminal_metadata=source["terminal_metadata"],source_discovery=source["metadata"],
                  payload_transfer_started=False,canonical_publication_authorized=False)
    base={k:source[k] for k in ("first","last","positions","bootstrap_metadata","terminal_metadata","running_predecessor","predecessor_stream","prior_native_bank")}
    pair=dict(base,schema="horizon-169-hourly-input-pair-v1",bootstrap=boot,terminal=last,catalog=prior["catalog"],
              credential_binding=prior["credential_binding"],source_metadata=pin_bytes(INPUT/"CHECKPOINT_PAIR_METADATA.json",json_bytes(metadata)))
    return metadata,pair,names


def close():
    material=source_inputs()
    track=material[0]["running_predecessor"]
    provider=read(track["interface"])["provider"]
    package(provider)
    entry=Path(provider["path"]).with_name("close.py")
    need(reference(entry)["sha256"]==CLOSE_SHA,"different predecessor close entry")
    # The installed operator verifies the exact inactive PID, guard, Bank journal
    # and read-only archive. It owns the campaign lock through its retained readback.
    result=subprocess.check_output(["/usr/bin/python3","-IB",str(entry),"close"],text=True,timeout=1000)
    terminal=json.loads(result)
    need(terminal["path"]==str(PREV/"split-v1/TERMINAL.json"),"foreign terminal closure")
    metadata,pair,names=packet(material,terminal)
    pbody=json_bytes(pair)
    custody=accepted(pair,terminal,read(terminal))
    custody["checkpoint_pair"]=pin_bytes(INPUT/"CHECKPOINT_PAIR.json",pbody)
    for path,body,mode in ((INPUT/"CHECKPOINT_PAIR_METADATA.json",json_bytes(metadata),0o400),(INPUT/"checkpoints.txt",names,0o444),
                           (INPUT/"CHECKPOINT_PAIR.json",pbody,0o444),(INPUT/"PREDECESSOR_CUSTODY.json",json_bytes(custody),0o400)):
        persist(path,body,mode)
    return dict(predecessor=terminal,pair=custody["checkpoint_pair"],custody=reference(INPUT/"PREDECESSOR_CUSTODY.json"),
                names=reference(INPUT/"checkpoints.txt"))
