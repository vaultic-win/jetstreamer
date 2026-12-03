"""Book the twentieth parent with the retained independent Cargo seed."""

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
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch147_bounded_entry")]
import fifteenth143_provider as shared
import nineteenth143_independent_compiler as previous
import twentieth143_compiler as compiler
from closed_successor import persist
from registration_provider import propagate_member_hashes

intake = compiler.intake
need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
prior, one = shared.prior, shared.one
BASE = compiler.BASE
ROOT = BASE / "independent-compiler-v1"
OPERATOR = ROOT / "parent-operator-v1"
STAGE = ROOT / "parent-build-v1"
LOCK = ROOT / "compiler.lock"
STANDARD = "horizon-143-twentieth-parent-"
UNIT = "horizon-143-twentieth-independent-parent-"
BOOKING = "twentieth143_independent_compiler_roster"
SCHEMA = "horizon-143-private-twentieth-compiler-census-v1"
CENSUS = "twentieth143_compiler_census.py"
REGISTRATION = "twentieth143_compiler_registration.json"
ROOM = "twentieth143_room.py"
SEED = dict(path=str(previous.SEED), sha256=previous.SEED_SHA)
TEMPLATE_CENSUS_SHA = "6eae536d983b8d3d681fd49dceb6bdbe74f458a9ac5d64f88e267f7b66d687f4"
TEMPLATE_ROOM_SHA = "147c4f5cbbc1549a6e6342f5b7081a972c0edc107aec4b00736d6d6d10b63946"


def operator_files():
    files, details = compiler.controls()
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    old = proof["package"]
    need(old["path"] == str(compiler.DEST / "deployment-seal-receipt.json")
         and proof == dict(details, package=old)
         and all(previous.enrollment.member(old, name) == body for name, body in files.items()),
         "different sealed twentieth parent operator")
    need(reference(previous.SEED) == SEED, "different independent Cargo seed")
    files = previous.independent_files(old, SEED, STANDARD, UNIT, OPERATOR, STAGE, LOCK,
                                      compiler.PROVIDER_API, BOOKING)
    return old, files, details["inputs"]


def stage_operator():
    files, details = compiler.controls()
    if not (BASE / "PARENT_COMPILER_OPERATOR.json").is_file():
        compiler.stage_for(compiler, files, details)
    old, independent, _ = operator_files()
    ROOT.mkdir(mode=0o700, exist_ok=True)
    if not LOCK.exists():
        os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600))
    previous.cargo.lock_identity(LOCK)
    source = ROOT / "operator-inputs-v1"
    source.mkdir(mode=0o700, exist_ok=True)
    for name, (body, _) in independent.items():
        persist(source / name, body)
    operator = intake.shared.seal(OPERATOR,
        {name: (source / name, mode) for name, (_, mode) in independent.items()}, ROOT / "OPERATOR_PLAN.json")
    return save(ROOT / "OPERATOR_ACCEPTANCE.json", dict(old=old, operator=operator, seed=SEED))


def descriptor():
    old, files, inputs = operator_files()
    operator = reference(OPERATOR / "deployment-seal-receipt.json")
    accepted = read(reference(ROOT / "OPERATOR_ACCEPTANCE.json"))
    need(accepted == dict(old=old, operator=operator, seed=SEED)
         and all(previous.enrollment.member(operator, name) == body for name, (body, _) in files.items()),
         "different independent twentieth compiler")
    return dict(schema=SCHEMA, operator=operator, script=reference(OPERATOR / "build.sh")), inputs


