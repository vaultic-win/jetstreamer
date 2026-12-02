"""Enroll the fourteenth epoch 143 compiler after the thirteenth replay drains."""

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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fourteenth143_compiler as compiler
import fourteenth143_prefix as intake
import thirteenth143_provider as previous

prior, native, workspace, one = previous.prior, previous.native, previous.workspace, previous.one
shared, BASE = intake.shared, intake.BASE
need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
CENSUS = "015596b2d2c93a0eba46444f21759dd5ba0db2d897c30b81022097055edfb828"
ROOM = "b9f6ec3a52c69c441224218e0841701ff717e30006c2a401a05f290566e4a288"
SCHEMA = "horizon-143-private-fourteenth-compiler-census-v1"
THIRTEENTH_ACCOUNT = '''    whole = thirteenth_price["account"](priced, base["native"]["raw"]["thirteenth_hourly_143_owner"],
                                        thirteenth_owner["native"](), thirteenth143, thirteenth_owner)'''
FOURTEENTH_ACCOUNT = '''    compiler = runpy.run_path(str(Path(__file__).with_name("fourteenth143_compiler_census.py")))["current"]()
    room = runpy.run_path(str(Path(__file__).with_name("fourteenth143_room.py")))
    whole = room["account"](whole, compiler, third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143 or tenth143 or eleventh143 or twelfth143 or thirteenth143)
'''


def descriptor():
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    operator = reference(compiler.DEST / "deployment-seal-receipt.json")
    recipe_pin = reference(BASE / "parent-build-recipe-v1/deployment-seal-receipt.json")
    files, details = compiler.controls(recipe_pin=recipe_pin)
    need(proof["package"] == operator and all(proof[k] == v for k, v in details.items())
         and all(compiler.member(operator, name) == body for name, body in files.items()),
         "different sealed fourteenth compiler or snapshot custody")
    return dict(schema=SCHEMA, operator=operator, script=reference(compiler.DEST / "build.sh")), proof["inputs"]


def templates(census, room, scope, inputs):
    need(sha256(census).hexdigest() == CENSUS and sha256(room).hexdigest() == ROOM,
         "different thirteenth compiler census or reservation template")
    record = read(compiler.PRIOR_INPUTS)
    census = census.decode().replace("thirteenth143_", "fourteenth143_")
    census = census.replace("horizon-143-thirteenth-parent-", "horizon-143-fourteenth-parent-")
    for before, after in (
        (previous.BASE.name, BASE.name),
        (record["source_revision"], compiler.recipe.REVISION),
        (record["inputs"]["bootstrap"]["sha256"], inputs["bootstrap"]["sha256"]),
        (record["inputs"]["predecessor"]["sha256"], inputs["predecessor"]["sha256"]),
        ("horizon-143-private-thirteenth-compiler-census-v1", SCHEMA),
    ):
        census = one(census, before, after)
    room = room.decode()
    before_exit = previous.compiler.recipe.PRIOR_EXIT
    after_exit = compiler.recipe.PRIOR_EXIT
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
        "thirteenth143_compiler_accounting": "fourteenth143_compiler_accounting",
        "twelfth143_compiler_accounting": "thirteenth143_compiler_accounting",
        "twelfth_hourly_143_accounting": "thirteenth_hourly_143_accounting",
        "thirteenth143_future_image": "fourteenth143_future_image",
        '["thirteenth143_compiler"]': '["fourteenth143_compiler"]',
    }
    room = re.sub("|".join(map(re.escape, replacements)), lambda match: replacements[match[0]], room)
    return census.encode(), room.encode()


