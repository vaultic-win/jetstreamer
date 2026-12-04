"""Collect the exact epoch 146 relink and stage its delivery inputs privately."""
import argparse
from hashlib import file_digest, sha256
from importlib import import_module
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import enroll146 as enrollment
from following_prepare import git, need, save

PRIVATE = Path("/home/sol/.jetstreamer-private")
RUNTIME = Path("/var/lib/jetstreamer/horizon_runtime_data")
STATE = RUNTIME / "epoch146-exact-publication-20261202-v1"
RECIPE = PRIVATE / "anza-146-uploader-current-relink-20261203-v10.1MpnMqUb"
OUTPUT = RECIPE / "output"
UNIT = "horizon-control-archive146-relink-20261203-v6.service"
SOURCE = "a066c5f204534410ab3ac9d4ce702e8a4ca2bf1a"
PLAN = {"path": str(RECIPE / "RESUME_PLAN.json"),
        "sha256": "44603b2dcb30ba4c738dd45f866ceb7de7e04460dff24ba6ed4ac7e22b6192a6"}
DRIVER = {"path": str(RECIPE / "resume-link.py"),
          "sha256": "8712a2aac1aa002f8e02f1e63a5dc43fac7d88c2f539cfa7af238a547256f260"}
TOOLCHAIN = {"path": str(STATE / "native-build-v6/command.json"),
             "sha256": "3066aea7d60bd3d9dedfa57428fb54b20dbf2886191c423898a415445c2953f4"}
LINK_MEMBERS = ("horizon_singleton211_launch.d", "jetstreamer-r2", "jetstreamer-r2.d",
                "libhorizon_singleton211_launch.rlib", "reader-tests", "reader-tests.d")