def templates(original, scope, inputs):
    census = original["nineteenth143_compiler_census.py"][0]
    room = original["nineteenth143_room.py"][0]
    need(sha256(census).hexdigest() == TEMPLATE_CENSUS_SHA and sha256(room).hexdigest() == TEMPLATE_ROOM_SHA,
         "different sealed nineteenth compiler census or reservation template")
    old_inputs = read(compiler.PRIOR_INPUTS)["inputs"]
    census = census.decode().replace(str(previous.ROOT), str(ROOT)).replace(previous.INDEPENDENT_UNIT, UNIT)
    for before, after in (
        ("nineteenth143_compiler_registration.json", REGISTRATION),
        ("nineteenth143_legacy_compiler_census.py", "nineteenth143_compiler_census.py"),
        (previous.enrollment.SCHEMA, SCHEMA),
        (previous.enrollment.compiler.recipe.REVISION, compiler.recipe.REVISION),
        (old_inputs["bootstrap"]["sha256"], inputs["bootstrap"]["sha256"]),
        (old_inputs["predecessor"]["sha256"], inputs["predecessor"]["sha256"]),
    ):
        census = one(census, before, after)
    room = room.decode().replace(str(previous.BASE), str(BASE))
    for before, after in (
        (previous.enrollment.intake.READER.invocation, intake.READER.invocation),
        (previous.enrollment.intake.ACTOR["sha256"], intake.ACTOR["sha256"]),
        (previous.enrollment.intake.UNIT, intake.UNIT),
    ):
        room = one(room, before, after)
    for key, ref in (("OPERATOR", scope["operator"]), ("PRIOR_EXIT", compiler.recipe.PRIOR_EXIT)):
        line, = re.findall(rf"^{key} = .+$", room, re.M)
        room = one(room, line, f"{key} = {ref!r}")
    substitutions = {
        "nineteenth143_compiler_accounting": "twentieth143_compiler_accounting",
        "eighteenth143_compiler_accounting": "nineteenth143_compiler_accounting",
        "eighteenth_hourly_143_accounting": "nineteenth_hourly_143_accounting",
        "nineteenth143_future_image": "twentieth143_future_image",
        '["nineteenth143_compiler"]': '["twentieth143_compiler"]',
    }
    room = re.sub("|".join(map(re.escape, substitutions)), lambda match: substitutions[match[0]], room)
    return census.encode(), room.encode()


def derive(parent, scope, inputs, revision):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    target = root.with_name(f"issued-price-v{version + 1}")
    original = prior.members(parent)
    need(not {CENSUS, REGISTRATION, ROOM}.intersection(original), "twentieth compiler is already registered")
    census, room = templates(original, scope, inputs)
    out = {name: (body.replace(bytes(root), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in original.items() if name != "SHA256SUMS"}
    out.update({CENSUS: (census, 0o444), ROOM: (room, 0o444),
                REGISTRATION: ((json.dumps(scope, sort_keys=True, indent=2) + "\n").encode(), 0o444)})

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    capacity = "capacity.py"
    mark = "'nineteenth143_room.py'"
    edit(capacity, mark, mark + "," + ",".join(map(repr, (CENSUS, REGISTRATION, ROOM))))
    body = out[capacity][0].decode()
    entry, = re.findall(r"^def nineteenth143_independent_compiler_roster\(seconds=7200\):\n(?:    [^\n]*\n)+", body, re.M)
    new = entry.replace("nineteenth143_", "twentieth143_")
    need(new.startswith(f"def {BOOKING}(seconds=7200):"), "different twentieth compiler entrypoint")
    edit(capacity, entry, entry + "\n\n" + new)
    marker = '''    whole = nineteenth_price["account"](whole, base["native"]["raw"]["nineteenth_hourly_143_owner"],
                                         nineteenth_owner["native"](), nineteenth143, nineteenth_owner)'''
    compiler_code, = re.findall(r'^    compiler = runpy.run_path\(str\(Path\(__file__\).with_name\("nineteenth143_compiler_census.py"\)\)\)\["current"\]\(\)\n(?:    [^\n]*\n){2}', body, re.M)
    edit(capacity, marker + "\n", marker + "\n" + compiler_code.replace("nineteenth143_", "twentieth143_"))

    census_owner = "idle143_compute_return.py"
    line = '    nineteenth = runpy.run_path(str(Path(__file__).with_name("nineteenth143_compiler_census.py")))["current"]()'
    edit(census_owner, line, line + "\n" + line.replace("nineteenth", "twentieth"))
    edit(census_owner, "seventeenth,eighteenth,nineteenth)) <= 1", "seventeenth,eighteenth,nineteenth,twentieth)) <= 1")
    edit(census_owner, "or seventeenth or eighteenth or nineteenth)", "or seventeenth or eighteenth or nineteenth or twentieth)")
    edit(census_owner, "nineteenth143_compiler=nineteenth)", "nineteenth143_compiler=nineteenth, twentieth143_compiler=twentieth)")

    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, twentieth143_compiler_registration=scope,
                  twentieth143_independent_seed=SEED)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    propagate_member_hashes({name: body for name, (body, _) in original.items() if name.endswith(".py")}, out)
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, str(target / name), "exec")
    return target, out


