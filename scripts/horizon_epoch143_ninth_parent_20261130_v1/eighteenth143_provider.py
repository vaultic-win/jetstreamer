"""Enroll the sealed epoch 143 compiler after its seventeenth replay drains."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seventeenth143_provider as previous
from sixth143_compiler import member
import eighteenth143_compiler as compiler

intake, BASE = compiler.intake, compiler.BASE
need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
prior, one = previous.prior, previous.one
SCHEMA = "horizon-143-private-eighteenth-compiler-census-v1"
CENSUS = "5c1fc8b178f65ba94c1bba43990cca80d5bc206de162d11d995f84246159a7d6"
ROOM = "4b067bda7b9ee2bb2738deba82d8cd8823756c6615740d8d9a2f71bfb501c42c"
REPLAY_ACCOUNT = '''    whole = seventeenth_price["account"](whole, base["native"]["raw"]["seventeenth_hourly_143_owner"],
                                         seventeenth_owner["native"](), seventeenth143, seventeenth_owner)'''
COMPILER_ACCOUNT = '''    compiler = runpy.run_path(str(Path(__file__).with_name("eighteenth143_compiler_census.py")))["current"]()
    room = runpy.run_path(str(Path(__file__).with_name("eighteenth143_room.py")))
    whole = room["account"](whole, compiler, third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143 or tenth143 or eleventh143 or twelfth143 or thirteenth143 or fourteenth143 or fifteenth143 or sixteenth143 or seventeenth143)'''
VERIFICATION_WRITES = '''    verification = whole.get("private_verification170")
    if verification is not None:
        need("private_verification170" not in writes and verification["evidence_bytes"] == 16 << 20
             and verification["archive_growth_bytes"] == verification["resource_credit_bytes"] == 0,
             "different epoch 170 physical evidence booking")
        writes["private_verification170"] = verification["evidence_bytes"]
'''


def descriptor():
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    operator = reference(compiler.DEST / "deployment-seal-receipt.json")
    files, details = compiler.controls()
    need(proof["package"] == operator and all(proof[key] == value for key, value in details.items())
         and all(member(operator, name) == body for name, body in files.items()),
         "different sealed eighteenth compiler or snapshot custody")
    return dict(schema=SCHEMA, operator=operator, script=reference(compiler.DEST / "build.sh")), proof["inputs"]


def templates(census, room, scope, inputs):
    need(sha256(census).hexdigest() == CENSUS and sha256(room).hexdigest() == ROOM,
         "different seventeenth compiler census or reservation template")
    old = read(compiler.PRIOR_INPUTS)
    census = census.decode().replace("seventeenth143_", "eighteenth143_").replace(
        "horizon-143-seventeenth-parent-", "horizon-143-eighteenth-parent-")
    for before, after in (
        (previous.BASE.name, BASE.name),
        (old["source_revision"], compiler.recipe.REVISION),
        (old["inputs"]["bootstrap"]["sha256"], inputs["bootstrap"]["sha256"]),
        (old["inputs"]["predecessor"]["sha256"], inputs["predecessor"]["sha256"]),
        (previous.SCHEMA, SCHEMA),
    ):
        census = one(census, before, after)

    room = room.decode()
    before_exit, after_exit = previous.compiler.recipe.PRIOR_EXIT, compiler.recipe.PRIOR_EXIT
    for before, after in (
        (str(previous.BASE), str(BASE)),
        (previous.intake.READER.invocation, intake.READER.invocation),
        (previous.intake.ACTOR["sha256"], intake.ACTOR["sha256"]),
        (compiler.PRIOR["sha256"], scope["operator"]["sha256"]),
        (repr(Path(before_exit["path"]).parents[2].name), repr(previous.BASE.name)),
        (Path(before_exit["path"]).parent.name, Path(after_exit["path"]).parent.name),
        (before_exit["sha256"], after_exit["sha256"]),
        (previous.intake.UNIT, intake.UNIT),
    ):
        room = one(room, before, after)
    replacements = {
        "seventeenth143_compiler_accounting": "eighteenth143_compiler_accounting",
        "sixteenth143_compiler_accounting": "seventeenth143_compiler_accounting",
        "sixteenth_hourly_143_accounting": "seventeenth_hourly_143_accounting",
        "seventeenth143_future_image": "eighteenth143_future_image",
        '["seventeenth143_compiler"]': '["eighteenth143_compiler"]',
    }
    room = re.sub("|".join(map(re.escape, replacements)), lambda match: replacements[match[0]], room)
    mark = '    writes = c["named_writes"](whole)\n'
    room = one(room, mark, mark + VERIFICATION_WRITES)
    return census.encode(), room.encode()


def derive(parent, revision, scope, inputs):
    folder = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", folder.name)[1])
    target = folder.with_name(f"issued-price-v{version+1}")
    source = prior.members(parent)
    need("eighteenth143_room.py" not in source, "the eighteenth compiler is already enrolled")
    census, room = templates(source["seventeenth143_compiler_census.py"][0], source["seventeenth143_room.py"][0],
                             scope, inputs)
    out = {name: (body.replace(bytes(folder), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in source.items() if name != "SHA256SUMS"}
    out["eighteenth143_compiler_census.py"] = census, 0o444
    out["eighteenth143_room.py"] = room, 0o444
    out["eighteenth143_compiler_registration.json"] = (json.dumps(scope, sort_keys=True, indent=2) + "\n").encode(), 0o444

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    mark = "'seventeenth143_room.py'"
    edit("capacity.py", mark, mark + ",'eighteenth143_compiler_census.py','eighteenth143_compiler_registration.json','eighteenth143_room.py'")
    mark = "def seventeenth143_compiler_roster(seconds=7200):"
    edit("capacity.py", mark, '''def eighteenth143_compiler_roster(seconds=7200):
    whole = complete_roster(False, active143_for_retry=True)
    compiler = runpy.run_path(str(Path(__file__).with_name("eighteenth143_room.py")))
    room = compiler["reservation"](whole, seconds)
    return dict(fleet=whole["fleet"], writer=whole["writer"], package=whole["package"],
                compiler=whole["eighteenth143_compiler_accounting"], room=room, operator=compiler["OPERATOR"])


''' + mark)
    edit("capacity.py", REPLAY_ACCOUNT, REPLAY_ACCOUNT + "\n" + COMPILER_ACCOUNT)
    mark = '    need(sum(bool(owner) for owner in (compiler,sixth,seventh,eighth,ninth,tenth,eleventh,twelfth,thirteenth,fourteenth,fifteenth,sixteenth,seventeenth)) <= 1, "overlapping epoch 143 compiler bookings")'
    edit("idle143_compute_return.py", mark,
         '    eighteenth = runpy.run_path(str(Path(__file__).with_name("eighteenth143_compiler_census.py")))["current"]()\n'
         + mark.replace("sixteenth,seventeenth", "sixteenth,seventeenth,eighteenth"))
    mark = "compiler=compiler or sixth or seventh or eighth or ninth or tenth or eleventh or twelfth or thirteenth or fourteenth or fifteenth or sixteenth or seventeenth)"
    edit("idle143_compute_return.py", mark, mark.removesuffix(")") + " or eighteenth)")
    edit("idle143_compute_return.py", "seventeenth143_compiler=seventeenth)",
         "seventeenth143_compiler=seventeenth, eighteenth143_compiler=eighteenth)")

    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, eighteenth143_compiler_registration=scope)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out


def deploy(parent, revision, workspace, scope, inputs, expected=None):
    target, files = derive(parent, revision, scope, inputs)
    signature = prior.signature(files)
    need(expected is None or signature == expected, "the live compiler price differs from qualification")
    directory = workspace / ("eighteenth-compiler-" + target.name + "-" + revision + "-" + parent["sha256"][:12])
    staged = prior.persist_members(directory, files, Path(parent["path"]).parent)
    seal = intake.shared.seal(target, staged, directory / "PLAN.json")
    need(prior.signature(prior.members(seal)) == signature, "different installed compiler price")
    return seal, signature


def qualify(parent, writer, revision, scope, inputs):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use private fixture mounts")
    scratch = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,nodev,nosuid,mode=0700", "tmpfs", scratch], check=True)
    prior.overlay(scratch, Path(parent["path"]).parent.parent)
    package, signature = deploy(parent, revision, scratch, scope, inputs)
    module = Path(package["path"]).with_name("capacity.py")
    code = 'import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])["eighteenth143_compiler_roster"](7200)))'
    quote = json.loads(subprocess.check_output([sys.executable, "-IB", "-c", code, str(module)], text=True))
    room = quote["room"]
    need(quote["package"] == package and quote["fleet"] == prior.head() and quote["writer"] == writer
         and quote["operator"] == scope["operator"] and not quote["compiler"]["active"]
         and room["original_actor"]["iid"] == intake.READER.invocation and room["prior_compiler"] == compiler.recipe.PRIOR_EXIT
         and (room["booked_ram"], room["booked_cpu_micros"], room["inherited_output_bytes"]) == (6 << 30, 1_000_000, 256 << 20)
         and room["fits"] == (room["preceding_drained"] and min(room["ram_margin"], room["home_margin"]) >= 0),
         "different current roster or eighteenth compiler booking")
    fixture = previous.previous.previous.native.native_fixture(scope, census_path=module.with_name("eighteenth143_compiler_census.py"),
                  actual_image=previous.BASE / "parent-build-v1/compiler.ext4",
                  input_fixture=dict(source=str(compiler.SOURCE), inputs=inputs))
    need(fixture["passed"], "eighteenth compiler namespace qualification failed")
    return save(BASE / f"EIGHTEENTH_COMPILER_PROVIDER_QA_{time.time_ns()}.json",
                dict(revision=revision, parent=parent, writer=writer, scope=scope, members=signature,
                     package=package, quote=quote, native_fixture=fixture, producer_started=False))


def main(mode, receipt):
    scope, inputs = descriptor()
    repo = Path(__file__).resolve().parents[2]
    revision = intake.shared.git(repo, "rev-parse", "HEAD").decode().strip()
    if mode != "check":
        intake.previous.published_source(__file__, compiler.__file__, previous.__file__)
    _, _, parent, _, writer, _, _ = prior.shared.current()
    if mode == "check":
        target, files = derive(parent, revision, scope, inputs)
        return dict(target=str(target), members=len(files), parent=parent)
    if mode == "qualify":
        return qualify(parent, writer, revision, scope, inputs)
    if mode == "workspace":
        return previous.previous.previous.workspace.provision(base=BASE, dest=compiler.DEST, source=compiler.SOURCE,
                 image=BASE / "parent-build-v1/compiler.ext4", operator=scope["operator"], ordinal="eighteenth")
    pin = dict(zip(("path", "sha256"), receipt, strict=True))
    path = Path(pin["path"])
    need(path.parent == BASE and re.fullmatch(r"EIGHTEENTH_COMPILER_PROVIDER_QA_[0-9]+\.json", path.name)
         and prior.frozen(path) == pin, "different compiler qualification receipt")
    qualified = read(pin)
    need(qualified["revision"] == revision and qualified["scope"] == scope
         and not qualified["producer_started"] and qualified["native_fixture"]["passed"]
         and qualified["quote"]["room"]["fits"], "the exact compiler quote or fixture did not pass")
    with prior.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _, _, active, _, live, _, _ = prior.shared.current()
        need(live == qualified["writer"] and qualified["quote"]["fleet"] == prior.head()
             and (active == qualified["parent"] or active["path"] == qualified["package"]["path"]
                  and prior.signature(prior.members(active)) == qualified["members"]),
             "the provider, writer or fleet advanced")
        return deploy(qualified["parent"], revision, BASE, scope, inputs, qualified["members"])[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "qualify", "issue", "workspace"))
    parser.add_argument("receipt", nargs="*")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    os.umask(0o077)
    print(json.dumps(main(args.mode, args.receipt), sort_keys=True), flush=True)
