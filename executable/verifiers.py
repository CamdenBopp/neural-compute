"""Independent decoders analyze media, not guest text or claimed parameters."""

import json
from pathlib import Path

import numpy as np
from PIL import Image

from executable.tasks import DTMF_COLUMNS, DTMF_KEYS, DTMF_ROWS, MORSE


class VerificationError(Exception):
    pass


def runs(values):
    start = 0
    for i in range(1, len(values) + 1):
        if i == len(values) or values[i] != values[start]:
            yield values[start], start, i
            start = i


def expect_duration(actual, expected, tolerance=2.1):
    if abs(actual - expected) > tolerance:
        raise VerificationError(f'Duration {actual:.2f} ms; expected {expected:.2f} ms (+/-{tolerance})')


def projections(samples, rate, frequencies):
    times = np.arange(len(samples)) / rate
    return np.array([2 * abs(np.mean(samples * np.exp(-2j * np.pi * frequency * times))) for frequency in frequencies])


def audio_segments(samples, rate):
    if not len(samples) or not np.all(np.isfinite(samples)):
        raise VerificationError('No finite PCM audio')
    hop = rate // 1000
    if len(samples) % hop:
        raise VerificationError('Audio duration must resolve to whole milliseconds')
    energy = np.sqrt(np.mean(samples.reshape(-1, hop) ** 2, axis=1))
    return [(bool(v), float(a), float(b), samples[a*hop:b*hop]) for v, a, b in runs(energy > .025)]


def frequency_label(segment, rate, frequencies):
    amplitudes = projections(segment, rate, frequencies)
    choice = int(np.argmax(amplitudes))
    energy = float(np.mean(segment ** 2))
    explained = amplitudes[choice] ** 2 / (2 * max(energy, 1e-12))
    if explained < .75 or amplitudes[choice] < .08:
        raise VerificationError(f'Signal does not match a permitted carrier (explained energy {explained:.3f})')
    return choice


def decode_dtmf(samples, rate, spec):
    decoded, evidence = [], []
    segments = audio_segments(samples, rate)
    if len(segments) % 2:
        raise VerificationError('Each DTMF digit must end in a silence segment')
    for i in range(0, len(segments), 2):
        active, a, b, tone = segments[i]
        silent, c, d, _ = segments[i+1]
        if not active or silent:
            raise VerificationError('DTMF expects alternating tone and silence')
        expect_duration(b-a, spec['tone_ms'])
        expect_duration(d-c, spec['gap_ms'])
        low, high = projections(tone, rate, DTMF_ROWS), projections(tone, rate, DTMF_COLUMNS)
        row, column = int(np.argmax(low)), int(np.argmax(high))
        fraction = (low[row]**2 + high[column]**2) / (2 * max(float(np.mean(tone**2)), 1e-12))
        if fraction < .80 or min(low[row], high[column]) < .08:
            raise VerificationError('DTMF requires both row and column carriers')
        if sorted(low)[-2] > low[row] * .35 or sorted(high)[-2] > high[column] * .35:
            raise VerificationError('Ambiguous DTMF carriers')
        decoded.append(DTMF_KEYS[row][column])
        evidence.append({'row_hz':DTMF_ROWS[row], 'column_hz':DTMF_COLUMNS[column], 'explained_energy':float(fraction)})
    return ''.join(decoded), evidence


def decode_morse(samples, rate, spec):
    unit = spec['unit_ms']
    inverse = {v:k for k,v in MORSE.items()}
    decoded, marks, evidence = [], '', []
    segments = audio_segments(samples, rate)
    if not segments or not segments[0][0] or segments[-1][0]:
        raise VerificationError('Morse begins with a mark and ends with a letter gap')
    for active, a, b, data in segments:
        duration = b-a
        choices = [1,3] if active else [1,3,7]
        units = min(choices, key=lambda n:abs(duration-unit*n))
        expect_duration(duration, units*unit)
        if active:
            frequency_label(data, rate, [spec['frequency_hz']])
            marks += '.' if units == 1 else '-'
        elif units >= 3:
            if marks not in inverse:
                raise VerificationError('Unknown Morse mark sequence: '+marks)
            decoded.append(inverse[marks])
            marks = ''
            if units == 7:
                decoded.append(' ')
        evidence.append({'active':active, 'units':units})
    if marks:
        raise VerificationError('Unterminated Morse character')
    return ''.join(decoded), evidence


