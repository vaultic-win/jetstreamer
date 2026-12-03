"""Keep the authenticated repair status while the sampled bridge is closed to replay."""

from evidence import checked, need

RECEIPT = None


def matches(original, receipt, bridge):
    if original != RECEIPT or not bridge or bridge["phase"] != "awaiting-terminal":
        return False
    evidence = receipt["owner_evidence"]
    failed = checked(evidence["prior_failed_invocation"])
    prior = checked(evidence["accepted_fleet"])["current_private169_bridge"]
    exit_record = failed["pid1_exit"]
    need(receipt["authenticated_readback"] and receipt["conditional_header"] == "If-Match"
         and receipt["after_status"]["epoch"] == 169 and receipt["after_status"]["phase"] == "verification"
         and evidence["current_phase"] == "repair" and evidence["actual_current_producer_invocation_id"] is None
         and not bridge["transaction_replay_claimed"]
         and bridge["booking"] == prior["booking"]
         and bridge["unit"] == prior["unit"] == failed["producer"]["Id"] == exit_record["UNIT"]
         and failed["producer"]["InvocationID"] == exit_record["INVOCATION_ID"]
         and exit_record["EXIT_STATUS"] == "1", "different epoch 169 repair custody")
    return True
