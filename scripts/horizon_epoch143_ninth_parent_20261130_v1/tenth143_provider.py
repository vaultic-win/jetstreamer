"""Enroll the tenth epoch 143 compiler in the current shared capacity provider."""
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
import ninth143_provider as old
import sixth143_provider as native
import sixth143_workspace as workspace
import tenth143_compiler as compiler
import tenth143_prefix as prefix
from sixth143_compiler import member
from tenth143_inputs import ACCEPTED, BASE, git, need, read, reference, save, shared

prior = old.prior
one = old.one
CENSUS = "6617ae557802c1bd1fcce0a4a771a3292c4b307e47c9c648d17a20dc4a76d867"
ROOM = "421834b37f6fbcf4dfa8ce10fba761d39f54d5371c5b45c1caf330f6c33b2327"


def descriptor():
    proof = read(reference(BASE / "PARENT_COMPILER_OPERATOR.json"))
    operator = reference(compiler.DEST / "deployment-seal-receipt.json")
    files, details, _ = compiler.controls()
    need(proof["package"] == operator and all(proof[k] == v for k, v in details.items())
         and all(member(operator, name) == body for name, body in files.items()),
         "different tenth compiler or snapshot custody")
    scope = dict(schema="horizon-143-private-tenth-compiler-census-v1",
                 operator=operator, script=reference(compiler.DEST / "build.sh"))
    return scope, proof["inputs"]


