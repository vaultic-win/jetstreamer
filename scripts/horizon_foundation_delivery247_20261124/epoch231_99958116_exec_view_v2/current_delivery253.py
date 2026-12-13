"""Report an admitted E253 delivery. This adapter never starts an uploader or issues a write."""
import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
import re
import stat
import time

if not __debug__:
    raise RuntimeError("Reporting requires assertions")

V=Path("/var/lib/jetstreamer")
STATE=V/"horizon253-current-reader-delivery-v1"
DEST=V/"horizon253-current-reader-preparation-v1"
ORIGIN=V/"horizon253-independent-boundary-evidence.ii5i4h98"
SCRATCH=V/"horizon253-reader-scratch-dec12-v1"
OUTPUT="/home/ubuntu/.jetstreamer-private/qualification-253-singleton-v1/output"
IMAGE=V/"horizon296-publication-linked-build-v3/output/jetstreamer-r2"
BIN=V/"horizon296-current-reader-build-v1/output"
FULL=BIN/"verify_archive"
PLUGIN=BIN/"horizon_pipeline"
UNIT="horizon-upload-253-current-reader-v1.service"
EXCLUDED="horizon-upload-256-current-reader-v1.service"
KEY="epoch-253.epoch-status.json"
PAIR_KEY="epoch-253.jet"
BINDING="delivery253"
CONTROLS="upload_controls253"
READER="0b621998bc359a3c3264c3e321c7efafd0741675"
PUBLIC="https://pub-e7795f13d2d04a5f829e49e8f3ef3011.r2.dev/"
PARENT="AzMoYyCmSpgquKfRx1LtGAhSFuMJ4djCUuRiWbCtig2B"
END="CeXVjuP338HRDSUnhhTT1NEhatJaQ8LdFxA5ALoK95CL"
END_BYTES=[173,13,135,10,250,30,197,128,93,45,137,22,230,51,70,78,216,60,157,230,140,206,139,209,169,35,98,40,105,119,69,129]


def digest(s,n=64):
    assert isinstance(s,str) and re.fullmatch("[0-9a-f]{%d}"%n,s) and int(s,16)
    return s


def pin(p,h):
    return {"path":str(p),"sha256":digest(h)}


def path(row,p):
    assert row==pin(p,row["sha256"])
    return Path(row["path"])


def count(n,minimum=0):
    assert type(n) is int and minimum<=n<2**64
    return n


PLAN=pin(DEST/"epoch-253-plan.json","47d75c9a4178b0b606f317d8efd7682d54fc1bbfd48a04e8d1b240935d402dca")
PREP=pin(DEST/"preparation.json","6b63f4c2522a306acfd54308f99fb9baed66d7b4d9ee5be5fefc6b8065cd3eb3")
EDGE=pin(DEST/"epoch-253.json","954c4257cf1f707bf01f08c58d6858701a8d6fff2ee2ecb0bfdd3d8dabde75f4")
SEAL=pin(DEST/"deployment-seal-receipt.json","fe5cf0ecb055b84ff01fe7c64a3efd965af07befc6acf97f7597323410425449")
BOUNDARY=pin(ORIGIN/"boundary.json","4d9b7cf13102051373e4460847c61388b14c5a77f66cca4da35dac8014880ed4")
ANCHOR=pin(ORIGIN/"epoch-253.json","a30e352f9fe1f74cbea12455e81378cfd7a2a2239f56cc5d3a474fa3bcd8d4d5")
UPLOADER=pin(IMAGE,"b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254")
UPLOAD_BUILD=pin(IMAGE.parent/"build.json","d354ab162a1527545b5f3f5a81e8b68b2a11d625c46e1226708d493224c9f9ed")
FULL_REF=pin(FULL,"123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a")
PLUGIN_REF=pin(PLUGIN,"fc323fb87f4e11e613140961a29539f29c9512199fb252dfb9035b3a66668bc0")
FIT=pin(V/"horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py",
        "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8")
PROJECT=pin(V/"horizon229-98989414-controls-fifth-v995-dec12-v2-native/account_controller.py",
            "2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994")
INSTALL_SHA="977477e2c4022ff4a2b7844d8ee2ef708b719ec173a48307d066f25b72702422"
ARGV=[str(IMAGE),"sync",OUTPUT,"--epochs","253-253","--current-reader-plan",PLAN["path"],
      "--current-reader-plan-sha256",PLAN["sha256"],"--receipt-directory",str(STATE/"receipts"),"--concurrency","1"]
FULL_ARGS=[str(FULL),OUTPUT+"/"+PAIR_KEY,"--full","--threads","4","--anchor","109295999",PARENT,
           "--expected-terminal","109727999",END]


def activate(options,args):
    assert not args.completed253 or args.pipeline253
    assert bool(args.deleted253)==bool(args.completed253), 'pass verified E253 completion and deletion together'
    if args.pipeline253:
        assert args.installed253==INSTALL_SHA and args.joint
        refs=dict(claim=pin(STATE/"pipeline-claim.json",args.pipeline253))
        if args.completed253:refs["completion"]=pin(STATE/"completion.json",args.completed253)
        if args.deleted253:refs["deletion"]=pin(*args.deleted253)
        options[BINDING]=refs


def merge(base,overrides,result):
    if BINDING in base:
        assert BINDING in overrides
        assert all(overrides[BINDING][k]==v for k,v in base[BINDING].items())
        assert base["joint_control"] and "joint_control" in overrides
        for key in ("native_acceptance","fleet_acceptance"):
            assert base[key]==overrides[key]
    if BINDING in overrides:
        assert {"joint_control","failure256","delivery256"}<=overrides.keys()
        packet=overrides[BINDING]
        assert set(packet) in ({"claim"},{"claim","completion","deletion"})
        for key,n in (("claim","pipeline-claim.json"),("completion","completion.json")):
            if key in packet:path(packet[key],STATE/n)
        result[BINDING]=dict(packet)


def reader_plan(post,bound):
    prep=bound(PREP)
    assert prep["schema"]=="foundation-epoch253-current-reader-preparation-v1"
    assert prep["producer_registration"]==post.REG and prep["reader_plan"]==PLAN
    assert prep["original_boundary"]==BOUNDARY and prep["independent_boundary"]==EDGE
    assert prep["uploader_qualification"]==UPLOAD_BUILD and prep["publication_authorized"] is False
    assert prep["fresh_fleet_admission_pending"] is True and prep["archive_bound"] is False
    plan=bound(PLAN)
    assert plan["epoch_expectations"]=={"253":EDGE} and plan["scratch_directory"]==str(SCRATCH)
    assert plan["reader_commit"]==READER and plan["full_verifier"]==FULL_REF and plan["pipeline"]==PLUGIN_REF
    assert plan["threads"]==4 and plan["maximum_archive_bytes"]==256<<30
    seal=bound(SEAL)
    assert seal["destination"]==str(DEST) and seal["publication_authorized"] is False
    assert seal["sealer_sha256"]==post.SEALER
    members={row["name"]:row["sha256"] for row in seal["members"]}
    assert len(members)==len(seal["members"])==17
    for item in [PLAN,PREP,EDGE,prep["portability"],prep["finalized_edges"]]:
        p=Path(item["path"])
        assert p.parent==DEST and item==pin(p,members[p.name])
    source=bound(BOUNDARY)
    assert source["expectation"]==ANCHOR and source["epoch"]==253
    assert source["full_verification_completed"] is source["publication_authorized"] is False
    assert (source["first_block"],source["expected_blocks"],source["expected_skips"],
            source["positions"],source["terminal_block"])==(109296008,396343,35657,432000,109727999)
    origin=bound(ANCHOR)
    edge=bound(EDGE)
    assert edge["epoch"]==253 and edge["parent_slot"]==109295999 and edge["terminal_slot"]==109727999
    assert edge["parent_blockhash"]==PARENT and edge["terminal_blockhash"]==END
    for key in edge.keys()|origin.keys():
        if key!="independent_evidence":assert edge[key]==origin[key]
    assert len(edge["independent_evidence"])==len(origin["independent_evidence"])==12
    paths=set()
    for prior,current in zip(origin["independent_evidence"],edge["independent_evidence"]):
        name=Path(prior["path"]).name
        assert prior==pin(ORIGIN/name,members[name]) and current==pin(DEST/name,members[name])
        paths.add(name)
    assert len(paths)==12
    return [PREP,PLAN,EDGE,SEAL,BOUNDARY,ANCHOR]


