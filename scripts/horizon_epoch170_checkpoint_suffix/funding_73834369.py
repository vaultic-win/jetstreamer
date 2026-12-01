"""Price the eleventh private epoch 170 replay from the released tenth booking."""
from funding_73807326 import evaluate as direct_booking, physical

OLD = "hourly170_from_73827564_accounting"
CURRENT = "hourly170_from_73834369_accounting"
IID = "6d03580ea08b4a5f8f36209530feba35"


def evaluate(whole, scope, proof, disk, phase):
    return direct_booking(whole, scope, proof, disk, phase, old_key=OLD, current_key=CURRENT, previous_iid=IID)
