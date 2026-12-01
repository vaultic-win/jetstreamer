"""Price the twelfth private epoch 170 replay from the released eleventh booking."""
from funding_73807326 import evaluate as direct_booking, physical

OLD = "hourly170_from_73834369_accounting"
CURRENT = "hourly170_from_73841166_accounting"
IID = "74470f3305f6451389dae9c8b8f585df"


def evaluate(whole, scope, proof, disk, phase):
    return direct_booking(whole, scope, proof, disk, phase, old_key=OLD, current_key=CURRENT, previous_iid=IID)