def target_row(row):
    assert row["epoch"]==253
    state=row["state"]
    assert state in ("missing","archive-only","ready-pair")
    if state=="missing":
        assert row["native_composite_sha256"] is False
        assert all(row[k] is None for k in ("archive_etag","archive_length","archive_metadata_sha256","sidecar_sha256"))
    return state


def booking(post,a,launch,bound,probe_price):
    assert a["unit"]==UNIT and a["epoch"]==253
    assert a["schema"]=="foundation-epoch253-delivery-admission-v1"
    assert a["ordinary_sync_admitted"] is True and a["retirement_authorized"] is False
    assert count(a["archive_copy_bytes"])==0 and a["reader_plan"]==PLAN
    assert a["argv"]==launch["argv"]==ARGV
    assert (a["cpus"],a["memory"],a["evidence"],a["runtime"])==("48-51",32<<30,1<<30,86400)
    roster_path=Path(a["census"]["path"])
    assert roster_path.is_relative_to(V) and roster_path.name=="roster.json"
    path(a["census"],roster_path)
    path(a["inventory"],roster_path.with_name("inventory.json"))
    inventory=bound(a["inventory"])
    assert inventory["schema"]=="jetstreamer-horizon-r2-inventory-v1"
    assert (inventory["first_epoch"],inventory["last_epoch"],inventory["requested_epochs"],
            inventory["anomalies"],inventory["missing"],inventory["ready_pairs"],inventory["archive_only"])==(253,253,1,0,1,0,0)
    r,=inventory["entries"]
    assert target_row(r)=="missing"
    census=bound(a["census"])
    assert census["schema"]=="foundation-active-capacity-census-v1"
    assert census["admission_issued"] is census["publication_authorized"] is False
    assert census["capacity"]["fits"] is True and census["capacity"]["protected_226_suffix_state"]=="verified-closed"
    when=count(census["recorded_unix_seconds"],1)
    assert when<=count(a["inventory_seconds"])<=count(launch["started_seconds"])
    assert a["inventory_seconds"]-when<=89
    owners=set(census["owners"])
    guards={g["unit"] for g in census["periodic_guards"].values()}
    controllers=census["checkpoint_227_controllers"]
    projection=a["initial_fit"]["controller"]
    assert a["final_fit"]["controller"]==projection
    if controllers:
        controller,=controllers
        assert controller["Id"] not in owners and projection is not None
        owners.add(controller["Id"])
    else:
        assert projection is None
    assert owners.isdisjoint({post.UNIT,UNIT,EXCLUDED}) and post.GUARD not in guards
    for item in (a["initial_fit"],a["final_fit"],probe_price):
        assert item["controller"]==projection
        assert item["fitter"]==FIT and item["projector"]==PROJECT
        fit=item["fit"]
        assert fit["cpus"]==[48,49,50,51] and fit["siblings"]==[112,113,114,115]
        assert fit["owners"]==sorted(owners) and fit["guards"]==sorted(guards)
        assert fit["ram_bytes"]==32<<30 and fit["persistent_bytes"]==1<<30
        count(fit["held_and_auxiliary_ram_bytes"])
        for key in ("disk","hard_ram","available_ram"):count(fit["margins"][key])


def check_command(command,dispatcher,admission_sha):
    binary=dispatcher["path"]
    assert command.startswith("{ path="+binary+" ; argv[]="+binary+" --delivery253-exec "+admission_sha+" ; ")
    assert command.count("argv[]=")==1 and command.endswith(" }")
    assert command.count("{")==command.count("}")==1 and "\n" not in command
    # Never serialize or display a manager parameter other than the owned command.
    assert all(k not in command for k in ("Environment","HORIZON_","AWS_"))


def claim_owner(claim,launch,admission,controller):
    assert set(claim)=={"epoch","phase","unit","invocation_id","expected_exec_start","evidence"}
    assert claim["epoch"]==253 and claim["phase"]=="upload-readback" and claim["unit"]==UNIT
    iid=digest(claim["invocation_id"],32)
    assert launch["schema"]=="foundation-epoch253-delivery-launch-v1"
    assert launch["admission"]==admission
    count(launch["process_start_ticks"],1)
    count(launch["started_seconds"],1)
    owner=launch["owner"]
    expected=dict(Id=UNIT,InvocationID=iid,NRestarts="0",LoadState="loaded",ActiveState="active",
        SubState="running",Result="success",ControlGroup="/system.slice/"+UNIT,AllowedCPUs="48-51",
        Job="",Restart="no",Delegate="no",KillMode="control-group",MemoryMax=str(32<<30),MemorySwapMax="0",RuntimeMaxUSec="1d",ExecStart=claim["expected_exec_start"])
    assert {k:owner[k] for k in expected}==expected
    assert re.fullmatch("[1-9][0-9]*",owner["MainPID"]) and int(owner["MainPID"])>1
    assert not {"Environment","EnvironmentFiles"}&set(owner)
    check_command(claim["expected_exec_start"],controller,admission["sha256"])


def verify_completion(post,packet,launch,claim,a,bound):
    done=bound(packet["completion"])
    assert done["schema"]=="foundation-epoch253-delivery-completion-v1"
    assert done["epoch"]==253 and done["launch"]==claim["evidence"][1]
    assert done["invocation_id"]==claim["invocation_id"] and done["physically_drained"] is True
    assert done["pid1_success"].startswith("s=") and f";b={post.BOOT};" in done["pid1_success"]
    assert done["local_retirement_authorized"] is done["publication_authorized"] is False
    rb=done["readback"]
    assert rb["whole_sha256_readback"] is True and rb["full_epoch_positions"]==432000
    assert rb["archive_sha256"]==a["archive"]["sha256"]
    assert rb["archive_length"]==a["archive"]["identity"]["length"]
    assert rb["reader_commit"]==READER and rb["archive_etag"]
    digest(rb["branch_before_sidecar"],40)
    assert count(rb["verified_seconds"])>=launch["started_seconds"]
    path(rb["receipt"],STATE/"receipts"/"epoch-253.r2.json")
    parent=Path(rb["playback"]["path"]).parent
    assert parent.parent==SCRATCH and re.fullmatch(r"epoch-253-"+launch["owner"]["MainPID"]+r"-[0-9]+",parent.name)
    for key,filename in (("playback","remote-playback-acceptance.json"),("local","local-acceptance.json"),
                         ("inventory","public-archive-inventory.json")):
        path(rb[key],parent/filename)
    # The credential-bearing caller delegates receipt interpretation to the Rust collector.
    return done


