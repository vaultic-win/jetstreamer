"""Derive an epoch 143 compiler using separately sealed Cargo inputs and its own lock."""

import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch147_bounded_entry")]
import eighteenth143_cargo_seed as cargo
import eighteenth143_provider as enrollment
from registration_provider import propagate_member_hashes

BASE = enrollment.BASE
ROOT = BASE / "independent-compiler-v1"
OLD = BASE / "parent-operator-v1"
OPERATOR = ROOT / "parent-operator-v1"
STAGE = ROOT / "parent-build-v1"
LOCK = ROOT / "compiler.lock"
SEED = ROOT / "CARGO_SEED.json"
SERIAL = "/run/lock/horizon-epoch140-suffix-compiler.lock"
UNIT = "horizon-143-eighteenth-parent-"
INDEPENDENT_UNIT = "horizon-143-eighteenth-independent-parent-"
BOOKING = "eighteenth143_compiler_roster"
INDEPENDENT_BOOKING = "eighteenth143_independent_compiler_roster"
OLD_CENSUS = "eighteenth143_legacy_compiler_census.py"
REGISTRATION = "eighteenth143_compiler_registration.json"
OLD_REGISTRATION = "eighteenth143_legacy_compiler_registration.json"
need, read, reference, one = enrollment.need, enrollment.read, enrollment.reference, enrollment.one


def operator_files(seed):
    need(seed["path"] == str(SEED) and re.fullmatch("[0-9a-f]{64}", seed["sha256"]),
         "different independent Cargo seed")
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    old = proof["package"]
    need(old["path"] == str(OLD / "deployment-seal-receipt.json") and proof["source_revision"] == cargo.REVISION,
         "different qualified eighteenth compiler")

    def inherit(name):
        return enrollment.member(old, name).decode()

    script = one(inherit("build.sh"), UNIT, INDEPENDENT_UNIT)
    script = one(script, "exec 8<" + SERIAL, "exec 8<" + shlex.quote(str(LOCK)))
    helper = OPERATOR / "eighteenth143_cargo_seed.py"
    authentication = shlex.join(["/usr/bin/python3", "-IB", str(helper), "verify", seed["path"], seed["sha256"]])
    lower = ROOT / "cargo"
    script = one(script, 'mount -t overlay overlay -o "lowerdir=/home/sol/.cargo,',
                 f'{authentication} >/dev/null\n'
                 f'mount --bind {shlex.quote(str(lower))} {shlex.quote(str(lower))}\n'
                 f'mount -o remount,bind,ro {shlex.quote(str(lower))}\n'
                 f'mount -t overlay overlay -o "lowerdir={lower},')
    source_check = '[[ $(git -C "$checkout" rev-parse HEAD) == "$revision" ]]\n'
    script = one(script, source_check, source_check +
                 f'[[ $(sha256sum "$checkout/Cargo.lock" | cut -d\' \' -f1) == {cargo.LOCK_SHA} ]]\n')
    subprocess.run(["/bin/bash", "-n"], input=script, text=True, check=True)

    book = inherit("book.py").replace(UNIT, INDEPENDENT_UNIT)
    book = one(book, "OP = SCOPE / 'parent-operator-v1'", f"OP = Path({str(OPERATOR)!r})")
    book = one(book, "STAGE = SCOPE / 'parent-build-v1'", f"STAGE = Path({str(STAGE)!r})")
    book = one(book, SERIAL, str(LOCK))
    funding = inherit("compiler_funding.py")
    need(funding.count(BOOKING) == 2, "different legacy compiler booking entry")
    funding = funding.replace(BOOKING, INDEPENDENT_BOOKING)
    files = {"build.sh": (script.encode(), 0o555), "book.py": (book.encode(), 0o444),
             "compiler_funding.py": (funding.encode(), 0o444),
             helper.name: (Path(cargo.__file__).read_bytes(), 0o444)}
    for name, (body, _) in files.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return old, files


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
         "current price does not contain the original eighteenth compiler")
    context = json.loads(get("SOURCE.json"))
    need(context["eighteenth143_compiler_registration"] == previous, "different incumbent compiler binding")
    name = "eighteenth143_compiler_census.py"
    old = get(name)
    put(OLD_CENSUS, one(old, REGISTRATION, OLD_REGISTRATION))
    put(OLD_REGISTRATION, get(REGISTRATION))
    census = old.replace(UNIT, INDEPENDENT_UNIT)
    census = one(census, 'STAGE = BASE/"parent-build-v1"', f"STAGE = Path({str(STAGE)!r})")
    census = one(census, "parent.parent==BASE", f"parent.parent==Path({str(ROOT)!r})")
    census = one(census, SERIAL, str(LOCK))
    census = one(census, "import re\n", "import re\nimport runpy\n")
    census = one(census, "    live=candidates()\n", f'''    need(runpy.run_path(str(Path(__file__).with_name({OLD_CENSUS!r})))["current"]() is None,
         "legacy and independent epoch 143 compilers cannot overlap")
    live=candidates()
''')
    put(name, census)
    put(REGISTRATION, json.dumps(scope, sort_keys=True, indent=2) + "\n")

    room = get("eighteenth143_room.py")
    room = one(room, 'IMAGE = BASE / "parent-build-v1/compiler.ext4"', f"IMAGE = Path({str(STAGE / 'compiler.ext4')!r})")
    anchor, = re.finditer(r"^OPERATOR = dict\([^\n]+\n[^\n]+\)$", room, re.M)
    room = one(room, anchor[0], f"OPERATOR = {operator!r}")
    line = '    writes = c["named_writes"](whole)\n'
    if enrollment.VERIFICATION_WRITES not in room:
        room = one(room, line, line + enrollment.VERIFICATION_WRITES)
    room = one(room, "    return dict(fits=free", f'''    seed = c["read"]({seed!r})
    need(seed["revision"] == {cargo.REVISION!r} and seed["lock_sha256"] == {cargo.LOCK_SHA!r}
         and 0 < seed["seed"]["physical_bytes"] <= {cargo.CAP}, "unpriced independent Cargo seed")
    return dict(cargo_seed={seed!r}, cargo_seed_physical_bytes=seed["seed"]["physical_bytes"], fits=free''')
    put("eighteenth143_room.py", room)

    body = get("capacity.py")
    marker = f"'{REGISTRATION}'"
    body = one(body, marker, marker + f",'{OLD_CENSUS}','{OLD_REGISTRATION}'")
    marker = f"def {BOOKING}(seconds=7200):"
    body = one(body, marker, f'''def {BOOKING}(seconds=7200):
    from errno import EAGAIN
    raise BlockingIOError(EAGAIN, "the independent eighteenth compiler owns this reservation")


def {INDEPENDENT_BOOKING}(seconds=7200):''')
    put("capacity.py", body)
    context.update(prior_shared_price=parent, eighteenth143_compiler_registration=scope,
                   eighteenth143_legacy_compiler_registration=previous, eighteenth143_independent_seed=seed)
    put("SOURCE.json", json.dumps(context, sort_keys=True, indent=2) + "\n")
    propagate_member_hashes({name: body for name, (body, _) in original.items() if name.endswith(".py")}, out)
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, str(target / name), "exec")
    return target, out
