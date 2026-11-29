"""Teacher-supplied pulse-level constraints derived solely from public task data."""

def describe(spec):
    if spec['kind']!='invented' or spec['modality']!='visual':raise ValueError('Pulse subgoals currently target invented visual protocols')
    return {'assistance':'Supplied execution subgoals, not model-discovered decomposition or C implementation.',
        'per_label_pulse_rows':[{'raw_codeword_bit_index':index,'signal_ms':spec['bit_ms'],'gap_ms':spec['symbol_gap_ms'] if index==2 else spec['bit_gap_ms']} for index in range(3)],
        'binding':'For each label, consume its raw codeword bits left-to-right in this row order. Compute the encoded_bit arguments using the original persistent XOR rule. These three pulse rows already include every signal and silence interval for that label; do not append another symbol-gap pulse.',
        'termination':'After every input label has been processed, emit one finish marker at the timestamp reached after the last pulse.'}