def verify_deletion(item,rb,bound):
    p=Path(item["path"])
    assert p.is_relative_to("/home/ubuntu/.jetstreamer-private")
    assert p.name=="epoch-253.fallback-ready-status-deletion.json"
    d=bound(item)
    assert d["schema"]=="jetstreamer-r2-fallback-ready-status-deletion-v1"
    witness=d["binding"]
    assert witness["schema"]=="jetstreamer-r2-fallback-ready-status-delete-intent-v1"
    assert witness["epoch"]==witness["status"]["epoch"]==253 and witness["key"]==KEY
    path(d["intent"],p.with_name("epoch-253.fallback-ready-status-delete-intent.json"))
    assert bound(d["intent"])==witness
    sent=d["conditional_delete_request_sent_in_this_invocation"]
    recovered=d["recovered_absence_from_matching_durable_intent"]
    assert type(sent) is type(recovered) is bool and sent!=recovered
    for key in ("fallback_completion","raw_status","operator_intent","operator_before","plan"):
        ref=witness[key]
        assert Path(ref["path"]).is_absolute()
        digest(ref["sha256"])
    assert re.fullmatch("[a-f0-9]{32}",witness["object_etag"])
    assert witness["bucket"]=="solana-archive-with-accounts-data"
    assert witness["archive_receipt"]==rb["receipt"] and witness["archive_sha256"]==rb["archive_sha256"]
    assert witness["archive_etag"]==rb["archive_etag"] and witness["status"]["jet_size_bytes"]==rb["archive_length"]
    for key in ("authenticated_ready_pair_before","authenticated_ready_pair_after","authenticated_status_absent_after"):
        assert d[key] is True
    assert d["verified_unix_seconds"]>=rb["verified_seconds"]
    return d["intent"]


def checked(post,config,bound):
    packet=config.get(BINDING)
    if packet is None:
        return
    assert set(packet) in ({"claim"},{"claim","completion","deletion"})
    path(packet["claim"],STATE/"pipeline-claim.json")
    claim=bound(packet["claim"])
    admission_ref,launch_ref=claim["evidence"]
    path(admission_ref,STATE/"admission.json")
    path(launch_ref,STATE/"launch.json")
    a,launch=bound(admission_ref),bound(launch_ref)
    assert config[post.BINDING]==pin(post.INSTALL,INSTALL_SHA)
    assert config["failure256"]["sha256"]=="536e9b6ead40e89c58bd985a2c4b9df94455b751d0caf3f6e7f8c1e533b5f969"
    assert config["delivery256"]=={"claim":pin(V/"horizon256-current-reader-delivery-v1"/"pipeline-claim.json",
        "711b96fe7998b9be70618f8256fed5705e40f268142c0422994fd4f7286d1908")}
    q=a["qualification"]
    x=config["joint_review"][CONTROLS]
    assert x["private"]==q["build_revision"] and q["overlay"]=="tools/singleton211-launch/src/native262/foundation_roster_delivery253.rs"
    assert q["overlay_sha256"]=="ada0ecb93416982c02cf942e5f3ec1697c8539b24375992121af0c9898f3c478"
    digest(q["published_head"],40)
    assert q["publication_authorized"] is False and q["uploader"]==UPLOADER and q["uploader_build"]==UPLOAD_BUILD
    assert q["preparation"]==PREP and q["reader_plan"]==PLAN
    assert q["release"]==x["release"] and q["dispatcher"]==bound(x["release"])["roster"]
    for key in ("native","fleet"):
        assert q[key]==config[key+"_acceptance"]==x["builds"][key]
    claim_owner(claim,launch,admission_ref,q["dispatcher"])
    added,probe_price=preflight(post,a,launch,bound)
    booking(post,a,launch,bound,probe_price)
    path(a["handoff"],post.CLOSED)
    close=bound(a["handoff"])
    t=close["terminal"]
    post.committed(close,t["journal_evidence"])
    assert t["terminal_bank"]["slot"]==109727999 and t["terminal_bank"]["last_blockhash"]==END_BYTES
    assert count(t["journal_evidence"]["terminal_realtime_us"])<=(launch["started_seconds"]+1)*10**6
    assert t["archive"]==a["archive"] and t["sidecar"]==a["sidecar"]
    assert 0<t["archive"]["identity"]["length"]<=256<<30
    proofs=[packet["claim"],admission_ref,launch_ref,a["handoff"],a["census"],a["inventory"],q["release"],
            q["native"],q["fleet"],x["registry"],x["prepared"],*x["drains"].values(),*x["seals"].values(),
            *reader_plan(post,bound),*added]
    done=None
    if "completion" in packet:
        path(packet["completion"],STATE/"completion.json")
        done=verify_completion(post,packet,launch,claim,a,bound)
        proofs.append(packet["completion"])
    if "deletion" in packet:
        proofs.extend([verify_deletion(packet["deletion"],done["readback"],bound),packet["deletion"]])
    return dict(claim=claim,launch=launch,admission=a,proofs=proofs,completion=done,
                published=bool(done and "deletion" in packet))


def ensure_selected(post,config,bound):
    docs=checked(post,config,bound)
    assert (docs is not None)==post.exists(STATE/"pipeline-claim.json"),"repeat the exact E253 pipeline claim"
    assert bool(docs and docs["completion"])==post.exists(STATE/"completion.json"),"supply the E253 delivery completion"
    return docs


def verify_handoff(post,phase,docs):
    assert phase is not None
    receipt,row=phase
    assert row["completion"]==docs["admission"]["handoff"] and row["guard_drain_confirmed"] is True
    assert row["phase"]=="local-committed" and row["invocation_id"]==post.IID
    assert row["replay_active"] is row["reader_verified"] is row["new_admission_authorized"] is False
    assert row["registration"]==post.REG and row["guard_token"]==post.TOKEN
    assert row["collector"][0]==pin(post.INSTALL,INSTALL_SHA)
    return [receipt,post.REG,post.TOKEN,*row["collector"],*docs["proofs"]]


def claim_plan(post,plan,docs,apply):
    claim=docs["claim"]
    assert all(r["epoch"]!=253 and r.get("unit")!=UNIT for r in plan["diagnostics"])
    rows=plan["pipeline_claims"]
    assert any(r["epoch"]==256 and r["unit"]==EXCLUDED for r in rows)
    matches=[r for r in rows if r["epoch"]==253 or r["unit"]==UNIT]
    if apply and not matches:
        assert plan.get("admission_transition_guard") is None
        rows.append(claim)
    assert [r for r in rows if r["epoch"]==253 or r["unit"]==UNIT]==[claim]
    assert post.UNIT in plan["tracked_units"]
    for unit in (UNIT,post.GUARD):
        if apply and unit not in plan["tracked_units"]:plan["tracked_units"].append(unit)
        assert plan["tracked_units"].count(unit)==1