def derive(parent, revision, scope, inputs):
    folder = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", folder.name)[1])
    target = folder.with_name(f"issued-price-v{version+1}")
    source = prior.members(parent)
    need("fourteenth143_room.py" not in source, "the fourteenth compiler was already enrolled")
    census, room = templates(source["thirteenth143_compiler_census.py"][0], source["thirteenth143_room.py"][0],
                             scope, inputs)
    out = {name: (body.replace(bytes(folder), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in source.items() if name != "SHA256SUMS"}
    out["fourteenth143_compiler_census.py"] = census, 0o444
    out["fourteenth143_room.py"] = room, 0o444
    out["fourteenth143_compiler_registration.json"] = (json.dumps(scope, sort_keys=True, indent=2) + "\n").encode(), 0o444

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    marker = "'thirteenth143_room.py'"
    edit("capacity.py", marker, marker + ",'fourteenth143_compiler_census.py','fourteenth143_compiler_registration.json','fourteenth143_room.py'")
    marker = "def thirteenth143_compiler_roster(seconds=7200):"
    edit("capacity.py", marker, '''def fourteenth143_compiler_roster(seconds=7200):
    whole = complete_roster(False, active143_for_retry=True)
    compiler = runpy.run_path(str(Path(__file__).with_name("fourteenth143_room.py")))
    room = compiler["reservation"](whole, seconds)
    return dict(fleet=whole["fleet"], writer=whole["writer"], package=whole["package"],
                compiler=whole["fourteenth143_compiler_accounting"], room=room, operator=compiler["OPERATOR"])


''' + marker)
    edit("capacity.py", THIRTEENTH_ACCOUNT, THIRTEENTH_ACCOUNT + "\n" + FOURTEENTH_ACCOUNT)
    marker = '    need(sum(bool(owner) for owner in (compiler,sixth,seventh,eighth,ninth,tenth,eleventh,twelfth,thirteenth)) <= 1, "overlapping epoch 143 compiler bookings")'
    edit("idle143_compute_return.py", marker,
         '    fourteenth = runpy.run_path(str(Path(__file__).with_name("fourteenth143_compiler_census.py")))["current"]()\n'
         + marker.replace("twelfth,thirteenth", "twelfth,thirteenth,fourteenth"))
    edit("idle143_compute_return.py", "compiler=compiler or sixth or seventh or eighth or ninth or tenth or eleventh or twelfth or thirteenth)",
         "compiler=compiler or sixth or seventh or eighth or ninth or tenth or eleventh or twelfth or thirteenth or fourteenth)")
    edit("idle143_compute_return.py", "thirteenth143_compiler=thirteenth)",
         "thirteenth143_compiler=thirteenth, fourteenth143_compiler=fourteenth)")
    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, fourteenth143_compiler_registration=scope)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out


def deploy(parent, revision, workspace_dir, scope, inputs, expected=None):
    target, files = derive(parent, revision, scope, inputs)
    signature = prior.signature(files)
    need(expected is None or signature == expected, "the live compiler price differs from qualification")
    directory = workspace_dir / ("fourteenth-compiler-" + target.name + "-" + revision + "-" + parent["sha256"][:12])
    staged = prior.persist_members(directory, files, Path(parent["path"]).parent)
    package = shared.seal(target, staged, directory / "PLAN.json")
    need(prior.signature(prior.members(package)) == signature, "different installed price")
    return package, signature


def qualify(parent, writer, revision, scope, inputs):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use private fixture mounts")
    scratch = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,nodev,nosuid,mode=0700", "tmpfs", str(scratch)], check=True)
    prior.overlay(scratch, Path(parent["path"]).parent.parent)
    package, signature = deploy(parent, revision, scratch, scope, inputs)
    module = Path(package["path"]).with_name("capacity.py")
    code = 'import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])["fourteenth143_compiler_roster"](7200)))'
    quote = json.loads(subprocess.check_output([sys.executable, "-IB", "-c", code, str(module)], text=True))
    room = quote["room"]
    need(quote["package"] == package and quote["fleet"] == prior.head() and quote["writer"] == writer
         and quote["operator"] == scope["operator"] and not quote["compiler"]["active"]
         and room["original_actor"]["iid"] == intake.READER.invocation and room["prior_compiler"] == compiler.recipe.PRIOR_EXIT
         and room["booked_ram"] == 6 << 30 and room["booked_cpu_micros"] == 1_000_000
         and room["inherited_output_bytes"] == 256 << 20
         and room["fits"] == (room["preceding_drained"] and min(room["ram_margin"], room["home_margin"]) >= 0),
         "different current roster or fourteenth native compiler booking")
    fixture = native.native_fixture(scope, census_path=module.with_name("fourteenth143_compiler_census.py"),
                                    actual_image=previous.BASE / "parent-build-v1/compiler.ext4",
                                    input_fixture=dict(source=str(compiler.SOURCE), inputs=inputs))
    need(fixture["passed"], "fourteenth compiler namespace qualification failed")
    return save(BASE / f"FOURTEENTH_COMPILER_PROVIDER_QA_{time.time_ns()}.json",
                dict(revision=revision, parent=parent, writer=writer, scope=scope, members=signature,
                     package=package, quote=quote, native_fixture=fixture, producer_started=False))


def main(mode, receipt):
    scope, inputs = descriptor()
    intake.previous.published_source(__file__, compiler.__file__, previous.__file__, native.__file__)
    if mode == "workspace":
        return workspace.provision(base=BASE, dest=compiler.DEST, source=compiler.SOURCE,
                                   image=BASE / "parent-build-v1/compiler.ext4",
                                   operator=scope["operator"], ordinal="fourteenth")
    _, _, parent, _, writer, _, _ = prior.shared.current()
    revision = shared.git(HERE.parents[1], "rev-parse", "HEAD").decode().strip()
    if mode == "qualify":
        return qualify(parent, writer, revision, scope, inputs)
    pin = dict(zip(("path", "sha256"), receipt, strict=True))
    path = Path(pin["path"])
    need(path.parent == BASE and re.fullmatch(r"FOURTEENTH_COMPILER_PROVIDER_QA_[0-9]+\.json", path.name)
         and prior.frozen(path) == pin, "different compiler qualification receipt")
    qualified = read(pin)
    need(qualified["revision"] == revision and qualified["scope"] == scope
         and not qualified["producer_started"] and qualified["native_fixture"]["passed"]
         and qualified["quote"]["room"]["fits"], "different exact fitting compiler quote or fixture")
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
    parser.add_argument("mode", choices=("qualify", "issue", "workspace"))
    parser.add_argument("receipt", nargs="*")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    os.umask(0o077)
    print(json.dumps(main(args.mode, args.receipt), sort_keys=True), flush=True)
