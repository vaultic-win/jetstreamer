"""Dispatch the inventory-priced epoch 170 continuation with its new native guard."""
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fifth_retry73794079_packages as packages
import fifth_retry73794079_plan as planner
import third_retry73794079_operator as operator


def configure():
    operator.packages=packages
    operator.planner=planner
    operator.third=SimpleNamespace(CONTROL=packages.fifth.CONTROL,DEST=packages.fifth.DEST,SCOPE=packages.SCOPE,
        DRAIN=packages.DRAIN,IID=packages.fifth.IID,READY=packages.fifth.READY,FAILURE_KEY=packages.fifth.FAILURE_KEY)
    operator.PREVIOUS_SCOPE=packages.prior.SCOPE
    operator.SCHEMA='horizon-170-fifth-physical-guard-qualification-v1'
    operator.PROGRAM=Path(__file__).resolve()
    operator.FIXTURE_UNIT='horizon-170-fifth-private-'
    operator.FIXTURE_TIME=['--property=RuntimeMaxSec=180s','--property=TimeoutStopSec=5s']
    operator.metadata_margin=planner.metadata_margin
    operator.PIN_GUARD_INVENTORY=True
    operator.EXTRA_SOURCES=('fourth_retry73794079_operator','fourth_retry73794079_plan','fourth_retry73794079_packages',
        'fourth_retry73794079_receiver','physical170_price','fifth_retry73794079_operator','fifth_retry73794079_plan',
        'fifth_retry73794079_packages','fifth_retry73794079_receiver','physical170_guard_turnover','physical170_guard_build')


if __name__=='__main__':
    os.umask(0o022)
    configure()
    result=operator.main()
    if result is not None: print(json.dumps(result,indent=2),flush=True)