def derive(parent, revision, scope, inputs):
    folder = Path(parent["path"]).parent
    version = int(re.fullmatch(r"issued-price-v([1-9][0-9]*)", folder.name)[1])
    target = folder.with_name(f"issued-price-v{version+1}")
    source = prior.members(parent)
    need("tenth143_room.py" not in source, "the tenth compiler was already enrolled")
    census = source["ninth143_compiler_census.py"][0]
    room = source["ninth143_room.py"][0]
    need(sha256(census).hexdigest() == CENSUS and sha256(room).hexdigest() == ROOM,
         "different ninth compiler census or room")
    census = census.decode()
    for before, after in (
        (old.BASE.name, BASE.name), (old.compiler.parent.REVISION, compiler.REVISION),
        ("3a288e65984b7594104013b5f632c8a39e53b271847b96eb5ac7eea900605338", inputs["bootstrap"]["sha256"]),
        (old.compiler.PREFIX_PLAN["sha256"], ACCEPTED["sha256"]),
        ("ninth143_compiler_registration.json", "tenth143_compiler_registration.json"),
        ("horizon-143-private-ninth-compiler-census-v1", scope["schema"]),
    ):
        census = one(census, before, after)
    need(census.count("horizon-143-ninth-parent-") == 2, "different native compiler name bindings")
    census = census.replace("horizon-143-ninth-parent-", "horizon-143-tenth-parent-")
    room = room.decode()
    for before, after in (
        (str(old.BASE), str(BASE)), (old.IID, prefix.READER.invocation),
        (old.ACTOR["sha256"], prefix.ACTOR["sha256"]),
        (compiler.PRIOR["sha256"], scope["operator"]["sha256"]),
        (repr("epoch143-eighth-input-20261130-v1"), repr(old.BASE.name)),
        (Path(old.EXIT["path"]).parent.name, Path(compiler.EXIT["path"]).parent.name),
        (old.EXIT["sha256"], compiler.EXIT["sha256"]),
        ("horizon-qualify-143-eighth-hourly-20261130-v1.service", prefix.UNIT),
    ):
        room = one(room, before, after)
    replacements = {
        "ninth143_compiler_accounting": "tenth143_compiler_accounting",
        "eighth143_compiler_accounting": "ninth143_compiler_accounting",
        "eighth_hourly_143_accounting": "ninth_hourly_143_accounting",
        "ninth143_future_image": "tenth143_future_image",
        '["ninth143_compiler"]': '["tenth143_compiler"]',
    }
    room = re.sub("|".join(re.escape(k) for k in replacements), lambda match: replacements[match[0]], room)
    out = {k: (data.replace(bytes(folder), bytes(target)) if k.endswith(".py") else data, mode)
           for k, (data, mode) in source.items() if k != "SHA256SUMS"}
    out["tenth143_compiler_census.py"] = census.encode(), 0o444
    out["tenth143_room.py"] = room.encode(), 0o444
    out["tenth143_compiler_registration.json"] = (json.dumps(scope, sort_keys=True, indent=2) + "\n").encode(), 0o444

    def edit(name, before, after):
        body, mode = out[name]
        out[name] = one(body.decode(), before, after).encode(), mode

    anchor = "'ninth143_room.py'"
    edit("capacity.py", anchor, anchor + ",'tenth143_compiler_census.py','tenth143_compiler_registration.json','tenth143_room.py'")
    anchor = "def ninth143_compiler_roster(seconds=7200):"
    edit("capacity.py", anchor, '''def tenth143_compiler_roster(seconds=7200):
    whole = complete_roster(False, active143_for_retry=True)
    compiler = runpy.run_path(str(Path(__file__).with_name("tenth143_room.py")))
    room = compiler["reservation"](whole, seconds)
    return dict(fleet=whole["fleet"], writer=whole["writer"], package=whole["package"],
                compiler=whole["tenth143_compiler_accounting"], room=room, operator=compiler["OPERATOR"])


''' + anchor)
    anchor = '    return ninth_price["account"](debited, base["native"]["raw"]["ninth_hourly_143_owner"], ninth_owner["native"](), ninth143, ninth_owner)'
    edit("capacity.py", anchor, anchor.replace("return ", "debited = ") + '''
    compiler = runpy.run_path(str(Path(__file__).with_name("tenth143_compiler_census.py")))["current"]()
    room = runpy.run_path(str(Path(__file__).with_name("tenth143_room.py")))
    return room["account"](debited, compiler, third143 or fourth143 or fifth143 or sixth143 or seventh143 or eighth143 or ninth143)''')
    anchor = '    need(sum(bool(owner) for owner in (compiler,sixth,seventh,eighth,ninth)) <= 1, "overlapping epoch 143 compiler bookings")'
    edit("idle143_compute_return.py", anchor,
         '    tenth = runpy.run_path(str(Path(__file__).with_name("tenth143_compiler_census.py")))["current"]()\n'
         + anchor.replace("eighth,ninth", "eighth,ninth,tenth"))
    edit("idle143_compute_return.py", "compiler=compiler or sixth or seventh or eighth or ninth)",
         "compiler=compiler or sixth or seventh or eighth or ninth or tenth)")
    edit("idle143_compute_return.py", "ninth143_compiler=ninth)", "ninth143_compiler=ninth, tenth143_compiler=tenth)")
    ledger = json.loads(out["SOURCE.json"][0])
    ledger.update(revision=revision, prior_shared_price=parent, tenth143_compiler_registration=scope)
    out["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in out.items():
        if name.endswith(".py"):
            compile(body, name, "exec")
    return target, out


def deploy(parent, revision, workspace_dir, scope, inputs, expected=None):
    target, files = derive(parent, revision, scope, inputs)
    signature = prior.signature(files)
    need(expected is None or signature == expected, "the live compiler price differs from qualification")
    directory = workspace_dir / ("tenth-compiler-" + target.name + "-" + revision + "-" + parent["sha256"][:12])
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
    code = 'import json,runpy,sys; print(json.dumps(runpy.run_path(sys.argv[1])["tenth143_compiler_roster"](7200)))'
    quote = json.loads(subprocess.check_output([sys.executable, "-IB", "-c", code, str(module)], text=True))
    room = quote["room"]
    need(quote["package"] == package and quote["fleet"] == prior.head() and quote["writer"] == writer
         and quote["operator"] == scope["operator"] and not quote["compiler"]["active"]
         and room["original_actor"]["iid"] == prefix.READER.invocation and room["prior_compiler"] == compiler.EXIT
         and room["booked_ram"] == 6 << 30 and room["booked_cpu_micros"] == 1_000_000
         and room["inherited_output_bytes"] == 256 << 20
         and room["fits"] == (room["preceding_drained"] and min(room["ram_margin"], room["home_margin"]) >= 0),
         "different current roster or tenth native compiler booking")
    fixture = native.native_fixture(scope, census_path=module.with_name("tenth143_compiler_census.py"),
                                    actual_image=old.BASE / "parent-build-v1/compiler.ext4",
                                    input_fixture=dict(source=str(compiler.SOURCE), inputs=inputs))
    need(fixture["passed"], "tenth compiler namespace qualification failed")
    return save(BASE / f"TENTH_COMPILER_PROVIDER_QA_{time.time_ns()}.json",
                dict(revision=revision, parent=parent, writer=writer, scope=scope, members=signature,
                     package=package, quote=quote, native_fixture=fixture, producer_started=False))


def verified_revision():
    repo = HERE.parents[1]
    paths = [Path(__file__).resolve(), Path(compiler.__file__).resolve(), Path(old.__file__).resolve()]
    names = [str(p.relative_to(repo)) for p in paths]
    revision = git(repo, "log", "-1", "--format=%H", "HEAD", "--", *names).decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path, name in zip(paths, names, strict=True):
        need(path.read_bytes() == git(repo, "show", f"{revision}:{name}"), "unpublished compiler price source")
    return revision


def main(mode, receipt):
    scope, inputs = descriptor()
    if mode == "workspace":
        return workspace.provision(base=BASE, dest=compiler.DEST, source=compiler.SOURCE,
                                   image=BASE / "parent-build-v1/compiler.ext4",
                                   operator=scope["operator"], ordinal="tenth")
    _, _, parent, _, writer, _, _ = prior.shared.current()
    if mode == "templates":
        target, files = derive(parent, "fixture", scope, inputs)
        return dict(target=str(target), members=len(files))
    revision = verified_revision()
    if mode == "qualify":
        return qualify(parent, writer, revision, scope, inputs)
    pin = dict(zip(("path", "sha256"), receipt, strict=True))
    path = Path(pin["path"])
    need(path.parent == BASE and re.fullmatch(r"TENTH_COMPILER_PROVIDER_QA_[0-9]+\.json", path.name)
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