TEST_FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
VERSION = 7
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
STARTED = "39f53479d3a045ac8e11786248231fbf"
RELEASE_DIGESTS = {
    8: ("ebe0a2acdba841e8624eceedde0f86efb44d420b228bae08c09f4cb2b41df1ea",
        "ccebb84a6f0ca84bd30b8345e1b9fc82b1d2354efc301fbd95c177fff10e3923"),
    9: ("d900d66aba35867339fd31d7e962dbffd91e2e4c03a829103ffcf065e708c49e",
        "15348bfb5feeb6b81a245a3f9a10d4c189d9bc0c42c29d839241b366ccf5f93f"),
    10: ("581b43b39ce38f3e4c9413b086022236dd033c432888eb797e19786f8ef6187d",
         "858cc0ea640024ec4ef2e3c8121a0d19c9e0b4e4a90db19a8e9f7543a5b866ee"),
    11: ("54b1876e634b3716f6bdbc2147ca4878e4e882c2f71137da39fa32d5c90028e0",
         "529a6d7966b5bcaac49ae10b6a56a8c4085b158cc966b11e9652faea24961716"),
    12: ("998a94f95e17e6b37d7d2288523d1f7b8b3e85d33e3d6399a04f051d2541bf33",
         "8810b1847845c17418f46e54e6f0f63cbf1a49a62528f4affbf9a8d9f99a5854"),
    13: ("55c4a2535e9d5fef1d688bad2657e7e54706a5c7225f74be77442d0d251f7d14",
         "324ebc07d1a4817194785e7665fc5c4f70846d053ba61890dfc17ba164272257"),
    14: ("9f68d659be51c5fed59dec16175f69d9da9c088dcf864c0103174a8ff892de9a",
         "aff4e29914f02f28f9f51467b06c69e6bcc2dd646f6b6f946adda98e6e54cbb4"),
    15: ("610f987933038ba228e9f0294c038dc3143ce95e3e0afeb12b4471ace66814a7",
         "d497640781bf4c82adbf17677df274c9c80f4b8d5582fb04e5dd150c9786e2a8"),
    16: ("c1989746f91d9f8a5022cc5fb091b22e5e8ca665fb7723e3d582c50705a5a06a",
         "239401b0c3eb80904457a7e79b7e986ead1cb1e4582eeb0b2d15f0a16a68488d"),
    17: ("e6304fe905c392fb608fde2bcbb6777b41cc51c93f7dac9efb7cf80962f5e9b5",
         "15f44d8a6b03a92a87368bc4cd736f941bbd6dcbe010507702a31c6b35ef9f68"),
    18: ("58aaebcc2406001fc6aea1e1f7a376571532a3e70cc0f49f0b1577020ae4259a",
         "b060b57fddda81404f658958bcf26df162ebb02b3f6ad71aac43d30f912bd295"),
    19: ("a338838615856b56b47000db0ae969b1b3be271ad4c07ac0146d222a861ae630",
         "bc2841d8233cdd5ad22554d32067f0db11e1a36e44790f0c294603ffd55ee778"),
    20: ("37ff1e1aa6ffdf8e76f3a8225b8904213d6a7135387ee5213dfd045f7bd3cdb3",
         "26b90d8f711d368134709ab9f5d0db040feb5650326cc60707aa605944069a3e"),
    21: ("2a62b15c2de4f483351f1f829f7c028c75cf0c9b1d3d9c42fe9ba4bfdbb1f3c4",
         "baa3ed223daf708e86d8eb976eeb644a70cec923b1c77cbccfeaf6bc94db3826"),
    22: ("5f53d6a8e9f479fa99966a656d50e822894f47897553406255539fde1f036eb1",
         "6fda2a04950d7d4211f88dc828c2a0e02e1c8445cda65dcc2a88fd1410a567c8"),
    23: ("1104a27f7a0e8d85992d018973f453a7dcbbb63ac206f99c71f7a419d9366f50",
         "aa9b0660b8ed86f0ed2bd79001f242168c45e702cec853df09d698e943582329"),
    24: ("f34b59cb2fecaa944b739a175bc79e0a323e903eea454e095a7225c12167338c",
        "0b4dd3498c3fb2f70af46391bbe7a059dac6b204898035a16d24570136c4e665"),
    25: ("882dfeeae28d9133c1dc1612c726ced4d9255f82c70d44a71e1bedde5f7861d6",
        "c8e86b1d5e21c4afd598a7cd507326185f6dcc758783d91da9e04fc9bc31af10"),
    26: ("eb3fa58cbb5b4efbe4afe6eefd77cb97e48cfda4bde86f10a64908c1f2f81f29",
         "ef50a439f08538bf9d952328a2ce09ac8a0677a52f37e55435585d7c851a155d"),
    27: ("0587f4bc0ded030f9af18c98d2e4abd74ccffd2b394e5d78c879d13f759ce295",
         "44a5fda3898a9ba77c5d4d747861a2579ef3e1158251ed76564a0c0b6d24847f"),
    28: ("3f75085352674c91b5d728b654d0b1f8d3b292833170b8da676fa3a81ae4611d",
         "3f5612b6cdfda27fb51a7e1e39071e252a9bce078f78bf59481e87c27972e645"),
    29: ("3e154c08c5f57e6827d49205df6e090c94f161c005f55b275bb9f9d8aac78694",
         "651aa4f8d7aff7d8fd87ae9c2dbbecffa1eeab7ddec3e68850d8fd08c762c174"),
    30: ("92d942b9fad3c48584077955a41cac3431c998364bc561f19e89bf624c6c5be6",
         "1b4e44f12290d5264fcd2aa776c7720ab4b7519f14be038ed3a8687e6450c64b"),
    31: ("a82074e239f1711893785ed7ede18961aef6e193cfb4242317692a204327bad6",
         "b78ad280d506c9749789f647e1aa4a9c42ba79560f545bd291752784d7c6dd8d"),
    32: ("df1c61506861a648e887cce1a6e4f940421c32730f08b9b6d229bc3178c2e430",
         "a9a94a08467341e3820bf2395c97ef29509506f19df0eaf96cacca6ae2a914ae"),
    33: ("746d28a0b5a81e4ae2ecd73c926c63fb8df33e23d9e506bd2ec50edcdd5ccf38",
         "96fad771cda6c246dc10c95b0ac6a350b4b133c06f1e5a7c4e4b06497fa5165d"),
    34: ("f7961b2e38552df9e807c1fd635157e80b7495869f0cb89aa567529bc22216a2",
         "9e97be70afba223d12fac7ecd028a0355eff1b3dcc5795cc8c5b94eadf5276f6"),
    35: ("18cd472f178c080bca0fe4c2883f59dcebcc5a89bc25091e7641b3e0c60135a3",
         "7fafc3b9e9348a27d1e6686b70aa643569228044ef7208025d604858478ba9f6"),
    36: ("58a4ede4c5280334359211f33123edd9fd031084fd52af96d07c99d3063d2eae",
         "924b4d13428a8b2ffe893353003f676de2c1d130b1d0e5f215f5c2a4343f31d9"),
    37: ("192fcae45d78bc706135a7807a52b118225fae98a39f5827e8822622191f9cc6",
         "33b8b4d835a07d846c453cf7081343c80bff1765448b5733493db3e1b0e1e8f4"),
    38: ("52fde72f9312d0f0a0b13a39bb1b07c6ae50dd26e4e50d95d020268fd0233094",
         "fb2e9b4fdd25c7c54fc135a2aad5033386d7f85f44bfb3c2445c59e40410eb28"),
}