def gate(post,phase,plan,docs,*,apply):
    if not docs:
        return post.gate(phase,plan,apply=apply)
    proofs=verify_handoff(post,phase,docs)
    claim_plan(post,plan,docs,apply)
    g=plan["gates"]["253"]
    action=("Preserve the verified remote pair and authenticate the canonical status lifecycle."
            if docs["completion"] else
            "Check the admitted uploader and its reader. Require full PoH, local and public playback, whole-object readback and a verified drain.")
    if apply:
        g.update(state="post-replay-pipeline",next_action=action)
        for p in proofs:
            if p not in g["evidence"]:g["evidence"].append(p)
    assert g["state"]=="post-replay-pipeline" and g["next_action"]==action
    assert all(p in g["evidence"] for p in proofs)


def inventory(post,record,docs):
    if not docs:
        return post.inventory(record)
    assert (record["first_epoch"],record["last_epoch"],record["requested_epochs"],record["anomalies"])==(201,300,100,0)
    assert sorted(r["epoch"] for r in record["entries"])==list(range(201,301))
    row,=[r for r in record["entries"] if r["epoch"]==253]
    state=target_row(row)
    archive=docs["admission"]["archive"]
    assert bool(docs["completion"])==(state=="ready-pair"),"E253 ready pair needs verified Rust completion"
    if state!="missing":
        assert row["archive_length"]==archive["identity"]["length"] and row["archive_etag"]
        assert row["archive_metadata_sha256"] in (None,archive["sha256"])
    if state=="archive-only":
        assert row["sidecar_sha256"] is None
    if state=="ready-pair":
        rb=docs["completion"]["readback"]
        assert row["archive_length"]==rb["archive_length"] and row["archive_etag"]==rb["archive_etag"]
        assert row["sidecar_sha256"]==rb["archive_sha256"]==archive["sha256"]
    return row


def inactive(owner,unit,expected=None):
    assert owner["Id"]==unit and owner["ActiveState"] in ("inactive","failed")
    assert owner["LoadState"] in ("loaded","not-found")
    assert owner["MainPID"]=="0" and not owner["ControlGroup"]
    if expected is not None:assert owner.get("InvocationID","") in ("",expected)
    if owner["LoadState"]=="not-found":assert owner["ActiveState"]=="inactive" and owner["SubState"]=="dead"


def reconcile(post,phase,plan,result,docs):
    if not docs:
        return post.reconcile(phase,plan,result)
    gate(post,phase,plan,docs,apply=False)
    inventory(post,result["inventory"],docs)
    rows=result["unit_census"]
    inactive(rows[post.UNIT],post.UNIT,post.IID)
    assert rows[post.UNIT]["ActiveState"]=="inactive" and rows[post.UNIT]["SubState"]=="dead"
    inactive(rows[post.GUARD],post.GUARD)
    inactive(rows[EXCLUDED],EXCLUDED,"aa101df9e40c4467a671fe4e113de5f6")
    assert not any(r["epoch"]==256 for r in result["active"])
    claim=docs["claim"]
    owner=docs["launch"]["owner"]
    r,=[x for x in result["pipelines"] if x["epoch"]==253 or x["unit"]["Id"]==UNIT]
    assert r["epoch"]==253 and r["phase"]=="upload-readback" and type(r["live"]) is bool
    assert r["ordinary_replay_claim"] is r["grants_launch_or_publication_authority"] is r["current_sidecar_eta_valid"] is False
    assert not r.get("private_qualification_only") and r["sampled_at_utc"]==result["sampled_at_utc"]
    sample=datetime.fromisoformat(r["sampled_at_utc"])
    assert docs["launch"]["started_seconds"] <= sample.timestamp()
    assert r["expected_invocation_id"]==claim["invocation_id"] and r["evidence"]==claim["evidence"]
    assert r["unit"]==rows[UNIT]
    assert [row for row in result["active"] if row["epoch"]==253]==([r] if r["live"] else [])
    if r["live"]:
        assert not docs["completion"]
        for k in ("Id","InvocationID","MainPID","ControlGroup","LoadState","ActiveState","SubState","Result","NRestarts"):
            assert r["unit"][k]==owner[k]
        check_command(r["unit"]["ExecStart"],docs["admission"]["qualification"]["dispatcher"],claim["evidence"][0]["sha256"])
    else:
        inactive(r["unit"],UNIT,claim["invocation_id"])
    if docs["completion"]:
        assert r["unit"]["ActiveState"]=="inactive"
        assert docs["completion"]["readback"]["verified_seconds"]<=sample.timestamp()
    return r


def reader_kind(argv,parent):
    if argv==FULL_ARGS:return "Local PoH verification"
    if len(argv) not in (8,10) or argv[0]!=str(PLUGIN):return None
    dir=Path(argv[7]).parent
    if dir.parent!=SCRATCH or not re.fullmatch("epoch-253-"+str(int(parent))+"-[0-9]+",dir.name):
        return None
    for key,source,label in (("local",OUTPUT,"Local archive playback"),("remote",PUBLIC,"Public playback")):
        exact=[str(PLUGIN),"253",source,"--verify-only","--threads","4","--verification-report",str(dir/(key+"-plugin.json"))]
        if key=="remote":exact+=["--archive-inventory",str(dir/"public-archive-inventory.json")]
        if argv==exact:return label


def reader(mod,owner):
    group=Path("/sys/fs/cgroup")/owner["ControlGroup"].lstrip("/")
    found=[]
    for pid in (group/"cgroup.procs").read_text().split():
        p=Path("/proc")/pid
        try:
            born=mod["proc_ticks"](p)[0]
            target=os.readlink(p/"exe")
            if target not in (str(FULL),str(PLUGIN)):continue
            argv=(p/"cmdline").read_bytes().rstrip(b"\0").decode().split("\0")
            step=reader_kind(argv,owner["MainPID"])
            assert step and argv[0]==target and (p/"exe").samefile(target)
            assert (p/"stat").read_text().rsplit(")",1)[1].split()[1]==owner["MainPID"]
            assert (p/"cgroup").read_text().strip()=="0::"+owner["ControlGroup"]
            assert mod["proc_ticks"](p)[0]==born
            found.append(dict(pid=int(pid),start_ticks=born,stage=step,argv=argv))
        except (FileNotFoundError,ProcessLookupError):
            continue
    assert len(found)<=1
    return found[0] if found else None


def counter_pair(counters,child):
    a,b=counters.get("first_counter"),counters.get("last_counter")
    if not a or not b:return 0
    for key in ("pid","start_ticks","stage"):
        if a[key]!=child[key] or b[key]!=child[key]:return 0
    if not 0<b["monotonic"]-a["monotonic"]<=10:return 0
    return max(0,count(b["cpu_ticks"])-count(a["cpu_ticks"]))


STEPS={
    "Local archive verification":("verification","local_archive_sha256"),
    "Local PoH verification":("verification","independent_full_poh"),
    "Local archive playback":("verification","local_current_plugin"),
    "R2 upload":("upload","upload"),
    "R2 readback":("readback","authenticated_readback"),
    "Public playback":("verification","public_playback"),
    "Retained archive revalidation":("verification","sidecar_commit"),
}


