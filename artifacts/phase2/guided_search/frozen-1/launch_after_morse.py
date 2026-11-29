"""Serialize registered studies; never retry a failed/partial neural actor."""
import json
from pathlib import Path
import time
import traceback

from phase2.search_experiment import checked, no_language_model, smoke, run

root = Path('artifacts/phase2/guided_search/frozen-1')
status = root/'queue-status.json'

def record(state, **fields):
    status.write_text(json.dumps({'state':state, **fields}, indent=2)+'\n')

try:
    checked(root)
    record('waiting_for_morse_driver_exit', parent_study='artifacts/executable/morse-controller/role-binding-1')
    while not no_language_model():
        time.sleep(15)
    record('checking_frozen_prior_probabilities')
    smoke(root)
    record('running_registered_neural_comparison')
    run(root)
    record('complete')
except Exception as error:
    record('stopped_for_inspection', error=type(error).__name__+': '+str(error))
    traceback.print_exc()
    raise