def select_release(version):
    global RECIPE, OUTPUT, UNIT, SOURCE, PLAN, DRIVER, TEST_FILTERS, VERSION
    plan_sha, driver_sha = RELEASE_DIGESTS[version]
    VERSION = version
    if version == 21:
        RECIPE = PRIVATE / "anza-146-uploader-current-relink-v21-current-20261203"
        OUTPUT = RECIPE / "output"
        UNIT = "horizon-control-archive146-relink-20261203-v21.service"
        SOURCE = "17bf12ba4ae95bd60e0fb18386aa0110b4f47101"
        TEST_FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
    elif version == 20:
        RECIPE = PRIVATE / "anza-146-uploader-current-relink-v20-20261203"
        OUTPUT = RECIPE / "output"
        UNIT = "horizon-control-archive146-relink-20261203-v20.service"
        SOURCE = "de25a9f37969549b113ec1e08d970891fc5e474c"
        TEST_FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
    elif version == 19:
        RECIPE = PRIVATE / "anza-146-uploader-current-relink-v19-20261203"
        OUTPUT = RECIPE / "output"
        UNIT = "horizon-control-archive146-relink-20261203-v19.service"
        SOURCE = "aef21629cd717d01b7db68d69caafe7ab6df66cf"
        TEST_FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
    elif version == 18:
        RECIPE = PRIVATE / "anza-146-uploader-current-relink-v18-20261203"
        OUTPUT = RECIPE / "output"
        UNIT = "horizon-control-archive146-relink-20261203-v18.service"
        SOURCE = "388fb045289856bfc6098a5c4e4fe1550139320c"
        TEST_FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
    elif version == 17:
        RECIPE = PRIVATE / "anza-146-uploader-current-relink-v17-20261203"
        OUTPUT = RECIPE / "output"
        UNIT = "horizon-control-archive146-relink-20261203-v17.service"
        SOURCE = "b999ead85624b6a660eb8f3f46f71751a2a76fd2"
        TEST_FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
    elif version == 16:
        RECIPE = PRIVATE / "anza-146-uploader-current-relink-v16-20261203"
        OUTPUT = RECIPE / "output"
        UNIT = "horizon-control-archive146-relink-20261203-v16.service"
        SOURCE = "b762e0bbd8b00ef536c1e1370fdf9b6b8a2e328d"
        TEST_FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
    elif version == 15:
        RECIPE = PRIVATE / "anza-146-uploader-current-relink-v15-20261203"
        OUTPUT = RECIPE / "output"
        UNIT = "horizon-control-archive146-relink-20261203-v15.service"
        SOURCE = "fc6e49699704d1ff37b898f61a97376cd74a71eb"
        TEST_FILTERS = ("current_reader::tests::", "fleet::focused_foundation::tests::")
    else:
        release = import_module(f"resume146v{version}")
        RECIPE, OUTPUT, UNIT, SOURCE = release.ROOT, release.OUTPUT, release.UNIT, release.REVISION
        TEST_FILTERS = release.FILTERS
    PLAN = dict(path=str(RECIPE / "RESUME_PLAN.json"), sha256=plan_sha)
    DRIVER = dict(path=str(RECIPE / "resume-link.py"), sha256=driver_sha)


def command(*argv, timeout=35):
    return subprocess.check_output([str(arg) for arg in argv], text=True, timeout=timeout)


def identity(meta):
    return meta.st_dev, meta.st_ino, meta.st_size, meta.st_mode, meta.st_uid, meta.st_mtime_ns, meta.st_ctime_ns


def reference(path, *, uid=None, source=False):
    path = Path(path)
    meta = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1
         and not meta.st_mode & (0o002 if source else 0o022)
         and (uid is None or meta.st_uid == uid),
         "foreign file or custody " + str(path))
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        need(identity(os.fstat(stream.fileno())) == identity(meta), "different opened file " + str(path))
        digest = file_digest(stream, "sha256").hexdigest()
        need(identity(os.fstat(stream.fileno())) == identity(meta) == identity(path.lstat()),
             "file changed while reading " + str(path))
    return dict(path=str(path), sha256=digest)