def deploy(parent, scope, inputs, revision, workspace, expected=None):
    target, files = derive(parent, scope, inputs, revision)
    signature = prior.signature(files)
    need(expected is None or expected == signature, "twentieth independent provider changed")
    directory = workspace / ("independent-compiler-" + target.name + "-" + parent["sha256"][:12])
    staged = prior.persist_members(directory, files, Path(parent["path"]).parent)
    package = intake.shared.seal(target, staged, directory / "PLAN.json")
    need(prior.signature(prior.members(package)) == signature, "different sealed provider bytes")
    return package, signature


def qualify(parent, writer, scope, inputs, revision):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use the private rehearsal namespace")
    scratch = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,nodev,nosuid,mode=0700", "tmpfs", scratch], check=True)
    prior.overlay(scratch, Path(parent["path"]).parent.parent)
    package, signatures = deploy(parent, scope, inputs, revision, scratch)
    path = Path(package["path"]).with_name("capacity.py")
    code = 'import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])[sys.argv[2]](7200)))'
    quote = json.loads(subprocess.check_output([sys.executable, "-IB", "-c", code, str(path), BOOKING], text=True))
    room = quote["room"]
    need(quote["package"] == package and quote["fleet"] == prior.head() and quote["writer"] == writer
         and quote["operator"] == scope["operator"] and not quote["compiler"]["active"]
         and room["original_actor"]["iid"] == intake.READER.invocation
         and room["prior_compiler"] == compiler.recipe.PRIOR_EXIT and room["cargo_seed"] == SEED
         and (room["booked_ram"], room["booked_cpu_micros"]) == (6 << 30, 1_000_000),
         "different independent twentieth compiler reservation")
    image = Path(compiler.recipe.PRIOR_EXIT["path"]).parents[1] / "compiler.ext4"
    fixture = shared.native.native_fixture(scope, census_path=path.with_name(CENSUS), actual_image=image,
        input_fixture=dict(source=str(compiler.SOURCE), inputs=inputs))
    need(fixture["passed"], "independent compiler native namespace rehearsal failed")
    return save(ROOT / f"PROVIDER_QUALIFICATION_{time.time_ns()}.json",
        dict(revision=revision, parent=parent, writer=writer, scope=scope, inputs=inputs, seed=SEED,
             members=signatures, quote=quote, native_fixture=fixture, producer_started=False))


def main(mode, args):
    intake.previous.published_source(__file__, compiler.__file__, previous.__file__)
    revision = intake.shared.git(HERE.parents[1], "rev-parse", "HEAD").decode().strip()
    if mode == "stage":
        return stage_operator()
    scope, inputs = descriptor()
    _, _, parent, _, writer, _, _ = prior.shared.current()
    if mode == "check":
        target, files = derive(parent, scope, inputs, revision)
        return dict(target=str(target), parent=parent, members=len(files))
    if mode == "qualify":
        return qualify(parent, writer, scope, inputs, revision)
    if mode == "workspace":
        return shared.workspace.provision(base=ROOT, dest=OPERATOR, source=compiler.SOURCE,
            image=STAGE / "compiler.ext4", operator=scope["operator"], ordinal="twentieth-independent", isolated_quote=True)
    pin = dict(zip(("path", "sha256"), args, strict=True))
    path = Path(pin["path"])
    need(path.parent == ROOT and re.fullmatch(r"PROVIDER_QUALIFICATION_[0-9]+\.json", path.name)
         and reference(path) == pin, "different twentieth compiler qualification")
    receipt = read(pin)
    need(receipt["revision"] == revision and receipt["scope"] == scope and receipt["inputs"] == inputs
         and receipt["seed"] == SEED and receipt["native_fixture"]["passed"] and receipt["quote"]["room"]["fits"]
         and receipt["producer_started"] is False, "the twentieth compiler rehearsal did not pass")
    with prior.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _, _, parent, _, writer, _, _ = prior.shared.current()
        need(receipt["writer"] == writer and receipt["quote"]["fleet"] == prior.head(),
             "the twentieth compiler reservation changed before issuance")
        if receipt["parent"] != parent:
            need(parent["path"] == receipt["quote"]["package"]["path"]
                 and prior.signature(prior.members(parent)) == receipt["members"],
                 "different issued twentieth compiler reservation")
            return parent
        return deploy(parent, scope, inputs, revision, ROOT, receipt["members"])[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("stage", "check", "qualify", "issue", "workspace"))
    parser.add_argument("proof", nargs="*")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the independent compiler receipt owner")
    os.umask(0o077)
    print(json.dumps(main(args.mode, args.proof), sort_keys=True), flush=True)