def remaining(duration,age):
    # After the nominal completion, make a fresh estimate without claiming
    # elapsed time as measured coverage or resetting the entire phase.
    if age>=duration:return max(60,duration//4)
    return max(60,duration-age)


def project(child,counters,size,remote,started,stamp,stages,elapsed=None):
    assert remote in ("archive-only","missing") and count(size,1)<=256<<30
    if child:
        work=child["stage"]
        assert work in ("Local PoH verification","Local archive playback","Public playback")
        if work=="Public playback":assert remote=="archive-only"
        else:assert remote=="missing"
    elif remote=="archive-only":
        work="R2 readback"
    else:
        work="Verification"
    phase,key=STEPS[work if child or remote=="archive-only" else "Local archive verification"]
    keys=[k for _,k in STEPS.values()]
    budget={k:stages[k] for k in keys[keys.index(key):]}
    assert started<=stamp
    lane=dict(epoch=253,slot=109727999,work=work,state="Stalled",executing_replay=False,
        started_at=started.isoformat(),phase_observed_at=stamp.isoformat(),
        epoch_progress=dict(replay=dict(completed=432000,total=432000)),
        attention="No fresh, comparable counters yet for this delivery step.")
    basis="Remaining verification and delivery allowances."
    if child:
        assert type(elapsed) is int and elapsed>=0
        ticks=counter_pair(counters,child)
        if ticks>0:
            lane.update(state="Progressing",verification_delta=ticks,
                attention=f"The current reader used {ticks:,} CPU ticks in this sample. Decoded coverage is estimated.")
        lane.update(phase_started_at=(stamp-timedelta(seconds=elapsed)).isoformat(),phase_expected_seconds=stages[key])
        budget[key]=remaining(stages[key],elapsed)
        basis="Elapsed time on this reader, then remaining verification and delivery allowances."
    elif remote=="archive-only":
        lane["attention"]="The archive is present. Authenticated readback, public playback and checksum completion still need proof."
        basis="Allowances for readback, public playback and checksum completion."
    else:
        lane["attention"]="The delivery service is active. No reader is currently confirmed and transferred bytes are unmeasured."
        basis="Allowances for local checks, upload and remote verification."
    lane.update(eta=(stamp+timedelta(seconds=sum(budget.values()))).isoformat(),eta_basis=basis)
    return phase,lane,budget


def live_state(mod,docs,remote,cut,rebind):
    launch=docs["launch"]
    owner=mod["live_owner"](launch["owner"])
    proc=Path("/proc")/owner["MainPID"]
    def same_process():
        observed=mod["live_owner"](owner)
        assert mod["proc_ticks"](proc)[0]==launch["process_start_ticks"]
        assert (proc/"exe").samefile(IMAGE)
        assert (proc/"cmdline").read_bytes()==("\0".join(ARGV)+"\0").encode()
        assert (proc/"cgroup").read_text().strip()=="0::"+owner["ControlGroup"]
        assert mod["proc_ticks"](proc)[0]==launch["process_start_ticks"]
        return observed
    same_process()
    child=reader(mod,owner)
    counters={}
    elapsed=None
    if child:
        counters=mod["checkpoint_counters"](owner,launch,dict(path=child["argv"][0]),child["stage"])
        elapsed=max(0,int(time.clock_gettime(time.CLOCK_BOOTTIME)-child["start_ticks"]/os.sysconf("SC_CLK_TCK")))
    assert reader(mod,owner)==child
    same_process()
    stamp=datetime.now(UTC)
    assert 0<=(stamp-cut).total_seconds()<=300
    started=datetime.fromtimestamp(launch["started_seconds"],UTC)
    assert started<=cut
    size=docs["admission"]["archive"]["identity"]["length"]
    phase,lane,budget=project(child,counters,size,remote["state"],started,stamp,mod["STAGES"],elapsed)
    evidence=dict(owner=mod["progress_at"](owner,stamp),launch=docs["claim"]["evidence"][1],
        admission=docs["claim"]["evidence"][0],pipeline_claim=docs["proofs"][0],
        archive_bytes=size,phase=lane["work"],accepted_cut=cut.isoformat(),executing_replay=False,
        reader=child,reader_counters=counters,transfer_rate_measured=False)
    def recheck():
        assert rebind()==docs
        same_process()
        assert reader(mod,owner)==child,"E253 reader phase changed"
        assert 0<=(datetime.now(UTC)-stamp).total_seconds()<=300
        return same_process()
    return dict(lane=lane,phase=phase,started=started,stamp=stamp,size=size,
                allowances=budget,evidence=evidence,recheck=recheck)


def idle_state(post,mod,docs,remote,cut,rebind,pipeline):
    assert not docs["completion"] and not pipeline["live"]
    iid=docs["claim"]["invocation_id"]
    def recheck():
        assert rebind()==docs
        owner=post.show(UNIT,post.PRODUCER_FIELDS)
        inactive(owner,UNIT,iid)
        assert owner["ControlPID"]=="0" and not owner["Job"] and not post.cgroup(UNIT)
        assert owner["ActiveState"]==pipeline["unit"]["ActiveState"]
    recheck()
    budget={"handoff_review":1800,**{k:mod["STAGES"][k] for _,k in STEPS.values()}}
    note="The uploader stopped. The independent completion and drain receipts are missing."
    if remote["state"]=="archive-only":
        note="The archive exists without its checksum. Verify the retained archive and inspect the uploader exit before recovery."
        budget.pop("upload")
    lane=dict(epoch=253,slot=109727999,state="Stalled",executing_replay=False,work="Delivery handoff",
        phase_observed_at=cut.isoformat(),epoch_progress=dict(replay=dict(completed=432000,total=432000)),
        attention=note,eta=(cut+timedelta(seconds=sum(budget.values()))).isoformat(),
        eta_basis="One check-in for handoff review, then independent verification and remaining delivery steps.")
    size=docs["admission"]["archive"]["identity"]["length"]
    evidence=dict(owner=None,operator_owner="Foundation root",pipeline_claim=docs["proofs"][0],phase=lane["work"],
        archive_bytes=size,inactive_owner=pipeline["unit"],remote_state=remote["state"],publication_authorized=False)
    return dict(lane=lane,phase="verification",started=cut.replace(microsecond=0),stamp=cut,size=size,allowances=budget,
                evidence=evidence,recheck=recheck)


def publish_state(post,phase,plan,fleet,docs,path253,claim,prior,stamp,mod,bindings,ref,bound):
    if not docs:
        return post.classify(phase,path253,claim,prior,stamp,mod["STAGES"],bindings,ref,bound)
    assert ref(path253)==post.REG and bound(post.REG)==claim and prior["epoch"]==253
    assert not docs["completion"]
    def rebind():
        post.recheck(phase,bindings,ref,bound)
        return ensure_selected(post,bindings,bound)
    pipeline=reconcile(post,phase,plan,fleet,docs)
    remote=inventory(post,fleet["inventory"],docs)
    state=(live_state(mod,docs,remote,stamp,rebind) if pipeline["live"] else
           idle_state(post,mod,docs,remote,stamp,rebind,pipeline))
    state["evidence"].update(producer_terminal=phase[0],guard_drain=phase[1]["completion"],
                             delivery=bindings[BINDING],admission_reader=PLAN,replay_credit=False,
                             independent_verification_credited=False,publication_authorized=False)
    return state


def prepare_dashboard(post,phase,plan,fleet,docs,bindings,closed_locations,claims,data,lanes,measurements,ref,bound):
    assert (253 in closed_locations)==(phase is not None)
    reconcile(post,phase,plan,fleet,docs)
    if not docs:return
    assert ref(closed_locations[253])==post.REG and bound(post.REG)==claims[253]
    if not docs["completion"]:
        assert not any(r["epoch"]==253 for r in data["r2_pairs"])
        assert 253 in lanes
        keep=("lane_occupied_seconds","lane_occupied_partial","epoch_age_seconds")
        previous={k:lanes[253][k] for k in keep if k in lanes[253]}
        lanes[253].clear()
        lanes[253].update(epoch=253,**previous)
        data["forecast_epochs"]=[r for r in data["forecast_epochs"] if r["epoch"]!=253]+[dict(epoch=253,**previous)]
        return
    assert docs["published"],"E253 status cleanup must be verified before publishing a completed pair"
    del closed_locations[253]
    stamp=datetime.fromtimestamp(docs["completion"]["readback"]["verified_seconds"],UTC).isoformat()
    ready=[r for r in data["r2_pairs"] if r["epoch"]==253]
    if not ready:data["r2_pairs"].append(dict(epoch=253,landed_at=stamp))
    else:assert ready==[dict(epoch=253,landed_at=stamp)]
    data["lanes"]=[r for r in data["lanes"] if r["epoch"]!=253]
    data["forecast_epochs"]=[r for r in data["forecast_epochs"] if r["epoch"]!=253]
    lanes.pop(253,None)
    measurements[253]=dict(accepted_gate=plan["gates"]["253"],delivery=bindings[BINDING],
        verified_drain=True,ready_pair=True,status_deletion_receipt=bindings[BINDING]["deletion"])


def fresh(post,phase,docs,fleet,later,closed,bindings,ref,bound):
    assert ensure_selected(post,bindings,bound)==docs
    assert inventory(post,later,docs)==inventory(post,fleet["inventory"],docs)
    if phase:
        if docs and docs["completion"]:
            assert docs["published"] and 253 not in closed
            post.recheck(phase,bindings,ref,bound)
        else:
            closed[253]["recheck"]()


SHORT=V/"horizon253-r2-write-preflight-dec12-v1"
PROBE="horizon-qualify-253-r2-write-preflight-dec12-v1.service"
RECOVERY="horizon-qualify-253-r2-abort-own-dec12-v1.service"
FIXTURE="horizon-qualify-253-channel-dec12-v1.service"
DISPATCHER=V/"horizon253-delivery-controls-v1017-dec12-v1-native/output/horizon-native262-foundation-roster"
ACCESS_REV="c796cf62ebce5b84519b6a598e8785d14d1bf57c"
ACCESS_MANIFEST_SHA="00fdce1bb4114e1aa727d6a26fbb964466317ec5ea648f92d3b9b1f42a5fa7a3"
ACCESS_RECORDS={"intent":"intent.json","abort":"abort.json","result":"probe-result.json"}


def probe_record(ref):
    """Only these three root-private JSON records may be read. Do not read the upload ID."""
    p=Path(ref["path"])
    assert p.name in ACCESS_RECORDS.values()
    path(ref,SHORT/"state"/p.name)
    assert p.resolve(strict=True)==p
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as file:
        before=os.fstat(file.fileno())
        assert stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode)==0o600
        assert before.st_uid==0 and before.st_nlink==1 and 0<before.st_size<=65536
        raw=file.read(65537)
        assert len(raw)==before.st_size and hashlib.sha256(raw).hexdigest()==ref["sha256"]
        for last in os.fstat(file.fileno()),p.lstat():
            for k in ("st_dev","st_ino","st_size","st_mode","st_mtime_ns","st_ctime_ns","st_uid","st_nlink"):
                assert getattr(last,k)==getattr(before,k)
    return json.loads(raw)