def checked(pin, *, uid=None):
    path = Path(pin["path"])
    need(reference(path, uid=uid) == {k: pin[k] for k in ("path", "sha256")}, "changed binding " + str(path))
    before = identity(path.lstat())
    doc = json.loads(path.read_bytes())
    need(before == identity(path.lstat()), "changed receipt " + str(path))
    return doc


def new_directory(path):
    need(path.is_relative_to(PRIVATE) and path.parent.resolve(strict=True) == path.parent,
         "use a fresh isolated directory on the campaign filesystem")
    path.mkdir(mode=0o700)
    return path


def branch_check(plan):
    head = git(REPO, "rev-parse", "origin/account-updates").decode().strip()
    git(REPO, "merge-base", "--is-ancestor", SOURCE, head)
    git(REPO, "diff", "--quiet", SOURCE, head, "--", *plan["source_scope"])
    return head


def read_plan():
    plan = checked(PLAN, uid=1001)
    memory = (6 if VERSION >= 13 else 8) << 30
    need(plan["schema"] == "horizon-146-uploader-relink-resume-v1" and plan["unit"] == UNIT
         and plan["revision"] == SOURCE and plan["memory_bytes"] == memory
         and plan["cpu_cgroup"] == "100000 100000" and plan["runtime_seconds"] == 720
         and plan["check_filters"] == list(TEST_FILTERS) and plan["publication_authorized"] is False,
         "different registered epoch 146 relink plan")
    need(reference(DRIVER["path"], uid=1001) == DRIVER, "different relink driver")
    return plan


def qualified_log(text):
    return re.search(r"(?m)^test result: ok\. [1-9][0-9]* passed; 0 failed", text) is not None


def validate_result(result, plan):
    need(result["schema"] == "horizon-146-uploader-relink-result-v1" and result["source"] == SOURCE
         and {key: result["plan"][key] for key in PLAN} == PLAN
         and result["publication_authorized"] is False and result["production_started"] is False
         and set(result["results"]) == set(LINK_MEMBERS)
         and set(result["focused_tests"]) == set(TEST_FILTERS)
         and all(qualified_log(log) for log in result["focused_tests"].values()),
         "different relink output or incomplete tests")
    for scope in ("origin_before", "origin_after"):
        seen = result[scope]
        need(re.fullmatch("[0-9a-f]{40}", seen), "foreign recorded branch")
        git(REPO, "merge-base", "--is-ancestor", SOURCE, seen)
        git(REPO, "diff", "--quiet", SOURCE, seen, "--", *plan["source_scope"])
    members = {}
    retained = plan.get("retained_library", {})
    for name in LINK_MEMBERS:
        entry = result["results"][name]
        if name in retained:
            need(entry == retained[name], "relink substituted the retained singleton member " + name)
        path = Path(retained[name]["path"]) if name in retained else OUTPUT / name
        members[name] = reference(path, uid=1001)
        need(members[name] == {k: entry[k] for k in ("path", "sha256")}
             and path.stat().st_size == entry["bytes"] and entry["bytes"] > 0,
             "relink output changed: " + name)
    return members


def manager():
    properties = "Id,LoadState,ActiveState,SubState,MainPID,ControlPID,InvocationID,ControlGroup,Job,Result,ExecMainStatus"
    raw = command("/usr/bin/systemctl", "show", "--all", UNIT, "-p", properties)
    return dict(line.split("=", 1) for line in raw.splitlines())


def pid1_event(invocation, boot, message_id):
    rows = command("/usr/bin/journalctl", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                   "_BOOT_ID=" + boot, "UNIT=" + UNIT, "INVOCATION_ID=" + invocation,
                   "MESSAGE_ID=" + message_id)
    row, = map(json.loads, rows.splitlines())
    need(row["__CURSOR"] and row["INVOCATION_ID"] == invocation and row["_BOOT_ID"] == boot,
         "foreign native event")
    return row


