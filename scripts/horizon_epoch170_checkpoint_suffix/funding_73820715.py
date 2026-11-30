"""Price the ninth private epoch 170 replay from the released eighth booking."""
from funding_73807326 import evaluate as direct_booking, physical

OLD = "hourly170_from_73814094_accounting"
CURRENT = "hourly170_from_73820715_accounting"
IID = "1db01efb659949ea8c68c3503f5a67c7"


def evaluate(whole, scope, proof, disk, phase):
    return direct_booking(whole, scope, proof, disk, phase, old_key=OLD, current_key=CURRENT, previous_iid=IID)
