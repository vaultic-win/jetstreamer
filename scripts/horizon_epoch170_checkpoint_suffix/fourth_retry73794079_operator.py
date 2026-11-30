"""Dispatch the fourth epoch 170 attempt with the current physical-usage price."""
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fourth_retry73794079_packages as packages
import fourth_retry73794079_plan as planner
import third_retry73794079_operator as operator


def configure():
    operator.packages=packages
    operator.planner=planner
    operator.third=SimpleNamespace(**vars(packages.fourth),SCOPE=packages.SCOPE)
    operator.PREVIOUS_SCOPE=packages.third.SCOPE
    operator.SCHEMA='horizon-170-fourth-gate-private-qualification-v1'
    operator.PROGRAM=Path(__file__).resolve()
    operator.FIXTURE_UNIT='horizon-170-fourth-private-'
    operator.FIXTURE_TIME=['--property=RuntimeMaxSec=180s','--property=TimeoutStopSec=5s']
    operator.metadata_margin=planner.metadata_margin
    operator.EXTRA_SOURCES=('fourth_retry73794079_operator','fourth_retry73794079_plan','fourth_retry73794079_packages',
                            'fourth_retry73794079_receiver','physical170_price')


if __name__=='__main__':
    os.umask(0o022)
    configure()
    result=operator.main()
    if result is not None:
        print(json.dumps(result,indent=2),flush=True)
