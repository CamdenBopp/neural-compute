# Matched audio and visual device check

A hand-written table-driven C controller ran through both WebAssembly backends on all eight fresh codebooks. Each pair used identical controller source, input messages and timing parameters. Each device had its own linked implementation. All 48 messages passed in both media, including the 32 sealed messages. Independent analysis of the PCM and frames recovered the same identity sequence across 4,148 segments. The largest difference in measured segment duration between devices was 0.000 ms.

The median ratio of audio to visual Wasm fuel on the same controller and message was 86.10 (range 13.30–217.19). This measures the executed module, including linked devices. Absolute fuel differences across media therefore include the cost of producing samples or frames.

This calibration establishes that the fresh tasks are executable under the registered limits with identical signal logic in either modality. The controller is a diagnostic written by the experimenter and is excluded from the training and prompt data. Model acquisition and cross-modal generalization have separate scores.

[All paired executions](results.json) · [Controller and decoder checks](run.py)
