"""Public task specifications and reproducible messages; no implementations."""

import numpy as np


MORSE = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',
    ['.-','-...','-.-.','-..','.','..-.','--.','....','..','.---','-.-','.-..','--','-.','---','.--.','--.-','.-.','...','-','..-','...-','.--','-..-','-.--','--..',
     '-----','.----','..---','...--','....-','.....','-....','--...','---..','----.']))
MORSE.update({'.':'.-.-.-', ',':'--..--', '?':'..--..', '/':'-..-.', '-':'-....-', '=':'-...-', '+':'.-.-.', '@':'.--.-.'})
DTMF_ROWS, DTMF_COLUMNS = [697, 770, 852, 941], [1209, 1336, 1477, 1633]
DTMF_KEYS = ['123A', '456B', '789C', '*0#D']


def task(kind, seed=1, modality=None):
    rng = np.random.default_rng(seed)
    common = {'kind': kind, 'seed': seed, 'sample_rate': 8000, 'amplitude_limit': 1.0,
              'runtime_message': 'Read supplied UTF-8 message using input_read; do not hardcode a message'}
    if kind == 'dtmf':
        common.update({'modality': 'audio', 'rows_hz': DTMF_ROWS, 'columns_hz': DTMF_COLUMNS,
                       'key_grid': DTMF_KEYS, 'tone_ms': 100, 'gap_ms': 40,
                       'rule': 'For each input character emit the sum of its row and column sinusoids, then silence. Include the final gap.'})
    elif kind == 'morse':
        common.update({'modality': 'audio', 'codebook': MORSE, 'unit_ms': 35, 'frequency_hz': 623,
                       'rule': 'Uppercase input. Dot=1 unit tone, dash=3 units tone; internal mark gaps=1 unit silence; letter gaps=3 units silence; word gaps=7 units silence. Do not add internal gaps to letter/word gaps. Finish with exactly 3 units of silence. Collapse input whitespace to one word separator.'})
    elif kind == 'invented':
        codes = [format(int(i), '03b') for i in rng.choice(8, 4, replace=False)]
        common.update({'modality': modality or 'audio', 'codebook': dict(zip('ABCD', codes)),
                       'frequencies_hz': [int(rng.integers(350, 700)), int(rng.integers(1100, 1550))],
                       'colors_rgba': [[38,180,70,255], [210,45,160,255]], 'silence_rgba':[0,0,0,255],
                       'bit_ms': int(rng.choice([53,61,73])), 'bit_gap_ms': int(rng.choice([17,23,29])),
                       'symbol_gap_ms': int(rng.choice([83,97,109])), 'frame_width':8, 'frame_height':8,
                       'rule': 'Read A-D symbols. For each codebook bit b, output encoded=b XOR previous_encoded, then update previous_encoded=encoded. Initial previous_encoded=0, persists across all symbols. Encoded 0/1 selects the frequency (audio) or solid RGBA color (visual). Emit bit_ms signal; silence bit_gap_ms between bits in a symbol, symbol_gap_ms after the final bit of each symbol including the final symbol. Visual: emit a frame at each segment start timestamp and a final black frame at exact total duration. Start at timestamp zero.'})
        if modality == 'text':
            common['rule'] = 'Read A-D labels. Look up each three-bit codeword left to right. For every raw bit b, emit the ASCII digit for encoded=b XOR previous_encoded, then update previous_encoded=encoded. Start previous_encoded=0 once and persist it across symbols. Output exactly 3 digits per input label, concatenated without separators, whitespace, NUL or newline, through emit_text. No media or timing is required.'
    else:
        raise ValueError('Unknown task')
    return common


def messages(spec, seed, count=3):
    rng = np.random.default_rng(seed)
    if spec['kind'] == 'dtmf':
        alphabet = ''.join(DTMF_KEYS)
        return [''.join(rng.choice(list(alphabet), 4)) for _ in range(count)]
    if spec['kind'] == 'morse':
        alphabet = list('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
        return [''.join(rng.choice(alphabet, 3)) + ' ' + ''.join(rng.choice(alphabet, 2)) for _ in range(count)]
    return [''.join(rng.choice(list('ABCD'), 4)) for _ in range(count)]


def evaluation_messages(spec,seed,profile='short'):
    """Disjoint, unique messages chosen before generation, never after scoring."""
    if profile=='bounded-lengths':
        if spec['kind']!='invented':raise ValueError('Length profile currently supports only invented protocols')
        from executable.stress import capacity
        limit=capacity(spec);rng=np.random.default_rng(seed+700000)
        development=[];sealed=[];seen=set()
        for collection,lengths in [(development,[4,limit]),(sealed,[1,2,min(17,limit),min(257,limit)])]:
            for length in lengths:
                for _ in range(100):
                    message=''.join(rng.choice(list('ABCD'),length))
                    if message not in seen:break
                else:raise ValueError('Insufficient unique bounded-length inputs')
                seen.add(message);collection.append(message)
        return development,sealed
    if profile!='short':raise ValueError('Unknown evaluation profile')
    development=list(dict.fromkeys(messages(spec,seed+10000,32)))[:2]
    sealed=[m for m in dict.fromkeys(messages(spec,seed+90000,32)) if m not in development][:4]
    if len(development)!=2 or len(sealed)!=4:
        raise ValueError('Insufficient distinct evaluation messages')
    return development,sealed
