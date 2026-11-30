"""Compose isolated current-reader 167 changes with a successor price and writer.

The caller supplies the separately sealed native artifacts and owns qualification,
shared version allocation, and cutover. No files are written here.
"""
from hashlib import sha256
import json
from pathlib import Path

from enroll167 import BINARY_SHA, OPERATOR, OPERATOR_SEAL, member, once

HERE = Path(__file__).resolve().parent
ORIGINAL_ACTOR = dict(
    path=str(OPERATOR.parent.parent / "admission/ACTOR-1795984693797331465.json"),
    sha256="97aff27c9be5086fcbc5c79b420c28b40dc5812ae4828367bb7b04bbc15f2aad",
)
SUCCESSOR = OPERATOR.parent.with_name("admission-tools-current-reader-v2") / OPERATOR.name


def price(files, registration):
    result = dict(files)
    body = result["capacity.py"][0].decode()
    body = once(body, f"publication = Path({str(OPERATOR)!r})", f"publication = Path({str(SUCCESSOR)!r})")
    body = once(body, f"immutable(publication, {BINARY_SHA!r})",
                f"immutable(publication, {registration['operator_binary']['sha256']!r})")
    body = once(body, f"immutable(publication.with_name(\"deployment-seal-receipt.json\"), {OPERATOR_SEAL['sha256']!r})",
                f"immutable(publication.with_name(\"deployment-seal-receipt.json\"), {registration['operator']['sha256']!r})")
    body = once(body, "'closed172_compute.py','prepare172.py'}",
                "'closed172_compute.py','prepare172.py','resume167_price.py'}")
    helper = (HERE / "resume167_price.py").read_bytes()
    digest = sha256(helper).hexdigest()
    body += f"""

def publication167_resume_roster():
    whole = complete_roster(False, active143_for_retry=True)
    helper = Path(__file__).with_name("resume167_price.py")
    immutable(helper, {digest!r})
    geometry = runpy.run_path(str(helper))["measure"](whole, helper.parent)
    return dict(whole, publication167_resume_geometry=geometry)
"""
    member(result, "capacity.py", body)
    result["resume167_price.py"] = helper, 0o444
    # Keep the certified historical 172 settlement. Its check must recognize the
    # exact replacement consuming the same serial slot.
    body = result["closed172_compute.py"][0].decode()
    body = once(body, 'and pub["operator"]["sha256"] == SOURCE_PUBLISHER',
                f'and pub["operator"]["sha256"] == {registration["operator"]["sha256"]!r}')
    member(result, "closed172_compute.py", body)
    history = json.loads(result["SOURCE.json"][0])
    if history["publication167"]["operator"] != OPERATOR_SEAL or "publication167_current_reader" in history:
        raise ValueError("different incumbent 167 price lineage")
    history["publication167_current_reader"] = registration
    member(result, "SOURCE.json", json.dumps(history, sort_keys=True, indent=2) + "\n")
    return result


def writer(files, registration):
    result = dict(files)
    if "publication167_resume_bindings.py" in result or "adopt167_original.py" in result:
        raise ValueError("current-reader 167 writer enrollment already exists")
    config = dict(registration, original_actor=ORIGINAL_ACTOR)
    member(result, "publication167_resume_bindings.py", "SUCCESSOR = " + repr(config) + "\n")
    result["adopt167_original.py"] = result["adopt167_169.py"]
    member(result, "adopt167_169.py", (HERE / "adopt_current167.py").read_text())

    body = result["publication167.py"][0].decode()
    body = once(body, "from publication167_bindings import BINARY_SHA, OPERATOR, REGISTRATION",
                "from publication167_bindings import BINARY_SHA, OPERATOR, REGISTRATION\n"
                "import publication167_resume_bindings as resume")
    body = once(body, "def ready_fields(directory):", '''
def current_registration():
    successor = resume.SUCCESSOR
    seal = checked(successor["operator"])
    path = Path(successor["operator_binary"]["path"])
    item, = (row for row in seal["members"] if row["name"] == path.name)
    need(path.parent == ROOT / "admission-tools-current-reader-v2" and path.name == OPERATOR.name
         and seal["destination"] == str(path.parent) and item["mode"] == "0555"
         and bound(path) == successor["operator_binary"] and item["sha256"] == bound(path)["sha256"],
         "different current-reader epoch 167 operator")
    acceptance = checked(successor["reader_acceptance"])
    need(acceptance["schema"] == "horizon-current-reader-main-acceptance-v1"
         and acceptance["reader_commit"] == successor["reader_commit"]
         and acceptance["source_artifact_correspondence_accepted"]
         and acceptance["full_and_plugin_capabilities_accepted"],
         "different current-reader epoch 167 qualification")
    return REGISTRATION | successor


def ready_fields(directory):''')
    body = once(body, '    return dict(publication167=REGISTRATION,',
                '''    result = dict(publication167=REGISTRATION,''')
    body = once(body, 'publication167_bindings=bound(directory / "publication167_bindings.py"))',
                '''publication167_bindings=bound(directory / "publication167_bindings.py"))
    binding = directory / Path(resume.__file__).name
    if binding.exists():
        need(bound(binding)["sha256"] == bound(Path(resume.__file__))["sha256"],
             "changed epoch 167 successor binding")
        result.update(publication167=current_registration(),
                      publication167_original=REGISTRATION,
                      publication167_resume_bindings=bound(binding))
    return result''')
    body = once(body, '    raw = subprocess.check_output([binary(), "inspect-owner"], text=True, timeout=30)',
                '''    registered = current_registration()
    raw = subprocess.check_output([registered["operator_binary"]["path"], "inspect-owner"], text=True, timeout=30)''')
    body = once(body, 'result["operator"] == REGISTRATION["operator"]',
                'result["operator"] == registered["operator"]')
    body = once(body, '    need(actor["unit"] == attempt["unit"] == UNIT and attempt["operator"] == REGISTRATION["operator"]',
                '''    old_actor = ref == registered["original_actor"]
    need((old_actor and owner["phase"] == "failed_drained" and attempt["operator"] == REGISTRATION["operator"])
         or (not old_actor and attempt["operator"] == registered["operator"]
             and attempt["successor_reader"] == registered["reader_acceptance"]),
         "different original or current-reader epoch 167 attempt")
    need(actor["unit"] == attempt["unit"] == UNIT''')
    body = once(body, 'subprocess.check_output([binary(), "finish"], text=True, timeout=30)',
                'subprocess.check_output([current_registration()["operator_binary"]["path"], "finish"], text=True, timeout=30)')
    member(result, "publication167.py", body)
    body = result["status_cycle.py"][0].decode()
    body = once(body, "    import publication167_bindings",
                "    import publication167_bindings\n    import publication167_resume_bindings\n    import adopt167_original")
    body = once(body, "            modules += [publication167, publication167_bindings]",
                "            modules += [publication167, publication167_bindings, publication167_resume_bindings, adopt167_original]")
    member(result, "status_cycle.py", body)
    return result