def short_success(post,unit,owner,cursor):
    assert cursor.startswith("s=") and f";b={post.BOOT};" in cursor
    expected=dict(Id=unit,ActiveState="inactive",MainPID="0",ControlPID="0",ControlGroup="",Job="",
                  Result="success",ExecMainStatus="0",NRestarts="0")
    assert {k:owner[k] for k in expected}==expected


def preflight(post,a,launch,bound):
    base=Path(a["census"]["path"]).parent
    assert base.is_relative_to(V) and ".." not in base.parts
    path(a["write_preflight"],base/"write-preflight.json")
    w=bound(a["write_preflight"])
    assert w["schema"]=="foundation-epoch253-write-preflight-v1" and w["epoch"]==253
    assert w["unit"]==PROBE and w["physically_drained"] is True
    assert w["recovery_only"] is w["publication_authorized"] is False
    assert w["preparation"]==PREP and w["handoff"]==a["handoff"]
    short_success(post,PROBE,w["owner"],w["pid1_success"])
    iid=digest(w["invocation_id"],32)
    assert iid not in (post.IID,launch["owner"]["InvocationID"])
    for key,name in ACCESS_RECORDS.items():path(w[key],SHORT/"state"/name)
    path(w["plan"],SHORT/"plan.json")
    path(w["gate"],SHORT/"gate.json")
    path(w["helper_qualification"],SHORT/"accepted-build.json")
    path(w["transport"],base/"synthetic.json")
    path(a["qualification_binding"],base/"qualification.json")
    q=a["qualification"]
    assert bound(a["qualification_binding"])==q
    path(q["dispatcher"],DISPATCHER)
    actor=bound(w["helper_qualification"])
    assert actor["schema"]=="foundation-epoch253-write-helper-acceptance-v1"
    assert actor["source_revision"]==ACCESS_REV and actor["tests_passed"] is True
    assert actor["publication_authorized"] is False
    path(actor["artifact"],SHORT/"epoch253-r2-write-preflight")
    path(actor["build"],SHORT/"output"/"build.json")
    path(actor["drain"],SHORT/"verified-drain.json")
    build,drain=bound(actor["build"]),bound(actor["drain"])
    assert build["manifest_sha256"]==ACCESS_MANIFEST_SHA and build["donor"]==UPLOAD_BUILD
    assert build["publication_authorized"] is drain["publication_authorized"] is False
    for key in ("source_revision","artifact","tests_passed","invocation_id","source_hashes","additional_exact_tests"):
        assert build[key]==actor[key]
    tests=actor["additional_exact_tests"]
    assert len(tests)==14 and all("test "+k+" ... ok" in v.splitlines() and "1 passed; 0 failed" in v
                                  for k,v in tests.items())
    assert drain["invocation_id"]==digest(actor["invocation_id"],32) and drain["build"]==actor["build"]
    assert drain["physically_drained"] is True and drain["pid1_success"]
    fixture=bound(w["transport"])
    short_success(post,FIXTURE,fixture["drain"],fixture["pid1_success"])
    check=fixture["receipt"]
    assert check["probe"] is True and check["unit"]==FIXTURE
    assert count(check["process"],2) and digest(check["invocation_id"],32)!=iid
    plan=bound(w["plan"])
    assert plan==dict(schema="foundation-e253-r2-write-preflight-plan-v1",bucket="solana-archive-with-accounts-data",
        archive_key=PAIR_KEY,sidecar_key=PAIR_KEY+".sha256",archive_sha256=a["archive"]["sha256"],
        archive_bytes=a["archive"]["identity"]["length"],handoff_sha256=w["handoff"]["sha256"],
        uploader_sha256=UPLOADER["sha256"],reader_plan_sha256=PLAN["sha256"],preparation_sha256=PREP["sha256"],
        registration_sha256=post.REG["sha256"],helper_sha256=actor["artifact"]["sha256"],
        source_commit=ACCESS_REV,metadata_format="jet",multipart_part_size=64<<20)
    gate=bound(w["gate"])
    assert gate["schema"]=="foundation-e253-r2-write-preflight-gate-v1"
    assert gate["operation"]=="probe" and gate["boot_id"]==post.BOOT and gate["plan_sha256"]==w["plan"]["sha256"]
    assert gate["epoch_claim"]==a["handoff"] and gate["source_qualification"]==a["qualification_binding"]
    assert gate["helper_qualification"]==w["helper_qualification"]
    assert gate["dispatcher_pid"]==count(a["channel"]["dispatcher_pid"],2)
    assert gate["dispatcher_start_ticks"]==count(a["channel"]["dispatcher_start_ticks"],1)
    path(gate["current_fit"],base/"permission-fit.json")
    path(gate["prior_drains"],base/"prior-drains.json")
    charge=bound(gate["current_fit"])
    assert charge["census"]==a["census"]
    prior=bound(gate["prior_drains"])
    assert prior["original"]==w["handoff"] and prior["synthetic"]==w["transport"] and prior["epoch_256_absent"] is True
    for name,role in ((PROBE,"probe"),(RECOVERY,"recovery")):
        assert prior[role]["Id"]==name and prior[role]["ActiveState"]=="inactive"
        assert prior[role]["MainPID"]==prior[role]["ControlPID"]=="0" and not prior[role]["Job"] and not prior[role]["ControlGroup"]
    i,abort,r=(probe_record(w[k]) for k in ("intent","abort","result"))
    assert i["schema"]=="foundation-e253-r2-create-intent-v1"
    assert abort["schema"]=="foundation-e253-r2-own-abort-v1" and abort["outcome"]=="acknowledged"
    digest(abort["own_id_sha256"])
    assert r["schema"]=="foundation-e253-r2-write-preflight-result-v1"
    assert r["identity"]["unit"]==PROBE and r["identity"]["boot_id"]==post.BOOT
    assert r["identity"]["invocation_id"]==iid and count(r["identity"]["pid"],2)
    for doc in (i,abort,r):
        assert doc["identity"]==r["identity"]
        assert doc["plan_sha256"]==w["plan"]["sha256"] and doc["gate_sha256"]==w["gate"]["sha256"]
    assert abort["intent_sha256"]==r["intent_sha256"]==w["intent"]["sha256"]
    assert r["recovery_only"] is r["publication_authorized"] is False
    assert r["archive_missing"] is r["sidecar_missing"] is r["pid1_drain_still_required"] is True
    assert all(count(r[k])==0 for k in ("parts_sent","complete_calls","sidecar_writes","other_uploads_touched"))
    assert count(gate["issued_unix"],1)<=count(i["created_unix"])<=gate["expires_unix"]==gate["issued_unix"]+30
    assert i["created_unix"]<=count(abort["aborted_unix"])<=count(r["finished_unix"])<=a["inventory_seconds"]
    assert bound(a["census"])["recorded_unix_seconds"]<=gate["issued_unix"]
    path(launch["reader_preflight"],STATE/"identity"/"proof.json")
    git=bound(launch["reader_preflight"])
    assert git["schema"]=="foundation-epoch253-git-prestart-v1" and git["service"]==UNIT
    assert git["invocation_id"]==launch["owner"]["InvocationID"] and git["boot_id"]==post.BOOT
    assert git["admission"]==launch["admission"] and git["actor"]==q["dispatcher"]
    assert git["reader"]==READER and git["published_head"]==q["published_head"] and git["reader_plan"]==PLAN
    assert git["scopes"]==28 and git["git_uid"]==git["git_gid"]==1000 and git["actual_fetch"] is True
    assert git["agent"]==a["reader_identity"]["agent"] and git["agent"]["uid"]==1000
    digest(git["agent"]["path_digest"])
    count(git["agent"]["inode"],1)
    assert count(git["archive_bytes_read_by_probe"])==0 and git["publication_authorized"] is False
    assert 0<=count(git["measured_seconds"])-a["inventory_seconds"]<=45
    assert git["measured_seconds"]<=launch["started_seconds"]
    return ([a["write_preflight"],w["plan"],w["gate"],w["helper_qualification"],actor["build"],actor["drain"],
             w["transport"],a["qualification_binding"],gate["current_fit"],gate["prior_drains"],
             launch["reader_preflight"]],charge["price"])


