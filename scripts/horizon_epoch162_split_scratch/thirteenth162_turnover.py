"""Register the next bounded epoch 162 replay against the current capacity provider and sole writer."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checkpoint162_registration import REGISTRATIONS, bind, need, reference
from checkpoint162_price import price
from checkpoint162_writer import writer
from checkpoint169_registration import shared
from checkpoint169_turnover import latest_fleet, member_values, sealed_values
from derive143_bootstrap_retry import read_package
from following_prepare import git, save, seal
from stage_adjacent_hourly170 import persist_members


def source_revision():
    repo = HERE.parents[1]
    paths = {Path(__file__).resolve(), HERE / "qualify_thirteenth162.py", HERE / "twelfth162_geometry.py",
             HERE / "checkpoint162_peer170.py",
             HERE / "checkpoint162_recovery_clock.py", HERE / "next162_physical.py", HERE / "fourth162_first_progress.py", HERE / "third162_first_progress.py",
             HERE.parent / "horizon_epoch170_checkpoint_suffix/fixture_writer_cutover.py",
             HERE.parent / "horizon_epoch170_checkpoint_suffix/eighth170_sibling143.py"}
    for module in tuple(sys.modules.values()):
        name = getattr(module, "__file__", None)
        if name and Path(name).is_relative_to(repo):
            paths.add(Path(name).resolve())
    relative = sorted(str(path.relative_to(repo)) for path in paths)
    revision = git(repo, "log", "-1", "--format=%H", "HEAD", "--", *relative).decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for path in relative:
        need(git(repo, "show", revision+":"+path) == (repo/path).read_bytes(), "unmerged registration source "+path)
    return revision


@contextmanager
def production_lock():
    path = shared.LOCK
    native = Path("/proc/1/root") / path.relative_to("/")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as lock:
        opened = os.fstat(lock.fileno())
        need(os.path.samestat(opened, native.stat()), "use the production operation lock")
        fcntl.flock(lock, fcntl.LOCK_EX)
        need(os.path.samestat(opened, path.stat()) and os.path.samestat(opened, native.stat()),
             "production operation lock changed during acquisition")
        yield


def installed_revision(current, contract, revision):
    ledger = bind(reference(current[1] / "SOURCE.json"))
    key = contract.name + "162"
    if ledger.get(key + "_interface") != contract.interface:
        return revision
    need(ledger[key + "_indexes"] == contract.indexes, "different installed checkpoint indexes")
    installed = ledger[key + "_revision"]
    need(re.fullmatch(r"[0-9a-f]{40}", installed), "different installed checkpoint revision")
    git(HERE.parents[1], "merge-base", "--is-ancestor", installed, "origin/account-updates")
    return installed


def siblings(ledger, ready):
    # The 167 successor may enroll either before or after this private interval.
    # The two issuers must agree on which serial publisher currently owns the slot.
    interfaces = {key for key in ledger.keys() | ready.keys()
                  if key.startswith(("checkpoint169_", "hourly170_from_")) and key.endswith("_interface")}
    need({"checkpoint169_73327837_interface", "hourly170_from_73800728_interface"} <= interfaces,
         "shared parents predate the running 169 and 170 registrations")
    checkpoint_interfaces = {key for key in ledger.keys() | ready.keys()
                             if key.endswith("162_interface") and key.startswith(("twelfth", *REGISTRATIONS))}
    need("twelfth162_interface" in checkpoint_interfaces, "missing prior 162 registration")
    for key in sorted(interfaces | checkpoint_interfaces):
        need(ledger.get(key) == ready.get(key) and bind(ledger[key]), "different shared price and writer "+key)
    resumed = ledger.get("publication167_current_reader")
    original = ready.get("publication167_original", ready["publication167"])
    need(all(original[key] == ledger["publication167"][key] for key in ("operator","verified_inputs","verified_scan")),
         "different original 167 publisher")
    if resumed is None:
        need("publication167_original" not in ready, "writer leads the 167 registration")
    else:
        need("publication167_original" in ready and all(ready["publication167"][k] == v for k,v in resumed.items())
             and ready["publication167_resume_bindings"], "different enrolled current-reader 167 publisher")
    for key in ("sixth_hourly143_contract", "sixth_hourly143_operator",
                "seventh_hourly143_contract", "seventh_hourly143_operator"):
        if key in ledger or key in ready:
            need(ledger.get(key) == ready.get(key) and bind(ready[key]), "different epoch 143 binding " + key)
            interfaces.add(key)
    if "publication172" in ledger or "publication172" in ready:
        need(ledger.get("publication172") == ready["publication172"], "different 172 publisher registration")
        for key in ("operator", "serial_predecessor", "verified_inputs", "verified_scan"):
            bind(ready["publication172"][key])
        interfaces.add("publication172")
    return {key: ready[key] for key in sorted(interfaces | {"publication167"})}


class Turnover:
    def __init__(self, c, revision):
        self.c, self.revision = c, revision

    def destination(self, ready, version):
        return Path(ready["package"]["path"]).parent.with_name(f"tools-cold168-retry5-failed166-v{version}-entry146")

    def stage(self, component, current, output, expected=None):
        pv, pd, ppin, wv, owner, active, ready = current
        siblings(bind(reference(pd/"SOURCE.json")), ready)
        if component == "price":
            before = pd
            target = pd.with_name(f"issued-price-v{pv+1}")
            values = price(read_package(pd, ppin["sha256"]), pd, target, ppin, self.revision, self.c)
        else:
            before = Path(ready["package"]["path"]).parent
            target = self.destination(ready, wv+1)
            values = writer(read_package(before, ready["package"]["sha256"]), before, target, wv, owner, active, ready,
                            self.revision, self.c)
        members = member_values(values)
        need(expected is None or expected == members, "checkpoint package differs from the private fixture")
        if (target/"deployment-seal-receipt.json").exists():
            existing = reference(target/"deployment-seal-receipt.json")
            need(sealed_values(existing) == members, "another package occupies the target version")
            return existing
        scratch = output / (component+"-"+target.name+"-"+self.revision)
        result = seal(target, persist_members(scratch, values, before), scratch/"PLAN.json")
        need(sealed_values(result) == members, "sealed checkpoint package differs")
        return result

    def proposal(self, directory, version, owner, head, pkg):
        c = self.c
        command = [sys.executable, "-IB", str(directory/"status_cycle.py"), f"--check-v{version}-handoff",
                   head["path"], head["sha256"]]
        proposal = json.loads(subprocess.check_output(command, timeout=180))
        need(proposal["package"] == pkg and proposal["old_owner"] == owner and proposal["fleet"] == head == latest_fleet()
             and proposal[c.name+"162_interface"] == c.interface and proposal[c.name+"162_predecessor"] == c.info["previous"]
             and proposal[c.name+"162_indexes"] == c.indexes and proposal[c.name+"162_provider"] == c.info["provider"]
             and proposal[c.name+"162_reader"] == reference(directory/(c.name+"162_status.py"))
             and proposal[c.name+"162_reader"]["sha256"] == c.info["reader"]["sha256"]
             and proposal["terminal_private_invocations"][c.old["unit"]] == c.iid
             and c.unit not in proposal["protected_private_assignments"], "different checkpoint writer handoff")
        return proposal

    def validate(self, pin):
        c = self.c
        proof = bind(pin)
        path = Path(pin["path"])
        need(path.parent == c.base and path.name.startswith(c.name.upper()+"162_REGISTRATION_QA_")
             and proof["revision"] == self.revision and proof["interface"] == c.interface and proof["indexes"] == c.indexes
             and proof["private_mounts"] and proof["price_members"] and proof["writer_members"]
             and all(proof["checks"].values()) and proof["cutover"]["fixture_lock_transferred"]
             and proof["cutover"]["exact_cli_exit"] == 0 and not proof["cutover"]["production_lock_transferred"]
             and not proof["production_started"] and proof["writer_parent"] == proof["handoff"]["old_owner"]
             and proof["fleet"] == proof["handoff"]["fleet"], "invalid checkpoint registration qualification")
        return proof

    def issue(self, mode, current, proof):
        c = self.c
        pv, pd, ppin, wv, owner, active, ready = current
        if ppin == proof["price_parent"]:
            need(mode == "issue-price" and owner == proof["writer_parent"], "issue the qualified capacity package first")
            return self.stage("price", current, c.base, proof["price_members"])
        ledger = bind(reference(pd/"SOURCE.json"))
        need(ledger[c.name+"162_interface"] == c.interface and ledger[c.name+"162_revision"] == self.revision
             and ledger["prior_shared_price"] == proof["price_parent"] and sealed_values(ppin) == proof["price_members"],
             "different installed checkpoint capacity package")
        if mode == "issue-price":
            return ppin
        if ready.get(c.name+"162_interface") == c.interface:
            need(ready["old_owner"] == proof["writer_parent"] and sealed_values(ready["package"]) == proof["writer_members"],
                 "another writer superseded the qualified handoff")
            return ready["package"] if mode == "issue-writer" else active["ready"]
        need(owner == proof["writer_parent"] and ready["package"] == proof["writer_parent_package"], "writer parent advanced")
        if mode == "issue-writer":
            parent = pd.with_name(f"issued-price-v{pv-1}")
            previous = reference(parent/"deployment-seal-receipt.json")
            need(previous == proof["price_parent"], "installed price does not follow the qualified parent")
            parents = pv-1, parent, previous, wv, owner, active, ready
            return self.stage("writer", parents, c.base, proof["writer_members"])
        wd = self.destination(ready, wv+1)
        pkg = reference(wd/"deployment-seal-receipt.json")
        need(sealed_values(pkg) == proof["writer_members"], "different staged cadence package")
        return save(c.base/f"{c.name.upper()}162_V{wv+1}_HANDOFF_{time.time_ns()}.json",
                    self.proposal(wd, wv+1, owner, latest_fleet(), pkg))

    def dispatch(self, mode, current):
        c = self.c
        _, pd, ppin, _, owner, _, ready = current
        ledger = bind(reference(pd/"SOURCE.json"))
        siblings(ledger, ready)
        need(ledger[c.name+"162_interface"] == ready[c.name+"162_interface"] == c.interface
             and ledger[c.name+"162_indexes"] == ready[c.name+"162_indexes"] == c.indexes
             and ledger[c.name+"162_predecessor"] == ready[c.name+"162_predecessor"] == c.info["previous"]
             and ledger[c.name+"162_revision"] == self.revision
             and ready[c.name+"162_reader"]["sha256"] == c.info["reader"]["sha256"], "unregistered replay")
        launch = runpy.run_path(str(c.package/"launch.py"))
        layout = launch["l"]
        spec = dict(schema=f"horizon-private-162-{c.name}-enrollment-v1", writer_active=owner, operator=c.info["provider"],
                    capacity=reference(pd/(c.name+"162_price.py")), whole_roster=ppin, source_commit=self.revision,
                    interface=c.interface, donor=dict(path=str(layout.DONOR),sha256=layout.DONOR_SHA),
                    held_indexes=c.indexes, guard_validation=c.info["guard_validation"],
                    bootstrap=c.info["bootstrap"]["verified_local_custody"], kernel_qualification=c.info["kernel_qualification"])
        spec[c.previous+"_terminal"] = c.info["previous"]
        if os.path.lexists(layout.DATA):
            enrollment = reference(launch["ENROLL"])
            registered = bind(enrollment)
            held = reference(layout.DATA/"HELD_OWNER.json")
            actor = bind(held)
            iid = actor["producer_invocation_id"]
            need(registered["interface"] == c.interface and registered[c.previous+"_terminal"] == c.info["previous"]
                 and actor["producer_unit"] == c.unit, "another registration owns the interval")
            if not (layout.DATA/"GRANT.json").exists():
                closure = reference(layout.DATA/"UNRELEASED_GUARD_CLOSURE.json")
                end = bind(closure)
                need(end["held"] == held and end["no_grant"] and end["invocation"] == iid and end["enrollment"] == enrollment,
                     "incomplete protective guard closure")
                return dict(invocation=iid, unreleased_closure=closure)
            grant = reference(layout.DATA/"GRANT.json")
            installed = bind(grant)
            need(installed["held"] == held and installed["iid"] == iid and installed["writer"] == enrollment
                 and bind(installed["postguard"])["fits"], "different guarded grant")
            return dict(invocation=iid, grant=grant)
        preview = layout.save(c.base/f"{c.name.upper()}162_PREVIEW_{time.time_ns()}.json", dict(spec, preview=True), 0o400)
        quote = runpy.run_path(spec["capacity"]["path"])["quote"]("prestart", None, layout.profile(36), preview)
        result = dict(price=layout.save(c.base/f"{c.name.upper()}162_QUOTE_{time.time_ns()}.json",quote,0o400),
                      **{key:quote[key] for key in ("fits", "home_margin", "ram_margin", "guard_floor")})
        if quote["fits"]:
            launch["validate_quote"](quote, "prestart", None, preview)
            if mode == "launch":
                result["enrollment"] = layout.save(launch["ENROLL"],spec,0o400)
                result.update(launch["launch"]())
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fixture","issue-price","issue-writer","ready","quote","launch"))
    parser.add_argument("--interval", choices=tuple(REGISTRATIONS), default="thirteenth")
    parser.add_argument("--interface-sha256", required=True)
    parser.add_argument("--indexes-sha256", required=True)
    parser.add_argument("--qualification", nargs=2, metavar=("PATH","SHA256"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    os.umask(0o077)
    from qualify_thirteenth162 import qualify
    registration = REGISTRATIONS[args.interval]
    c = registration(args.interface_sha256,args.indexes_sha256)
    revision = source_revision()
    if args.mode == "fixture":
        result = qualify(Turnover(c, revision), shared.current())
    else:
        with production_lock():
            current = shared.current()
            deploy = Turnover(c, installed_revision(current, c, revision))
            if args.mode in ("issue-price","issue-writer","ready"):
                need(args.qualification, "supply the exact completed private fixture")
                result = deploy.issue(args.mode, current, deploy.validate(dict(zip(("path","sha256"),args.qualification,strict=True))))
            else:
                result = deploy.dispatch(args.mode, current)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
