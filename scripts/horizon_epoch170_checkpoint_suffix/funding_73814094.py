"""Price the eighth epoch 170 worker from its signed predecessor and the released compute."""
from funding_73807326 import evaluate as direct_booking
from funding_73800728 import physical


OLD = "hourly170_from_73807326_accounting"
CURRENT = "hourly170_from_73814094_accounting"
IID = "f74ad8cd3b1c46b19911810cdeb7ef99"

def evaluate(whole, scope, proof, disk, phase):
    return direct_booking(whole, scope, proof, disk, phase,
                          old_key=OLD, current_key=CURRENT,
                          previous_iid=IID)