def close_relink(booking_path, invocation, out):
    need(re.fullmatch("[0-9a-f]{32}", invocation), "exact linker invocation required")
    plan = read_plan()
    current = branch_check(plan)
    manager_before = manager()
    need(manager_before["Id"] == UNIT and manager_before["ActiveState"] in ("inactive", "active")
         and (manager_before["ActiveState"] != "active" or manager_before["SubState"] == "exited")
         and manager_before.get("MainPID", "0") == manager_before.get("ControlPID", "0") == "0"
         and not manager_before.get("ControlGroup") and not manager_before.get("Job")
         and manager_before.get("InvocationID", "") in ("", invocation)
         and manager_before.get("ExecMainStatus", "0") == "0"
         and manager_before.get("Result", "success") == "success"
         and not Path("/sys/fs/cgroup/system.slice", UNIT).exists(),
         "exact epoch 146 linker has yet to exit and drain")
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    started = pid1_event(invocation, boot, STARTED)
    terminal = pid1_event(invocation, boot, SUCCESS)
    booking = reference(booking_path, uid=0)
    booked = checked(booking, uid=0)
    need(booking_path.parent == STATE and booking_path.name.startswith("UPLOADER_CURRENT_BOOKING_")
         and booked["unit"] == UNIT and booked["plan"] == PLAN and booked["driver"] == DRIVER
         and booked["fits"] is True and booked["publication_authorized"] is False
         and booked["resource_credit_bytes"] == 0 and booked["caps"]["ram"] == plan["memory_bytes"]
         and booked["caps"]["cpu_micros"] == 1_000_000 and booked["caps"]["runtime"] == 720
         and (VERSION < 8 or booked["caps"]["home"] == 1 << 30)
         and booking_path.stat().st_mtime_ns // 1000 <= int(started["__REALTIME_TIMESTAMP"]),
         "different bounded production linker booking")
    result = reference(OUTPUT / "LINK_RESULT.json", uid=1001)
    qualified = checked(result, uid=1001)
    members = validate_result(qualified, plan)
    need(int(started["__REALTIME_TIMESTAMP"]) < int(terminal["__REALTIME_TIMESTAMP"])
         and int(started["__REALTIME_TIMESTAMP"]) // 1_000_000 <= qualified["recorded_unix_seconds"]
         <= int(terminal["__REALTIME_TIMESTAMP"]) // 1_000_000,
         "link output is outside the exact native invocation")
    # This filter exercises the existing status gate without touching R2.
    test = str(members["reader-tests"]["path"])
    log = command("/usr/sbin/runuser", "-u", "sol", "--", test,
                  "status_fallback_ready::tests::", "--test-threads=1", timeout=45)
    need(qualified_log(log) and "epoch_146_requires_the_verified_archive_identity ... ok" in log
         and reference(test, uid=1001) == members["reader-tests"]
         and reference(result["path"], uid=1001) == result
         and reference(members["jetstreamer-r2"]["path"], uid=1001) == members["jetstreamer-r2"]
         and manager() == manager_before and branch_check(plan) == current,
         "qualified outputs, linker owner or branch changed")
    new_directory(out)
    exit_pin = save(out / "UPLOADER_RETRY_EXIT.json", dict(
        schema="horizon-146-uploader-relink-terminal-v1", unit=UNIT, invocation=invocation, boot=boot,
        booking=booking, plan=PLAN, result=result, pid1_start=started, pid1=terminal,
        manager=manager_before, observed_origin=current, exit=0, producer_drained=True,
        publication_authorized=False,
    ))
    status = save(out / "STATUS_TOOL_QA.json", dict(
        epoch=146, build=result, revision=SOURCE, native_binary=members["jetstreamer-r2"],
        test=members["reader-tests"], tests=log,
        status_mutations=False, archive_mutations=False, publication_authorized=False,
    ))
    uploader_plan = deployment_plan(out / f"UPLOADER_DEPLOYMENT_PLAN_V{VERSION}.json", STATE / f"uploader-v{VERSION}", [
        ("jetstreamer-r2", members["jetstreamer-r2"], 0o555),
        ("RESUME_PLAN.json", PLAN, 0o444), ("LINK_RESULT.json", result, 0o444),
        ("UPLOADER_RETRY_EXIT.json", exit_pin, 0o444), ("STATUS_TOOL_QA.json", status, 0o444),
    ])
    return {"terminal": exit_pin, "status_test": status, "uploader_plan": uploader_plan}


def deployment_plan(path, destination, members):
    return save(path, dict(schema="jetstreamer-sealed-deployment-plan-v1",
        destination=str(destination), members=[
            {"name": name, "source": ref["path"], "sha256": ref["sha256"], "mode": mode}
            for name, ref, mode in members
        ]))


