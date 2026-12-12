"""Construct compiler metadata directly from the three accepted descriptors."""
import ast
import copy
from pathlib import Path
import re
import runpy
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
D = SimpleNamespace(**runpy.run_path(str(HERE / "donors.py")))
ROOTS = ("tools/horizon257-source-profile", "tools/singleton211-launch",
         "tools/horizon266-overlap-compare", "jetstreamer-r2/src",
         "jetstreamer-horizon-observe/src", "scripts/horizon_foundation_delivery247_20261124")
TAG = "horizon230-99698428-joint-controls-v1008-dec12-v1"
COL = "tools/horizon266-overlap-compare/src/"
ENTRY = COL + "main_retained230_next.rs"
OLD_ENTRY = COL + "main_retained266_next.rs"
NAME = re.compile(r"\w+(?:::\w+)+", re.ASCII)


def assigned(text, name):
    return next(n.value for n in ast.parse(text).body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))


def literals(text):
    return {n.value for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Constant)
            and isinstance(n.value, str) and NAME.fullmatch(n.value)}


def once(text, old, new):
    assert text.count(old) == 1, old[:160]
    return text.replace(old, new)


E266_SELECTOR = 'native262::foundation_roster::verification_handoff::tests::retained266_joint_dispatch_preserves_original_worker_and_collect'
E266_SUITE = dict(native=[dict(selector=E266_SELECTOR, ignored=False)], collector=[], fleet=[])


def additions(kind, packet, suites):
    # Repeated donor tests keep their exact original invocation, including ignored status.
    combined = {}
    for suite in suites:
        rows = suite[kind]
        if not rows:
            assert kind in ("collector", "fleet") and suite == E266_SUITE
            assert suite["native"][0]["ignored"] is False
            continue
        assert len({r["selector"] for r in rows}) == len(rows)
        for row in rows:
            assert set(row) == {"selector", "ignored"} and NAME.fullmatch(row["selector"])
            assert type(row["ignored"]) is bool
            assert combined.setdefault(row["selector"], row["ignored"]) is row["ignored"]
    earlier = packet["acceptance"]["additional_exact_tests"]
    for selector in combined.keys() & earlier.keys():
        lines = [line for line in packet["build"].splitlines()
                 if selector in line and "--exact" in line and "--test-threads=1" in line]
        assert lines and all(("--ignored" in line) is combined[selector] for line in lines), selector
    return [dict(selector=name, ignored=ignored) for name, ignored in sorted(combined.items())
            if name not in earlier]


def supplemental(kind, rows):
    lines = []
    for row in rows:
        name = row["selector"]
        args = ["--exact", name, "--test-threads=1"]
        if row["ignored"]:
            args.append("--ignored")
        if kind == "collector":
            lines.append(f"    result_joint=command([str(harness)]+{args!r},env).stdout")
            lines.append("    full_results.append(result_joint)")
        else:
            lines.append(f"result_joint=run(tests,*{args!r})")
        indent = "    " if kind == "collector" else ""
        lines.append(indent + f"assert {'test '+name+' ... ok'!r} in result_joint.splitlines()"
                     ' and "1 passed; 0 failed; 0 ignored" in result_joint,result_joint')
        lines.append(indent + f"additional_tests[{name!r}]=result_joint")
    return "\n".join(lines) + "\n"


def roles(kind):
    if kind == "collector":
        return "CHECKOUT", "source_paths", "revision", "compiled_depfiles"
    return "tree", "sources", "source_revision", "per_depfile_source_hashes"


def projected(kind, accepted, projection, expected):
    original = accepted[roles(kind)[3]]
    maps = {name: sorted(projection(kind, paths)) for name, paths in original.items()}
    assert expected["depfiles"] == {n: len(paths) for n, paths in maps.items()}
    total = set().union(*maps.values())
    assert total == set(projection(kind, accepted["source_hashes"]))
    assert len(total) == expected["files"]
    assert len(accepted["additional_exact_tests"]) == expected["preserved_exact"]
    assert len(D.passed(accepted)) == expected["preserved_passed"]
    return maps


def commands(rows, before, after, collector):
    # Keep every original argument in place except the absolute checkout and collector entry.
    rebound = [[arg.replace(before, after) for arg in row] for row in rows]
    if collector:
        for i, row in enumerate(rebound):
            old, new = after + "/" + OLD_ENTRY, after + "/" + ENTRY
            assert row.count(old) == int(i in (3, 4)) and new not in row
            if i in (3, 4):
                assert ("--test" in row) == (i == 4)
                row[row.index(old)] = new
    return rebound


def admission(script, kind, original, target, old_unit, new_unit):
    release = D.pins()["release"]
    text = once(script, original.name, target.name)
    text = once(text, old_unit, new_unit)
    for prefix, replacement in [
        ("RELEASE = ", "RELEASE = Path(" + repr(release["path"]) + ")"),
        ('    assert ref(RELEASE)["sha256"]==', '    assert ref(RELEASE)["sha256"]==' + repr(release["sha256"])),
        ("    census_dir=", "    census_dir=V/('horizon262-foundation-roster-230-joint-v1008-" +
         kind + "-compile-'+str(time.time_ns()))"),
    ]:
        old = next(line for line in text.splitlines() if line.startswith(prefix))
        text = once(text, old, replacement)
    assert ast.literal_eval(assigned(text, "KIT").right) == target.name
    assert ast.literal_eval(assigned(text, "UNIT")) == new_unit
    assert ast.literal_eval(assigned(text, "RELEASE").args[0]) == release["path"]
    assert ast.literal_eval(assigned(text, "CPUS")) == {0, 1, 2, 3}
    assert ast.literal_eval(assigned(text, "DURATION")) == (240 if kind == "fleet" else 180)
    for token in ("RAM=6<<30", "DISK=128<<20", "MemorySwapMax=0", "MemoryMax=6G",
                  "AllowedCPUs=0-3", "CPUAffinity=0-3", 'own["AllowedCPUs"]=="0-3"',
                  "PrivateNetwork=yes", "TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777",
                  "e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8",
                  D.PROJECT, release["sha256"]):
        assert token in text
    return text