CLOSING_CUT=Path("/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1017")
CLOSING_PROOF=pin(Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/253-archive-finalizing-v1017-evidence.json"),
                  "dd45da7b860cab15ac0d5817ced29b6d65e393a2ee988ecfb478291f7d202640")


def singleton_rows(items):
    result=[]
    for row in items:
        lo,hi=map(int,row["range"].split("-"))
        assert lo<=hi
        if lo<=253<=hi:
            assert row["range"]=="253-253"
            result.append(row)
    return result


CLOSING_DIGESTS=dict(completion="227a166e5aa7cb37bd5550543a7d9ddab4d466ef33f0b59df563877562754e58",
    observer="f64921913e16ef7a43dd4b9eb342c9c8e5cc0565e5dee199f5efbcb6d35f78b2",
    fleet="899c5d724d8857caa288890f2153891a567dcb92d4f2b27ef6642b84b51572bc",
    plan="d48f827532a57e258bb741455b3cb9501029d718d9852558dd5e9e025cf62473",
    config="8b421b26af8361d0a82f88466277ba967b16466e72cdf17973b1ee188baee284")


def closing_pins(old,old_sample,ref):
    if old!=CLOSING_CUT:return
    assert old_sample==old.parent/"horizon-resume-observer-20261120-v1017.json"
    for role,p in dict(completion=old/"completion.json",observer=old_sample,fleet=old/"fleet.json",
                       plan=old/"fleet-plan.json",config=old/"observer-config.json").items():
        assert ref(p)==pin(p,CLOSING_DIGESTS[role])


def prior_closing(post,folder,config,prior,plan,fleet,bound):
    configured=singleton_rows(config["diagnostic_replays"])
    samples=singleton_rows(prior["diagnostic_replays"])
    if not samples and not configured:
        assert folder!=CLOSING_CUT,"The v1017 closing diagnostic must be present"
        return False
    assert folder==CLOSING_CUT
    assert not config["replays"] and not prior["replays"]
    assert configured==[post.REPLAY]
    d,=samples
    assert d["status"]=="unavailable" and d["expected_producer_invocation_id"]==post.IID
    assert d["producer_unit"]==post.UNIT and d["ordinary_replay_claim"] is d["publication_authorized"] is False
    assert d["observation"] is None and d["scratch_path"]==post.ROOT
    assert d["error"]==f"expected exactly one historical-worker beneath {post.ROOT}, found 0"
    assert d["current_sidecar_eta_valid"] is d["r2_mutations"] is d["replay_launch_authorized"] is False
    assert prior["recorded_at_utc"]=="2026-12-12T21:38:04Z"
    active=fleet["unit_census"][post.UNIT]
    assert active["Id"]==post.UNIT and active["InvocationID"]==post.IID and active["MainPID"]==str(post.PID)
    assert active["ActiveState"]=="active" and active["SubState"]=="running"
    assert not any(row["epoch"]==253 for row in fleet["active"])
    assert not any(row["epoch"]==253 for row in plan["diagnostics"]+plan["pipeline_claims"])
    assert post.UNIT in plan["tracked_units"]
    gate=plan["gates"]["253"]
    assert gate["state"]=="blocked-qualification"
    assert all(r in gate["evidence"] for r in (CLOSING_PROOF,post.REG,post.TOKEN))
    proof=bound(CLOSING_PROOF)
    assert proof["registration"]==post.REG and proof["boot"]==post.BOOT and proof["start_ticks"]==1462952
    assert proof["refusal"]["sha256"]=="a7b8700090799f23114726ea6f19973ef4460879215f9f049b64c632a0830ca2"
    assert bound(proof["refusal"])["accepted"] is False
    assert all(proof[k] is False for k in ("terminal_commit","publication_authorized","capacity_released"))
    assert proof["owner"]==dict(epoch=253,state="replay-active",unit=post.UNIT,invocation_id=post.IID,
        main_pid=post.PID,archive_ready=False,capacity_released=False,publication_authorized=False)
    assert datetime.fromisoformat(proof["recorded_at"])<=datetime.fromisoformat(prior["recorded_at_utc"])
    return True