def build_operator(out):
    previous = checked(TOOLCHAIN, uid=0)
    plan = read_plan()
    certified = {entry["path"]: entry["sha256"] for entry in plan["cached_members"] + plan["tool_inputs"]}
    inputs = [previous[0], *(entry.split("=", 1)[1] for entry in previous if entry.endswith(".rlib"))]
    pins = [reference(path) for path in inputs]
    need(all(pin["sha256"] == certified.get(pin["path"]) for pin in pins),
         "native admission toolchain inputs differ from retained audited cache")
    source = git(REPO, "rev-parse", "HEAD").decode().strip()
    linked = (HERE.parent / "custody.rs", *(HERE / name for name in
              ("main.rs", "lifecycle.rs", "price.rs", "profile146.rs", "relink146.rs")))
    sources = [reference(path, source=True) for path in linked]
    for path, pin in zip(linked, sources, strict=True):
        need(sha256(git(REPO, "show", f"{source}:{path.relative_to(REPO)}")).hexdigest() == pin["sha256"],
             "uncommitted native admission source " + str(path))
    new_directory(out)
    base = previous[:-4] + ["--cfg", f"publication_epoch146_relink_v{VERSION}", str(HERE / "main.rs")]
    release = [*base, f"--emit=dep-info={out / 'publication.d'},link", "-o", str(out / "publication")]
    fixture = [*base, "--test", "-o", str(out / "publication-tests")]
    command(*release, timeout=90)
    command(*fixture, timeout=90)
    tests = command(out / "publication-tests", "--test-threads=1", timeout=90)
    need(sources == [reference(path, source=True) for path in linked]
         and pins == [reference(path) for path in inputs]
         and git(REPO, "rev-parse", "HEAD").decode().strip() == source,
         "native operator build sources or cached inputs changed")
    need(qualified_log(tests) and "exact_link_unit_and_result_are_required ... ok" in tests,
         f"epoch 146 v{VERSION} native release fixture did not pass")
    op = reference(out / "publication")
    evidence = save(out / "BUILD.json", dict(source=source, inputs=pins, sources=sources,
         commands={"release":release,"tests":fixture}, binary=op,
         depfile=reference(out / "publication.d"), tests=tests, publication_authorized=False))
    proposed = deployment_plan(out / f"ADMISSION_DEPLOYMENT_PLAN_V{VERSION}.json", STATE / f"admission-tools-v{VERSION}",
                               [("publication", op, 0o555), ("BUILD.json", evidence, 0o444)])
    return {"build": evidence, "operator_plan": proposed}


def registration(out):
    branch_check(read_plan())
    operator = reference(STATE / f"admission-tools-v{VERSION}/deployment-seal-receipt.json", uid=0)
    binary = reference(enrollment.shared.sealed_member(operator, "publication"), uid=0)
    uploader = reference(STATE / f"uploader-v{VERSION}/deployment-seal-receipt.json", uid=0)
    status = reference(enrollment.shared.sealed_member(uploader, "STATUS_TOOL_QA.json"), uid=0)
    test = checked(status, uid=0)
    tool = reference(enrollment.shared.sealed_member(uploader, "jetstreamer-r2"), uid=0)
    need(test["epoch"] == 146 and test["revision"] == SOURCE
         and test["native_binary"]["sha256"] == tool["sha256"]
         and test["archive_mutations"] is False and test["status_mutations"] is False
         and test["publication_authorized"] is False, "sealed status mapper lacks exact read-only QA")
    layout = json.loads(command(binary["path"], "check-layout", timeout=90))
    owner = json.loads(command(binary["path"], "inspect-owner"))
    need(layout["archive"]["bytes"] == enrollment.ARCHIVE_SIZE
         and layout["archive"]["sha256"] == enrollment.ARCHIVE_SHA and layout["uploader_argv"][0] == tool["path"]
         and layout["publication_authorized"] is False
         and owner["operator"] == operator and owner["owner"]["phase"] == "reserved",
         "different verified archive, publisher or sealed operator")
    new_directory(out)
    layout_pin = save(out / "NATIVE_LAYOUT.json", layout)
    reg = save(out / "REGISTRATION.json", dict(
        operator=operator, operator_binary=binary,
        verified_inputs=reference(STATE / "CURRENT_READER_PLAN.json", uid=0),
        verified_scan=reference(RUNTIME / ("epoch146-full-local-admission-20261126-v1/"
                                         "current-reader-verification-v2/FULL_POH_COMPLETE.json"), uid=0),
        status_tool=uploader, status_qualification=status,
    ))
    return {"registration": reg, "layout": layout_pin}


