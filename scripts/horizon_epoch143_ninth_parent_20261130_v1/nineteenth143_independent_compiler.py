"""Derive an epoch 143 compiler using separately sealed Cargo inputs and its own lock."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch147_bounded_entry")]
import eighteenth143_cargo_seed as cargo
import nineteenth143_provider as enrollment
import eighteenth143_independent_compiler as retained
from registration_provider import propagate_member_hashes

BASE = enrollment.BASE
ROOT = BASE / "independent-compiler-v1"
OLD = BASE / "parent-operator-v1"
OPERATOR = ROOT / "parent-operator-v1"
STAGE = ROOT / "parent-build-v1"
LOCK = ROOT / "compiler.lock"
SEED = retained.SEED
SEED_SHA = "3ed41fce7f36dbe702620deaab2a4acc5bda6122c6ad8832f4debb0013a54bea"
SERIAL = "/run/lock/horizon-epoch140-suffix-compiler.lock"
UNIT = "horizon-143-nineteenth-parent-"
INDEPENDENT_UNIT = "horizon-143-nineteenth-independent-parent-"
BOOKING = "nineteenth143_compiler_roster"
INDEPENDENT_BOOKING = "nineteenth143_independent_compiler_roster"
OLD_CENSUS = "nineteenth143_legacy_compiler_census.py"
REGISTRATION = "nineteenth143_compiler_registration.json"
OLD_REGISTRATION = "nineteenth143_legacy_compiler_registration.json"
need, read, reference, one = enrollment.need, enrollment.read, enrollment.reference, enrollment.one


def operator_files(seed):
    need(seed == dict(path=str(SEED), sha256=SEED_SHA),
         "different independent Cargo seed")
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    old = proof["package"]
    need(old["path"] == str(OLD / "deployment-seal-receipt.json") and proof["source_revision"] == enrollment.compiler.recipe.REVISION,
         "different qualified nineteenth compiler")

    files = independent_files(old, seed, UNIT, INDEPENDENT_UNIT, OPERATOR, STAGE, LOCK, BOOKING, INDEPENDENT_BOOKING)
    return old, files


def independent_files(parent, seed, standard_unit, independent_unit, operator, stage, lock, booking, independent_booking):
    def inherit(name):
        return enrollment.member(parent, name).decode()

    script = one(inherit("build.sh"), standard_unit, independent_unit)
    script = one(script, "exec 8<" + SERIAL, "exec 8<" + shlex.quote(str(lock)))
    helper = operator / "eighteenth143_cargo_seed.py"
    authentication = shlex.join(["/usr/bin/python3", "-IB", str(helper), "verify", seed["path"], seed["sha256"]])
    lower = SEED.parent / "cargo"
    script = one(script, 'mount -t overlay overlay -o "lowerdir=/home/sol/.cargo,',
                 f'{authentication} >/dev/null\n'
                 f'mount --bind {shlex.quote(str(lower))} {shlex.quote(str(lower))}\n'
                 f'mount -o remount,bind,ro {shlex.quote(str(lower))}\n'
                 f'mount -t overlay overlay -o "lowerdir={lower},')
    source_check = '[[ $(git -C "$checkout" rev-parse HEAD) == "$revision" ]]\n'
    script = one(script, source_check, source_check +
                 f'[[ $(sha256sum "$checkout/Cargo.lock" | cut -d\' \' -f1) == {cargo.LOCK_SHA} ]]\n')
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)

    book = inherit("book.py").replace(standard_unit, independent_unit)
    book = one(book, "OP = SCOPE / 'parent-operator-v1'", f"OP = Path({str(operator)!r})")
    book = one(book, "STAGE = SCOPE / 'parent-build-v1'", f"STAGE = Path({str(stage)!r})")
    book = one(book, SERIAL, str(lock))
    funding = inherit("compiler_funding.py")
    need(funding.count(booking) == 2, "different legacy compiler booking entry")
    funding = funding.replace(booking, independent_booking)
    files = {"build.sh": (script.encode(), 0o555), "book.py": (book.encode(), 0o444),
             "compiler_funding.py": (funding.encode(), 0o444),
             helper.name: (Path(cargo.__file__).read_bytes(), 0o444)}
    for name, (body, _) in files.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return files


def derive(parent, scope, seed):
    """Prepare a derived price without issuing it or changing the incumbent controller."""
    operator = scope["operator"]
    need(seed["path"] == str(SEED) and operator["path"] == str(OPERATOR / "deployment-seal-receipt.json")
         and scope["script"]["path"] == str(OPERATOR / "build.sh"), "different independent compiler program")
    root = Path(parent["path"]).parent
    number = int(root.name.removeprefix("issued-price-v"))
    target = root.with_name(f"issued-price-v{number + 1}")
    original = enrollment.prior.members(parent)
    out = {name: (body.replace(bytes(root), bytes(target)) if name.endswith(".py") else body, mode)
           for name, (body, mode) in original.items() if name != "SHA256SUMS"}

    def get(name):
        return out[name][0].decode()

    def put(name, body):
        out[name] = body.encode(), out.get(name, (b"", 0o444))[1]

    previous = json.loads(get(REGISTRATION))
    need(previous["operator"]["path"] == str(OLD / "deployment-seal-receipt.json")
         and previous["schema"] == scope["schema"] == enrollment.SCHEMA and OLD_CENSUS not in out,
         "current price does not contain the original nineteenth compiler")
    context = json.loads(get("SOURCE.json"))
    need(context["nineteenth143_compiler_registration"] == previous, "different incumbent compiler binding")
    name = "nineteenth143_compiler_census.py"
    old = get(name)
    put(OLD_CENSUS, one(old, REGISTRATION, OLD_REGISTRATION))
    put(OLD_REGISTRATION, get(REGISTRATION))
    census = old.replace(UNIT, INDEPENDENT_UNIT)
    census = one(census, f'BASE = Path("{BASE}")', f"BASE = Path({str(ROOT)!r})")
    census = one(census, SERIAL, str(LOCK))
    census = one(census, "import re\n", "import re\nimport runpy\n")
    census = one(census, "    live=candidates()\n", f'''    need(runpy.run_path(str(Path(__file__).with_name({OLD_CENSUS!r})))["current"]() is None,
         "legacy and independent epoch 143 compilers cannot overlap")
    live=candidates()
''')
    put(name, census)
    put(REGISTRATION, json.dumps(scope, sort_keys=True, indent=2) + "\n")

    room = get("nineteenth143_room.py")
    room = one(room, 'IMAGE = BASE / "parent-build-v1/compiler.ext4"', f"IMAGE = Path({str(STAGE / 'compiler.ext4')!r})")
    anchor, = re.finditer(r"^OPERATOR = dict\([^\n]+\n[^\n]+\)$", room, re.M)
    room = one(room, anchor[0], f"OPERATOR = {operator!r}")
    line = '    writes = c["named_writes"](whole)\n'
    if enrollment.previous.VERIFICATION_WRITES not in room:
        room = one(room, line, line + enrollment.previous.VERIFICATION_WRITES)
    room = one(room, "    return dict(fits=free", f'''    seed = c["read"]({seed!r})
    need(seed["revision"] == {cargo.REVISION!r} and seed["lock_sha256"] == {cargo.LOCK_SHA!r}
         and 0 < seed["seed"]["physical_bytes"] <= {cargo.CAP}, "unpriced independent Cargo seed")
    return dict(cargo_seed={seed!r}, cargo_seed_physical_bytes=seed["seed"]["physical_bytes"], fits=free''')
    put("nineteenth143_room.py", room)

    body = get("capacity.py")
    marker = f"'{REGISTRATION}'"
    body = one(body, marker, marker + f",'{OLD_CENSUS}','{OLD_REGISTRATION}'")
    marker = f"def {BOOKING}(seconds=7200):"
    body = one(body, marker, f'''def {BOOKING}(seconds=7200):
    from errno import EAGAIN
    raise BlockingIOError(EAGAIN, "the independent nineteenth compiler owns this reservation")


def {INDEPENDENT_BOOKING}(seconds=7200):''')
    put("capacity.py", body)
    context.update(prior_shared_price=parent, nineteenth143_compiler_registration=scope,
                   nineteenth143_legacy_compiler_registration=previous, nineteenth143_independent_seed=seed)
    put("SOURCE.json", json.dumps(context, sort_keys=True, indent=2) + "\n")
    propagate_member_hashes({name: body for name, (body, _) in original.items() if name.endswith(".py")}, out)
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, str(target / name), "exec")
    return target, out


def descriptor():
    seed = reference(SEED)
    old, files = operator_files(seed)
    operator = reference(OPERATOR / "deployment-seal-receipt.json")
    accepted = read(reference(ROOT / "OPERATOR_ACCEPTANCE.json"))
    need(accepted == dict(old=old, operator=operator, seed=seed)
         and all(enrollment.member(operator, name) == body for name, (body, _) in files.items()),
         "different independent nineteenth compiler")
    script = reference(OPERATOR / "build.sh")
    return dict(schema=enrollment.SCHEMA, operator=operator, script=script), seed


def stage_operator():
    seed = reference(SEED)
    old, files = operator_files(seed)
    ROOT.mkdir(mode=0o700, exist_ok=True)
    if not LOCK.exists():
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
        os.close(fd)
    cargo.lock_identity(LOCK)
    source = ROOT / "operator-inputs-v1"
    source.mkdir(mode=0o700, exist_ok=True)
    from closed_successor import persist
    for name, (body, _) in files.items():
        persist(source / name, body)
    operator = enrollment.intake.shared.seal(OPERATOR,
        {name: (source / name, mode) for name, (_, mode) in files.items()},
        ROOT / "OPERATOR_PLAN.json")
    return enrollment.save(ROOT / "OPERATOR_ACCEPTANCE.json", dict(old=old, operator=operator, seed=seed))


prior = enrollment.prior


def deploy(parent, scope, seed, workspace, expected=None):
    target, files = derive(parent, scope, seed)
    signature = prior.signature(files)
    need(expected is None or expected == signature, "independent compiler provider changed")
    folder = workspace / ("independent-compiler-" + target.name + "-" + parent["sha256"][:12])
    staged = prior.persist_members(folder, files, Path(parent["path"]).parent)
    package = enrollment.intake.shared.seal(target, staged, folder / "PLAN.json")
    need(prior.signature(prior.members(package)) == signature, "different sealed provider bytes")
    return package, signature


def qualify(parent, writer, scope, seed, revision):
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt"), "use the private rehearsal namespace")
    scratch = Path("/tmp")
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    subprocess.run(["mount", "-t", "tmpfs", "-o", "size=96M,noswap,nodev,nosuid,mode=0700", "tmpfs", scratch], check=True)
    prior.overlay(scratch, Path(parent["path"]).parent.parent)
    package, signatures = deploy(parent, scope, seed, scratch)
    path = Path(package["path"]).with_name("capacity.py")
    code = 'import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])[sys.argv[2]](7200)))'
    quote = json.loads(subprocess.check_output([sys.executable, "-IB", "-c", code, str(path), INDEPENDENT_BOOKING], text=True))
    room = quote["room"]
    need(quote["package"] == package and quote["fleet"] == prior.head() and quote["writer"] == writer
         and quote["operator"] == scope["operator"] and not quote["compiler"]["active"]
         and room["original_actor"]["iid"] == enrollment.intake.READER.invocation
         and room["prior_compiler"] == enrollment.compiler.recipe.PRIOR_EXIT
         and room["cargo_seed"] == seed and (room["booked_ram"], room["booked_cpu_micros"]) == (6 << 30, 1_000_000),
         "different independent nineteenth compiler reservation")
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    native = enrollment.previous.previous.previous.previous.native
    image = Path(enrollment.compiler.recipe.PRIOR_EXIT["path"]).parents[1] / "compiler.ext4"
    fixture = native.native_fixture(scope, census_path=path.with_name("nineteenth143_compiler_census.py"),
        actual_image=image, input_fixture=dict(source=str(enrollment.compiler.SOURCE), inputs=proof["inputs"]))
    need(fixture["passed"], "independent compiler native namespace rehearsal failed")
    return enrollment.save(ROOT / f"PROVIDER_QUALIFICATION_{time.time_ns()}.json",
        dict(revision=revision, parent=parent, writer=writer, scope=scope, seed=seed, members=signatures,
             quote=quote, native_fixture=fixture, producer_started=False))


def main(mode, args):
    intake = enrollment.intake
    intake.previous.published_source(__file__, enrollment.__file__, cargo.__file__, retained.__file__)
    revision = intake.shared.git(HERE.parents[1], "rev-parse", "HEAD").decode().strip()
    if mode == "stage":
        return stage_operator()
    scope, seed = descriptor()
    _, _, parent, _, writer, _, _ = prior.shared.current()
    if mode == "check":
        target, files = derive(parent, scope, seed)
        return dict(target=str(target), members=len(files), parent=parent)
    if mode == "qualify":
        return qualify(parent, writer, scope, seed, revision)
    if mode == "workspace":
        return enrollment.previous.previous.previous.previous.workspace.provision(
            base=ROOT, dest=OPERATOR, source=enrollment.compiler.SOURCE,
            image=STAGE / "compiler.ext4", operator=scope["operator"], ordinal="nineteenth-independent")
    proof = dict(zip(("path", "sha256"), args, strict=True))
    path = Path(proof["path"])
    need(path.parent == ROOT and re.fullmatch(r"PROVIDER_QUALIFICATION_[0-9]+\.json", path.name)
         and reference(path) == proof, "different independent compiler rehearsal")
    receipt = read(proof)
    need(receipt["revision"] == revision and receipt["scope"] == scope and receipt["seed"] == seed
         and receipt["native_fixture"]["passed"] and receipt["quote"]["room"]["fits"]
         and receipt["producer_started"] is False, "the independent compiler rehearsal did not pass")
    with prior.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _, _, parent, _, writer, _, _ = prior.shared.current()
        need(receipt["parent"] == parent and receipt["writer"] == writer and receipt["quote"]["fleet"] == prior.head(),
             "independent compiler feasibility changed before issuance")
        return deploy(parent, scope, seed, ROOT, receipt["members"])[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("stage", "check", "qualify", "issue", "workspace"))
    parser.add_argument("proof", nargs="*")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the independent compiler receipt owner")
    os.umask(0o077)
    print(json.dumps(main(args.mode, args.proof), sort_keys=True), flush=True)
