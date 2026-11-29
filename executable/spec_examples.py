"""Worked numerical specification examples; no implementation or media output."""
import numpy as np


def examples(spec):
    if spec['kind']!='invented':return None
    def trace(text):
        raw=[int(bit) for character in text for bit in spec['codebook'][character]]
        encoded=np.bitwise_xor.accumulate(raw).tolist()
        return {'input_label_string':text,'raw_codeword_bits_left_to_right':raw,
                'encoded_bits_starting_from_zero':encoded,'ending_previous_encoded_bit':encoded[-1]}
    return {'input_representation':'Runtime input consists of A-D label characters, NOT a binary bitstream. Look up each label in the supplied codebook before encoding. Do not extract the ASCII bits of the input byte.',
            'single_symbol_examples':[trace(c) for c in 'ABCD'],
            'two_symbol_state_example':trace('AB'),
            'scope':'Worked examples derived from the public specification. Actual evaluation uses other messages; no C implementation or generated media is supplied.'}
