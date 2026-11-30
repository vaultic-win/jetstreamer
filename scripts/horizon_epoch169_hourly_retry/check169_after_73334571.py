"""Exercise the new 169 price and writer with the serial publisher enrolled in the parent's seal."""
import json
from pathlib import Path
import subprocess
import sys



def publisher_cases(directory, allocation, *, fleet=None, owner=None):
    """Read both incumbent forms in the sealed writer's own module namespace."""
    args = dict(allocation=allocation, fleet=fleet, owner=owner)
    completed = subprocess.check_output([sys.executable, "-IB", str(Path(__file__).resolve()), str(directory)],
                                        input=json.dumps(args), text=True, timeout=60)
    return json.loads(completed)


def run(revision, roster, contract):
    from check169_after_73327837 import derive
    from checkpoint169_registration import need
    import price169_after_73334571 as prices
    import writer169_after_73334571 as writers
    options = dict(price_module=prices,writer_module=writers,publisher_check=publisher_cases)
    result = derive(revision,roster,contract,**options)
    need(result == derive(revision,roster,contract,**options), "nonrepeatable checkpoint registration")
    return dict(result,derivations=2,private_mount_qualification=False,shared_packages_issued=False,producer_started=False)


def publisher_fixture(directory, allocation, fleet, owner):
    # The caller may hold the full capacity provider in memory. Import only the
    # active writer in this fresh process so evidence checks use its exact bindings.
    import runpy
    sys.path.insert(0, str(directory))
    runpy.run_path(str(directory / "status_cycle.py"))
    import adopt167_169
    from evidence import checked, need
    if owner is None:
        owner = adopt167_169.current(fleet)

    def refusal(booking, actor, reason):
        try:
            adopt167_169.accounting(booking, actor, checked, need)
        except ValueError as exc:
            need(reason in str(exc), "different publisher refusal: " + str(exc))
            return str(exc)
        raise ValueError("publisher admitted the altered " + reason)

    observed = adopt167_169.accounting(allocation,owner,checked,need)
    checks = dict(different_publisher=refusal(allocation,dict(owner,invocation="f"*32),"publication reservation"),
                  different_publisher_pid=refusal(allocation,dict(owner,pid=owner["pid"]+1),"publication reservation"),
                  publisher_charge=refusal(dict(allocation,additional_home=1),owner,"publication charge"))
    return dict(observed=observed, refused=checks)


if __name__ == "__main__":
    print(json.dumps(publisher_fixture(Path(sys.argv[1]),**json.load(sys.stdin)), sort_keys=True))
