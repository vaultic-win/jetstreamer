"""Enroll the thirteenth epoch 143 node compiler in the shared capacity ledger."""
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
import twelfth143_provider as previous
import thirteenth143_compiler as compiler
import thirteenth143_prefix as intake

prior, native, workspace, one = previous.prior, previous.native, previous.workspace, previous.one
shared, BASE = intake.shared, intake.BASE
need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
CENSUS = "dd943e44c03807e6261ebee67ea9010fb0f04099833962e0243e705b9a036660"
ROOM = "e5b9975581b696da17213b5ce5c730ddd1b140e009a89ff797107a74d3f7bfc4"
COMPILER_ACCOUNT = '''    compiler = runpy.run_path(str(Path(__file__).with_name("thirteenth143_compiler_census.py")))["current"]()
    room = runpy.run_path(str(Path(__file__).with_name("thirteenth143_room.py")))
    priced = room["account"](priced, compiler, third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143 or tenth143 or eleventh143 or twelfth143)
'''
TWELFTH_RETURN = '''    return twelfth_price["account"](priced, base["native"]["raw"]["twelfth_hourly_143_owner"],
                                    twelfth_owner["native"](), twelfth143, twelfth_owner)'''


def account_after_twelfth(source):
    # The compiler's live-owner check consumes the exact twelfth replay's
    # drained allocation. Allocate that row before checking compiler overlap.
    replay = TWELFTH_RETURN.replace("return", "priced =", 1)
    return one(source, TWELFTH_RETURN, replay + "\n" + COMPILER_ACCOUNT + "    return priced")


def descriptor():
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    operator = reference(compiler.DEST / "deployment-seal-receipt.json")
    files, details = compiler.controls()
    need(proof["package"] == operator and all(proof[k] == v for k, v in details.items())
         and all(compiler.member(operator, name) == body for name, body in files.items()),
         "different sealed compiler or snapshot custody")
    scope = dict(schema="horizon-143-private-thirteenth-compiler-census-v1",
                 operator=operator, script=reference(compiler.DEST / "build.sh"))
    return scope, proof["inputs"]


def derive(parent, revision, scope, inputs):
    folder = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", folder.name)[1])
    target = folder.with_name(f"issued-price-v{version+1}")
    source = prior.members(parent)
    need("thirteenth143_room.py" not in source, "the thirteenth compiler was already enrolled")
    census = source["twelfth143_compiler_census.py"][0]
    room = source["twelfth143_room.py"][0]
    need(sha256(census).hexdigest() == CENSUS and sha256(room).hexdigest() == ROOM,
         "different twelfth compiler census or reservation template")
    census = census.decode().replace("twelfth143_", "thirteenth143_").replace("horizon-143-twelfth-parent-", "horizon-143-thirteenth-parent-")
    for before, after in (
        (previous.BASE.name, BASE.name),
        (previous.compiler.recipe.REVISION, compiler.recipe.REVISION),
        ("4ce9f6735b1c96eaf8abdb7010a3a06e67315d54bab7666de978501a46bf71be", inputs["bootstrap"]["sha256"]),
        (reference(previous.intake.READER.acceptance)["sha256"], inputs["predecessor"]["sha256"]),
        ("horizon-143-private-twelfth-compiler-census-v1", scope["schema"]),
    ):
        census = one(census, before, after)
    room = room.decode()
    for before, after in (
        (str(previous.BASE), str(BASE)),
        (previous.intake.READER.invocation, intake.READER.invocation),
        (previous.intake.ACTOR["sha256"], intake.ACTOR["sha256"]),
        (compiler.PRIOR["sha256"], scope["operator"]["sha256"]),
        (repr(Path(previous.compiler.recipe.PRIOR_EXIT["path"]).parents[2].name), repr(previous.BASE.name)),
        (Path(previous.compiler.recipe.PRIOR_EXIT["path"]).parent.name, Path(compiler.recipe.PRIOR_EXIT["path"]).parent.name),
        (previous.compiler.recipe.PRIOR_EXIT["sha256"], compiler.recipe.PRIOR_EXIT["sha256"]),
        (previous.intake.UNIT, intake.UNIT),
    ):
        room = one(room, before, after)
    replacements = {
        "twelfth143_compiler_accounting": "thirteenth143_compiler_accounting",
        "eleventh143_compiler_accounting": "twelfth143_compiler_accounting",
        "eleventh_hourly_143_accounting": "twelfth_hourly_143_accounting",
        "twelfth143_future_image": "thirteenth143_future_image",
        '["twelfth143_compiler"]': '["thirteenth143_compiler"]',
    }
    room = re.sub("|".join(re.escape(k) for k in replacements), lambda match: replacements[match[0]], room)
    out = {k: (data.replace(bytes(folder), bytes(target)) if k.endswith(".py") else data, mode)
           for k, (data, mode) in source.items() if k != "SHA256SUMS"}
    out["thirteenth143_compiler_census.py"] = census.encode(), 0o444
    out["thirteenth143_room.py"] = room.encode(), 0o444
    out["thirteenth143_compiler_registration.json"] = (json.dumps(scope, sort_keys=True, indent=2) + "\n").encode(), 0o444

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    marker = "'twelfth143_room.py'"
    edit("capacity.py", marker, marker + ",'thirteenth143_compiler_census.py','thirteenth143_compiler_registration.json','thirteenth143_room.py'")
    marker = "def twelfth143_compiler_roster(seconds=7200):"
    edit("capacity.py", marker, '''def thirteenth143_compiler_roster(seconds=7200):
    whole = complete_roster(False, active143_for_retry=True)
    compiler = runpy.run_path(str(Path(__file__).with_name("thirteenth143_room.py")))
    room = compiler["reservation"](whole, seconds)
    return dict(fleet=whole["fleet"], writer=whole["writer"], package=whole["package"],
                compiler=whole["thirteenth143_compiler_accounting"], room=room, operator=compiler["OPERATOR"])


''' + marker)
    capacity, mode = out["capacity.py"]
    out["capacity.py"] = account_after_twelfth(capacity.decode()).encode(), mode
    marker = '    need(sum(bool(owner) for owner in (compiler,sixth,seventh,eighth,ninth,tenth,eleventh,twelfth)) <= 1, "overlapping epoch 143 compiler bookings")'
    edit("idle143_compute_return.py", marker,
         '    thirteenth = runpy.run_path(str(Path(__file__).with_name("thirteenth143_compiler_census.py")))["current"]()\n'
         + marker.replace("eleventh,twelfth", "eleventh,twelfth,thirteenth"))
    edit("idle143_compute_return.py", "compiler=compiler or sixth or seventh or eighth or ninth or tenth or eleventh or twelfth)",
         "compiler=compiler or sixth or seventh or eighth or ninth or tenth or eleventh or twelfth or thirteenth)")
    edit("idle143_compute_return.py", "eleventh143_compiler=eleventh, twelfth143_compiler=twelfth)",
         "eleventh143_compiler=eleventh, twelfth143_compiler=twelfth, thirteenth143_compiler=thirteenth)")
    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, thirteenth143_compiler_registration=scope)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out


