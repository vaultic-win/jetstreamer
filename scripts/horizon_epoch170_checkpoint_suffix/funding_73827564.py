"""Price the tenth private epoch 170 replay from the released ninth booking."""
from funding_73807326 import evaluate as direct_booking, physical

OLD = "hourly170_from_73820715_accounting"
CURRENT = "hourly170_from_73827564_accounting"
IID = "8386ffa92d41408b9d2ffd2f3f97e073"


def evaluate(whole, scope, proof, disk, phase):
    return direct_booking(whole, scope, proof, disk, phase, old_key=OLD, current_key=CURRENT, previous_iid=IID)