def check_enrollment(registration_path, out):
    registration_pin = reference(registration_path, uid=0)
    reg = checked(registration_pin, uid=0)
    for name in ("operator", "operator_binary", "verified_inputs", "verified_scan", "status_tool",
                 "status_qualification"):
        need(reference(reg[name]["path"], uid=0) == reg[name], "changed registration member " + name)
    version = Path(reg["operator"]["path"]).parent.name
    need(version in ("admission-tools-v6", f"admission-tools-v{VERSION}"), "foreign epoch 146 operator")
    if not version.endswith("v6"):
        native = json.loads(command(reg["operator_binary"]["path"], "check-layout", timeout=90))
        need(native["archive"]["bytes"] == enrollment.ARCHIVE_SIZE
             and native["archive"]["sha256"] == enrollment.ARCHIVE_SHA,
             "native layout switched the verified epoch 146 archive")
    parent, owner = enrollment.shared.current()
    head = enrollment.shared.latest_fleet()
    fleet = checked(head, uid=0)
    epoch, = (item for item in fleet["epochs"] if item["epoch"] == 146)
    need(epoch["inventory_state"] == "missing" and epoch["no_live_producer_claimed"],
         "local archive or authenticated missing inventory no longer matches")
    revision = git(REPO, "rev-parse", "HEAD").decode().strip()
    pnew, prices = enrollment.derive_provider(parent, reg, revision)
    wnew, writers = enrollment.derive_writer(owner, reg, revision, price_parent=parent)
    for destination, files in ((pnew, prices), (wnew, writers)):
        need(not destination.exists(), "candidate version is already issued")
        for name, (raw, _) in files.items():
            if name.endswith(".py"):
                compile(raw, str(destination / name), "exec")
    need(json.loads(prices["SOURCE.json"][0])["publication146"] == reg
         and json.loads(writers["SOURCE.json"][0])["publication146"] == reg
         and enrollment.shared.current() == (parent, owner)
         and enrollment.shared.latest_fleet() == head,
         "provider, writer, or fleet changed during enrollment derivation")
    new_directory(out)
    document = {
        "registration":registration_pin, "phase":"last-known-v6-derivation" if version.endswith("v6") else f"v{VERSION}-derivation",
        "revision":revision, "fleet":head, "provider":parent, "writer":owner,
        "production_started":False, "publication_authorized":False,
    }
    for label, destination, files in (("provider", pnew, prices), ("writer", wnew, writers)):
        directory = out / label
        directory.mkdir(mode=0o700)
        members = []
        for name, (raw, mode) in sorted(files.items()):
            (directory / name).write_bytes(raw)
            members.append(dict(name=name, sha256=sha256(raw).hexdigest(), mode=oct(mode)))
        document[label + "_candidate"] = dict(path=str(directory), destination=str(destination), members=members)
    return {"enrollment_check": save(out / "DERIVATION.json", document)}


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    releases = parser.add_mutually_exclusive_group()
    for version in RELEASE_DIGESTS:
        releases.add_argument(f"--v{version}", action="store_const", const=version, dest="release")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("check")
    collect = actions.add_parser("collect")
    collect.add_argument("booking", type=Path)
    collect.add_argument("invocation")
    collect.add_argument("output", type=Path)
    for name in ("build-operator", "registration"):
        actions.add_parser(name).add_argument("output", type=Path)
    enrollment_check = actions.add_parser("enrollment-check")
    enrollment_check.add_argument("registration", type=Path)
    enrollment_check.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.release:
        select_release(args.release)
    if args.action == "check":
        plan = read_plan()
        value = dict(plan=PLAN, source=SOURCE, current=branch_check(plan), unit=UNIT,
                     result_available=(OUTPUT / "LINK_RESULT.json").is_file(), publication_authorized=False)
    elif args.action == "collect":
        value = close_relink(args.booking, args.invocation, args.output)
    elif args.action == "build-operator":
        value = build_operator(args.output)
    elif args.action == "registration":
        value = registration(args.output)
    else:
        value = check_enrollment(args.registration, args.output)
    print(json.dumps(value, indent=2))


if __name__ == "__main__":
    main()