def deploy(parent, revision, workspace_dir, scope, inputs, expected=None):
    target, files = derive(parent, revision, scope, inputs)
    signature = prior.signature(files)
    need(expected is None or signature == expected, "the live compiler price differs from qualification")
    directory = workspace_dir / ("thirteenth-compiler-" + target.name + "-" + revision + "-" + parent["sha256"][:12])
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
    code = 'import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])["thirteenth143_compiler_roster"](7200)))'
    quote = json.loads(subprocess.check_output([sys.executable, "-IB", "-c", code, str(module)], text=True))
    room = quote["room"]
    need(quote["package"] == package and quote["fleet"] == prior.head() and quote["writer"] == writer
         and quote["operator"] == scope["operator"] and not quote["compiler"]["active"]
         and room["original_actor"]["iid"] == intake.READER.invocation and room["prior_compiler"] == compiler.recipe.PRIOR_EXIT
         and room["booked_ram"] == 6 << 30 and room["booked_cpu_micros"] == 1_000_000
         and room["inherited_output_bytes"] == 256 << 20
         and room["fits"] == (room["preceding_drained"] and min(room["ram_margin"], room["home_margin"]) >= 0),
         "different current roster or thirteenth native compiler booking")
    fixture = native.native_fixture(scope, census_path=module.with_name("thirteenth143_compiler_census.py"),
                                    actual_image=previous.BASE / "parent-build-v1/compiler.ext4",
                                    input_fixture=dict(source=str(compiler.SOURCE), inputs=inputs))
    need(fixture["passed"], "thirteenth compiler namespace qualification failed")
    return save(BASE / f"THIRTEENTH_COMPILER_PROVIDER_QA_{time.time_ns()}.json",
                dict(revision=revision, parent=parent, writer=writer, scope=scope, members=signature,
                     package=package, quote=quote, native_fixture=fixture, producer_started=False))


def verified_revision():
    intake.previous.published_source(__file__, compiler.__file__, previous.__file__, native.__file__)
    return shared.git(HERE.parents[1], "rev-parse", "HEAD").decode().strip()


def main(mode, receipt):
    scope, inputs = descriptor()
    if mode == "workspace":
        return workspace.provision(base=BASE, dest=compiler.DEST, source=compiler.SOURCE,
                                   image=BASE / "parent-build-v1/compiler.ext4",
                                   operator=scope["operator"], ordinal="thirteenth")
    _, _, parent, _, writer, _, _ = prior.shared.current()
    if mode == "templates":
        target, files = derive(parent, "fixture", scope, inputs)
        return dict(target=str(target), members=len(files))
    revision = verified_revision()
    if mode == "qualify":
        return qualify(parent, writer, revision, scope, inputs)
    pin = dict(zip(("path", "sha256"), receipt, strict=True))
    path = Path(pin["path"])
    need(path.parent == BASE and re.fullmatch(r"THIRTEENTH_COMPILER_PROVIDER_QA_[0-9]+\.json", path.name)
         and prior.frozen(path) == pin, "different compiler qualification receipt")
    qualified = read(pin)
    need(qualified["revision"] == revision and qualified["scope"] == scope
         and not qualified["producer_started"] and qualified["native_fixture"]["passed"]
         and qualified["quote"]["room"]["fits"], "different exact fitting compiler quote or fixture")
    with prior.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _, _, active, _, live, _, _ = prior.shared.current()
        need(live == qualified["writer"] and (active == qualified["parent"]
             or active["path"] == qualified["package"]["path"]
             and prior.signature(prior.members(active)) == qualified["members"]),
             "the provider or writer advanced")
        return deploy(qualified["parent"], revision, BASE, scope, inputs, qualified["members"])[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("templates", "qualify", "issue", "workspace"))
    parser.add_argument("receipt", nargs="*")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the compiler receipt owner")
    os.umask(0o077)
    print(json.dumps(main(args.mode, args.receipt), sort_keys=True), flush=True)