def visual_segments(directory, spec):
    frames = json.loads((Path(directory)/'frames.json').read_text())
    if len(frames) < 2 or frames[0]['timestamp_ms'] != 0:
        raise VerificationError('Visual signal needs a zero-time frame and a final marker')
    colors = [spec['colors_rgba'][0], spec['colors_rgba'][1], spec['silence_rgba']]
    labels = []
    for frame in frames:
        pixels = np.asarray(Image.open(Path(directory)/frame['file']).convert('RGBA')).astype(float)
        if pixels.shape != (spec['frame_height'],spec['frame_width'],4):
            raise VerificationError('Unexpected signal framebuffer dimensions')
        average = pixels.mean(axis=(0,1))
        choice = int(np.argmin([np.max(np.abs(average-c)) for c in colors]))
        if np.max(np.abs(pixels-np.array(colors[choice]))) > 2:
            raise VerificationError('Signal frames must have the specified uniform RGBA color')
        labels.append(choice)
    if labels[-1] != 2:
        raise VerificationError('Final frame must be black')
    result=[]
    for label,a,b in runs(labels[:-1]):
        result.append((label,frames[a]['timestamp_ms'],frames[b]['timestamp_ms']))
    return result


def decode_invented(segments, spec):
    inverse = {v:k for k,v in spec['codebook'].items()}
    previous = 0
    bits, decoded, evidence = '', [], []
    if len(segments) % 2:
        raise VerificationError('Every bit needs a following gap')
    for i in range(0,len(segments),2):
        encoded,a,b = segments[i]
        silence,c,d = segments[i+1]
        if encoded not in [0,1] or silence != 2:
            raise VerificationError('Expected signal bit followed by silence')
        expect_duration(b-a,spec['bit_ms'])
        bits += str(encoded ^ previous)
        previous = encoded
        symbol_end = len(bits) == 3
        expect_duration(d-c,spec['symbol_gap_ms'] if symbol_end else spec['bit_gap_ms'])
        evidence.append({'encoded':encoded,'raw':int(bits[-1]),'start_ms':a,'end_ms':b})
        if symbol_end:
            if bits not in inverse:
                raise VerificationError('Decoded bits outside the new codebook: '+bits)
            decoded.append(inverse[bits]);bits=''
    if bits:
        raise VerificationError('Incomplete artificial-protocol symbol')
    return ''.join(decoded),evidence


def decode_invented_text(text, spec):
    """Invert the submitted bitstream; do not generate a reference implementation."""
    if not text or any(bit not in '01' for bit in text) or len(text)%3:
        raise VerificationError('Expected a nonempty binary digit stream, length divisible by three, without separators')
    inverse={word:label for label,word in spec['codebook'].items()}
    previous=0;word='';decoded=[];evidence=[]
    for index,bit in enumerate(text):
        encoded=int(bit);raw=encoded^previous;previous=encoded;word+=str(raw)
        evidence.append({'index':index,'encoded':encoded,'raw':raw})
        if len(word)==3:
            if word not in inverse:raise VerificationError('Decoded bits outside the new codebook: '+word)
            decoded.append(inverse[word]);word=''
    return ''.join(decoded),evidence


def verify(directory, spec, expected_message, execution):
    try:
        if not execution.get('ok'):
            raise VerificationError('Execution failed: '+execution.get('error','unknown'))
        if spec['modality'] == 'text':
            if spec['kind']!='invented':raise VerificationError('Unsupported text task')
            decoded,evidence=decode_invented_text((Path(directory)/'text.txt').read_text(),spec)
        elif spec['modality'] == 'visual':
            decoded,evidence = decode_invented(visual_segments(directory,spec),spec)
        else:
            rate = execution.get('sample_rate')
            if rate != spec['sample_rate']:
                raise VerificationError('Incorrect or missing PCM sample rate')
            samples = np.fromfile(Path(directory)/'audio.f32',dtype='<f4')
            if spec['kind'] == 'dtmf':decoded,evidence=decode_dtmf(samples,rate,spec)
            elif spec['kind'] == 'morse':decoded,evidence=decode_morse(samples,rate,spec)
            else:
                segments=[]
                for active,a,b,data in audio_segments(samples,rate):
                    segments.append((frequency_label(data,rate,spec['frequencies_hz']) if active else 2,a,b))
                decoded,evidence=decode_invented(segments,spec)
        expected=' '.join(expected_message.upper().split()) if spec['kind']=='morse' else expected_message
        return {'passed':decoded==expected,'decoded':decoded,'expected':expected,'evidence':evidence,
                'error':None if decoded==expected else 'Decoded message mismatch'}
    except (VerificationError,ValueError,OSError,KeyError) as error:
        return {'passed':False,'error':str(error),'expected':expected_message}
