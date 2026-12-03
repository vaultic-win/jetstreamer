"""Enroll the sealed epoch 143 compiler after its eighteenth replay drains."""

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
import eighteenth143_provider as previous
from sixth143_compiler import member
import nineteenth143_compiler as compiler
from fifteenth143_compiler import controls_for

intake, BASE = compiler.intake, compiler.BASE
need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
prior, one = previous.prior, previous.one
SCHEMA = "horizon-143-private-nineteenth-compiler-census-v1"
TEMPLATE_PROVIDER = dict(
    path=str(intake.shared.RT / "epoch162-first-hourly-completion-20261127-v2/issued-price-v207/deployment-seal-receipt.json"),
    sha256="fc423afdb5f6dc43df5fd6aec6072dbb4808e74efa57911be35180f7e3af1dbf",
)
CENSUS = "b47001669aa4ab927cf95ae9fd9183b281534c0049e942527bd8ba4ca20cc218"
ROOM = "6b3f10ba8d7008a70b22a00820e1523ba2b0d7d944c61cd997708e2dd5751a4f"
REPLAY_ACCOUNT = '''    whole = eighteenth_price["account"](whole, base["native"]["raw"]["eighteenth_hourly_143_owner"],
                                         eighteenth_owner["native"](), eighteenth143, eighteenth_owner)'''
COMPILER_ACCOUNT = '''    compiler = runpy.run_path(str(Path(__file__).with_name("nineteenth143_compiler_census.py")))["current"]()
    room = runpy.run_path(str(Path(__file__).with_name("nineteenth143_room.py")))
    whole = room["account"](whole, compiler, third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143 or tenth143 or eleventh143 or twelfth143 or thirteenth143 or fourteenth143 or fifteenth143 or sixteenth143 or seventeenth143 or eighteenth143)'''


def descriptor():
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    operator = reference(compiler.DEST / "deployment-seal-receipt.json")
    recipe_pin = reference(BASE / "parent-build-recipe-v1/deployment-seal-receipt.json")
    files, details = controls_for(compiler, previous.compiler, compiler.SOURCE, recipe_pin)
    need(proof["package"] == operator and all(proof[key] == value for key, value in details.items())
         and all(member(operator, name) == body for name, body in files.items()),
         "different sealed nineteenth compiler or snapshot custody")
    return dict(schema=SCHEMA, operator=operator, script=reference(compiler.DEST / "build.sh")), proof["inputs"]


def templates(scope, inputs):
    source = prior.members(TEMPLATE_PROVIDER)
    census = source["eighteenth143_compiler_census.py"][0]
    room = source["eighteenth143_room.py"][0]
    need(sha256(census).hexdigest() == CENSUS and sha256(room).hexdigest() == ROOM,
         "different sealed eighteenth serial census or reservation template")
    old = read(compiler.PRIOR_INPUTS)
    census = census.decode().replace("eighteenth143_", "nineteenth143_").replace(
        "horizon-143-eighteenth-parent-", "horizon-143-nineteenth-parent-")
    for before, after in (
        (previous.BASE.name, BASE.name),
        (old["source_revision"], compiler.recipe.REVISION),
        (old["inputs"]["bootstrap"]["sha256"], inputs["bootstrap"]["sha256"]),
        (old["inputs"]["predecessor"]["sha256"], inputs["predecessor"]["sha256"]),
        (previous.SCHEMA, SCHEMA),
    ):
        census = one(census, before, after)

    room = room.decode()
    exit_definition, = re.finditer(r"^PRIOR = .+\nPRIOR_EXIT = .+\n[^\n]+", room, re.M)
    for before, after in (
        (str(previous.BASE), str(BASE)),
        (previous.intake.READER.invocation, intake.READER.invocation),
        (previous.intake.ACTOR["sha256"], intake.ACTOR["sha256"]),
        (compiler.PRIOR["sha256"], scope["operator"]["sha256"]),
        (previous.intake.UNIT, intake.UNIT),
    ):
        room = one(room, before, after)
    room = one(room, exit_definition[0], "PRIOR_EXIT = " + repr(compiler.recipe.PRIOR_EXIT))
    replacements = {
        "eighteenth143_compiler_accounting": "nineteenth143_compiler_accounting",
        "seventeenth143_compiler_accounting": "eighteenth143_compiler_accounting",
        "seventeenth_hourly_143_accounting": "eighteenth_hourly_143_accounting",
        "eighteenth143_future_image": "nineteenth143_future_image",
        '["eighteenth143_compiler"]': '["nineteenth143_compiler"]',
    }
    room = re.sub("|".join(map(re.escape, replacements)), lambda match: replacements[match[0]], room)
    mark = '    writes = c["named_writes"](whole)\n'
    room = one(room, mark, mark + previous.VERIFICATION_WRITES)
    return census.encode(), room.encode()