def make(kind, packet, revision, mapping, contract, suites):
    collector = kind == "collector"
    original = Path(packet["refs"]["accepted-build.json"]["path"]).parent
    kit = original.parent / (TAG + "-" + kind)
    unit = "qa-foundation-" + kit.name.removeprefix("horizon") + ".service"
    old_unit = "qa-foundation-" + original.name.removeprefix("horizon") + ".service"
    accepted, doc, before = packet["acceptance"], packet["descriptor"], packet["build"]
    var, scope, revkey, _ = roles(kind)
    prior_tree = ast.literal_eval(assigned(before, var).args[0])
    assert doc[revkey] == accepted["source_revision"] and re.fullmatch("[a-f0-9]{40}", revision)
    assert doc[scope].keys() <= mapping.keys()
    assert accepted["additional_exact_tests"].keys() <= literals(before)
    for name, digest in mapping.items():
        assert re.fullmatch(r"[a-zA-Z0-9_./+@-]+", name) and ".." not in Path(name).parts
        assert not name.startswith(("/", "-")) and re.fullmatch("[0-9a-f]{64}", digest)
    review = contract["result"]
    assert review["collector_entry"] == ENTRY
    assert review["donors"][kind] == packet["refs"]["accepted-build.json"]
    maps = projected(kind, accepted, contract["expected_files"], review["expected"][kind])
    assert set().union(*maps.values()) <= mapping.keys()
    rows = additions(kind, packet, suites)
    assert rows == review["additional_exact_tests"][kind] and rows

    descriptor = copy.deepcopy(doc)
    vectors = commands(doc["commands"], prior_tree, str(D.TREE), collector)
    descriptor.update({scope: mapping, revkey: revision, "commands": vectors})
    script = before
    edits = []

    def change(old, new):
        nonlocal script
        script = once(script, old, new)
        edits.append((old, new))

    for old, new in ((str(original), str(kit)), (old_unit, unit),
                     (prior_tree, str(D.TREE)), (doc[revkey], revision)):
        change(old, new)
    # Extend the final source coverage without altering prior manifest checks.
    indent = "    " if collector else ""
    marker = indent + "assert set(sources) <= set("
    start = script.rindex(marker)
    end = script.index(indent + "coverage_names=sorted(sources)", start)
    names = repr(sorted(mapping))
    change(script[start:end], marker + names + ")\n" +
           indent + "for coverage_name in " + names + ":\n" +
           indent + "    sources[coverage_name]=ref(" + var + '/coverage_name)["sha256"]\n')
    if collector:
        change("candidate_entry = str(CHECKOUT/'" + OLD_ENTRY + "')",
               "candidate_entry = str(CHECKOUT/'" + ENTRY + "')")
        route = next(x for x in script.splitlines() if x.startswith("    exact_route = set("))
        original_route = set(ast.literal_eval(ast.parse(route.strip()).body[0].value.args[0]))
        common = set(maps["horizon266-overlap-compare.d"]) & set(maps["overlap-tests.d"])
        assert {name.replace("_retained266_next.rs", "_retained230_next.rs")
                for name in original_route} <= common
        change(route, "    exact_route = set(" + repr(sorted(common)) + ")")
    extra = supplemental(kind, rows)
    anchor = "\n" + indent + "compiled={}"
    change(anchor, "\n" + extra + indent + "compiled={}")
    # An unexpected depfile or a test-only include migrating to production fails before copying.
    anchor = '    finalrev=git("rev-parse","HEAD").decode().strip()' if collector else "artifact=kit/'output/"
    change(anchor, indent + "expected_joint=" + repr(maps) + "\n" +
           indent + "assert {k:sorted(v) for k,v in per_executable_inputs.items()}==expected_joint\n" +
           indent + "assert all(sources[k]==v for k,v in compiled.items())\n" + anchor)
    assert literals(script) == literals(before) | {row["selector"] for row in rows}
    assert "os.sched_getaffinity(0)=={0,1,2,3}" in script
    assert ast.literal_eval(assigned(script, var).args[0]) == str(D.TREE)
    assert ast.literal_eval(assigned(script, "KIT" if collector else "kit").args[0]) == str(kit)
    assert ast.literal_eval(assigned(script, "UNIT" if collector else "unit")) == unit
    if collector:
        assert 'assert rev == "' + revision + '"' in script
    else:
        assert ast.literal_eval(assigned(script, "revision")) == revision
    restored = script
    for old, new in reversed(edits):
        restored = once(restored, new, old)
    assert restored == before
    admit = admission(packet["admit"], kind, original, kit, old_unit, unit)
    tests = [dict(name=t["selector"], ignored=t["ignored"]) for t in rows]
    files = {"admit.py": admit.encode(), "build.py": script.encode(),
             "sources.json": D.encode(descriptor), "account_controller.py": packet["projector"]}
    return dict(kit=str(kit), unit=unit, worktree=str(D.TREE), source_revision=revision,
                donor_acceptance=packet["refs"]["accepted-build.json"],
                maximum_seconds=240 if kind == "fleet" else 180, additional_tests=tests,
                expected=review["expected"][kind], admission_release=D.pins()["release"]), files