def matched_exit(post,prior,document):
    assert document is not None,"Current producer exit and qualified collector required for the prior closing diagnostic"
    post.identity(document)
    assert document["schema"]=="foundation-report-epoch253-exit-v1" and document["registration"]==post.REG
    assert document["guard_token"]==post.TOKEN and document["collector"][0]==pin(post.INSTALL,INSTALL_SHA)
    assert document["replay_active"] is document["reader_verified"] is document["credit_authorized"] is False
    assert document["new_admission_authorized"] is False
    assert document["guard_drain_confirmed"] is bool(document["completion"])
    assert document["phase"]==("local-committed" if document["completion"] else "exit-pending")
    if document["completion"]:path(document["completion"],post.CLOSED)
    event=document["pid1"]
    assert event["unit"]==post.UNIT and event["invocation_id"]==post.IID and event["boot_id"]==post.BOOT
    assert event["manager_message_id"]==post.SUCCESS and f";b={post.BOOT};" in event["terminal_cursor"]
    earlier=datetime.fromisoformat(prior["recorded_at_utc"])
    assert count(event["terminal_realtime_us"])>=int(earlier.timestamp()*1_000_000)


def advance(post,config,prior,document,was_closing):
    if was_closing:
        matched_exit(post,prior,document)
        assert not config["replays"] and singleton_rows(config["diagnostic_replays"])==[post.REPLAY]
        config["diagnostic_replays"].remove(post.REPLAY)
    post.configure(config,prior,document)


ROOT_212=Path("/home/ubuntu/.jetstreamer-private/epoch212-91685157-namespace-finished-v1017-dec12-v1")
NEG_212=pin(V/"horizon212-91685157-workerless-joint-dec12-v1/verified-drain.json",
            "8a49a829854a6e27d69d6b9b761b04679ac3466df9150669be0c5758ec80ebb3")
EOF_212=pin(V/"horizon212-91685157-worker-eof-joint-dec12-v1/verified-drain.json",
            "dedb899575906030f48785c726df5e5c225bcd6bcbfb6a11acbceae3aa7f0fb7")
STAGED_212={name:pin(ROOT_212/(name+".json"),sha) for name,sha in (
    ("compiled-source","478257fb01e818fbb4058968973e5533051829f504a2322f65b23bf7dc1e1e37"),
    ("preflight","13de8a6e226fd44e356589c4880050cebc51ea7a0e12f04db371ad659edcb27d"),
    ("profile","489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40"),
    ("prospective-inputs","ab5e10a8cab7a047a79ab657ab2de69eb81b257afd168789b017b62e389bf714"),
    ("recorded-extent","71088835e6dad4f7646f546531b0d9de628a443958206c77431161c25388b0b0"))}


def facts212(options,bound):
    note=options["waiting_notes"]["212"]
    negative,positive=bound(NEG_212),bound(EOF_212)
    assert positive["negative"]==NEG_212
    for r in (negative,positive):
        assert r["guard_drained"] is r["producer_drained"] is r["scratch_drained"] is True
        assert r["publication_authorized"] is r["replay_admitted"] is False
    stage={k:bound(v) for k,v in STAGED_212.items()}
    assert stage["compiled-source"]["namespace"]==NEG_212
    for k in ("compiled-source","preflight","profile"):
        obj=stage[k]
        assert obj["copied_worker_fixture"]==EOF_212 and obj["production_admitted"] is obj["publication_authorized"] is False
        if k!="compiled-source":assert obj["exact_disk_namespace_fixture"]==NEG_212
    assert stage["profile"]["epoch"]==212
    assert stage["preflight"]["native_mount_and_cli_preflight_passed"] is True
    assert stage["preflight"]["current_runtime_controls_pending"] is True
    note.update(work="Replay preparation",state="Stalled",
        attention="Isolation and worker startup passed for 91,685,157. Replay controls and a fresh capacity check are next. Last verified slot 91,677,935.")
    for r in [NEG_212,EOF_212,*STAGED_212.values()]:
        if r not in note["evidence"]:note["evidence"].append(r)


CLOSED253=pin(V/"horizon253-local-delivery-handoff-v1/completion.json",
              "0fc9f0ca4fc7d500f276950d5133053977de9733ea632a3fa820588de984e040")
REVIEW264=pin(V/"horizon264-114149276-original-reference-review-dec12-v7/control/proof/accepted.json",
              "89a4ea7b1e6ee2aa153e06f87e96edc44b2d180e5de142eabaa0a3b05cdad866")
CHECK264=pin(V/"horizon264-114149276-original-shard-ledger-dec12-v8/control/check/accepted.json",
             "d10881d28943346264420bcc9f1d7672130abe63826e9264411d86617ba5a951")
NOTE264="Four scratch ledgers passed review. No space has been freed. The last check was 88.8 GiB short for the 484 GiB retry."


def current253(post,exit_doc,bound):
    assert exit_doc and exit_doc["completion"]==CLOSED253
    doc=bound(CLOSED253)
    post.committed(doc,exit_doc["pid1"])
    t=doc["terminal"]
    assert t["archive"]["identity"]["length"]==186952238666
    assert t["terminal_bank"]["slot"]==109727999 and t["terminal_bank"]["last_blockhash"]==END_BYTES


def facts264(bound):
    proof,check=bound(REVIEW264),bound(CHECK264)
    for d,role,k in ((proof,"proof","dry_review"),(check,"check","checked_evidence")):
        assert d["phase"]==role
        assert d["pid1_success"]["INVOCATION_ID"]==d["invocation_id"]
        assert d["physical_drain"]==dict(ActiveState="inactive",ControlGroup="",MainPID="0",ControlPID="0",Job="")
        assert d[k]["selected_shards"]==[0,1,2,3] and d[k]["failed_invocation"]=="51bc42829c2a405aaee31939f6417dc9"
        for item in (d,d[k]):
            assert item["bytes_retired"]==0 and item["disposition_authorized"] is item["publication_authorized"] is False
    records=check["checked_evidence"]
    assert records["accepted_dry_proof"]==REVIEW264
    by_scope=records["checked_ledgers"]
    assert sorted(by_scope)==["0","1","2","3"]
    assert all(r["scope"]=="accounts-state/"+k for k,r in by_scope.items())
    assert sum(count(r["leaf_allocated_bytes"]) for r in by_scope.values())==376706600960
    return [REVIEW264,CHECK264]