def derive(parent, revision, scope, inputs):
    folder = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", folder.name)[1])
    target = folder.with_name(f"issued-price-v{version+1}")
    source = prior.members(parent)
    need("nineteenth143_room.py" not in source and "eighteenth143_legacy_compiler_census.py" in source,
         "unexpected eighteenth or nineteenth compiler enrollment")
    census, room = templates(scope, inputs)
    out = {name: (body.replace(bytes(folder), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in source.items() if name != "SHA256SUMS"}
    out["nineteenth143_compiler_census.py"] = census, 0o444
    out["nineteenth143_room.py"] = room, 0o444
    out["nineteenth143_compiler_registration.json"] = (json.dumps(scope, sort_keys=True, indent=2) + "\n").encode(), 0o444

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    mark = "'eighteenth143_room.py'"
    edit("capacity.py", mark, mark + ",'nineteenth143_compiler_census.py','nineteenth143_compiler_registration.json','nineteenth143_room.py'")
    mark = "def eighteenth143_independent_compiler_roster(seconds=7200):"
    edit("capacity.py", mark, '''def nineteenth143_compiler_roster(seconds=7200):
    whole = complete_roster(False, active143_for_retry=True)
    compiler = runpy.run_path(str(Path(__file__).with_name("nineteenth143_room.py")))
    room = compiler["reservation"](whole, seconds)
    return dict(fleet=whole["fleet"], writer=whole["writer"], package=whole["package"],
                compiler=whole["nineteenth143_compiler_accounting"], room=room, operator=compiler["OPERATOR"])


''' + mark)
    edit("capacity.py", REPLAY_ACCOUNT, REPLAY_ACCOUNT + "\n" + COMPILER_ACCOUNT)
    mark = '    need(sum(bool(owner) for owner in (compiler,sixth,seventh,eighth,ninth,tenth,eleventh,twelfth,thirteenth,fourteenth,fifteenth,sixteenth,seventeenth,eighteenth)) <= 1, "overlapping epoch 143 compiler bookings")'
    edit("idle143_compute_return.py", mark,
         '    nineteenth = runpy.run_path(str(Path(__file__).with_name("nineteenth143_compiler_census.py")))["current"]()\n'
         + mark.replace("seventeenth,eighteenth", "seventeenth,eighteenth,nineteenth"))
    mark = "compiler=compiler or sixth or seventh or eighth or ninth or tenth or eleventh or twelfth or thirteenth or fourteenth or fifteenth or sixteenth or seventeenth or eighteenth)"
    edit("idle143_compute_return.py", mark, mark.removesuffix(")") + " or nineteenth)")
    edit("idle143_compute_return.py", "eighteenth143_compiler=eighteenth)",
         "eighteenth143_compiler=eighteenth, nineteenth143_compiler=nineteenth)")

    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, nineteenth143_compiler_registration=scope)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out


def deploy(parent, revision, workspace, scope, inputs, expected=None):
    target, files = derive(parent, revision, scope, inputs)
    signature = prior.signature(files)
    need(expected is None or signature == expected, "the live compiler price differs from qualification")
    directory = workspace / ("nineteenth-compiler-" + target.name + "-" + revision + "-" + parent["sha256"][:12])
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
    code = 'import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])["nineteenth143_compiler_roster"](7200)))'
    quote = json.loads(subprocess.check_output([sys.executable, "-IB", "-c", code, str(module)], text=True))
    room = quote["room"]
    need(quote["package"] == package and quote["fleet"] == prior.head() and quote["writer"] == writer
         and quote["operator"] == scope["operator"] and not quote["compiler"]["active"]
         and room["original_actor"]["iid"] == intake.READER.invocation and room["prior_compiler"] == compiler.recipe.PRIOR_EXIT
         and (room["booked_ram"], room["booked_cpu_micros"], room["inherited_output_bytes"]) == (6 << 30, 1_000_000, 256 << 20)
         and room["fits"] == (room["preceding_drained"] and min(room["ram_margin"], room["home_margin"]) >= 0),
         "different current roster or nineteenth compiler booking")
    fixture = previous.previous.previous.previous.native.native_fixture(scope, census_path=module.with_name("nineteenth143_compiler_census.py"),
                  actual_image=Path(compiler.recipe.PRIOR_EXIT["path"]).parents[1] / "compiler.ext4",
                  input_fixture=dict(source=str(compiler.SOURCE), inputs=inputs))
    need(fixture["passed"], "nineteenth compiler namespace qualification failed")
    return save(BASE / f"NINETEENTH_COMPILER_PROVIDER_QA_{time.time_ns()}.json",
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
        return previous.previous.previous.previous.workspace.provision(base=BASE, dest=compiler.DEST, source=compiler.SOURCE,
                 image=BASE / "parent-build-v1/compiler.ext4", operator=scope["operator"], ordinal="nineteenth")
    pin = dict(zip(("path", "sha256"), receipt, strict=True))
    path = Path(pin["path"])
    need(path.parent == BASE and re.fullmatch(r"NINETEENTH_COMPILER_PROVIDER_QA_[0-9]+\.json", path.name)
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
