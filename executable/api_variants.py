"""Explicit interface-only interventions; no signal generation or scheduling."""
import copy

PALETTE_DECLARATIONS='enum { NC_SIGNAL_ZERO = 0, NC_SIGNAL_ONE = 1, NC_GAP = 2 };\n'


def augment_chat(chat,clock=False,named=False):
    chat=copy.deepcopy(chat)
    if clock:
        chat[0]['content']+='\nAdditional existing computer interfaces: int clock_ms(void); void advance_time(int milliseconds). The simulated clock starts at zero. advance_time adds its nonnegative argument to the clock, within the 15000 ms limit. Neither function emits media. emit_frame and the linked frame helper do not change the clock. These declarations are already provided by the compiler.'
    if named:
        chat[0]['content']+='\nThe compiler also provides these palette argument constants; do not redefine them: '+PALETTE_DECLARATIONS+'NC_SIGNAL_ZERO selects the encoded-zero signal color; NC_SIGNAL_ONE selects the encoded-one signal color; NC_GAP selects the black silence color. These are aliases for the same integer arguments in the tested function contract, not new rendering implementations.'
    return chat
