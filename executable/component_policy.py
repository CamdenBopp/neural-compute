"""Honest-model vocabulary constraint; Wasmtime remains the security boundary."""
import re
from executable.source_policy import TOKENS


def validate_controller(source,extra_forbidden=()):
    code=TOKENS.sub(lambda match:' '*len(match.group()),source)
    for identifier in ['emit_frame','emit_frame_for_bit','emit_pcm','emit_text',*extra_forbidden]:
        if re.search(r'\b'+identifier+r'\b',code):
            raise ValueError('Constrained output requires the documented top-level component interface; remove candidate references to '+identifier)
