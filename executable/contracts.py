"""Plain-language rendering of the same task, with only relevant device docs."""
import json
from executable.compiler_sdk import ABI
from executable.device_contracts import INPUT_SNAPSHOT_DOC


def initial(spec,library=None):
    modality=spec['modality']
    used=['input_read',{'visual':'emit_frame','text':'emit_text'}.get(modality,'emit_pcm')]
    declarations='\n'.join(line for line in ABI.splitlines() if any((' '+name+'(') in line for name in used))
    system='''You write correct C11 programs compiled to WebAssembly. Return one complete fenced c program defining void run(void). The compiler automatically includes the device declarations below. Standard math.h, stdlib.h, string.h, stdint.h, stddef.h, stdbool.h, limits.h, float.h, ctype.h headers and their numerical implementations are available. Use sin/cos from math.h when useful. Never call printf, fprintf, puts, files, OS functions or external tools. All output goes through the specified device. The device copies your buffers; it does not generate signals or graphics. No main function is needed.'''+'\n'+declarations
    common='''Read the runtime message into your own buffer with input_read(buffer,capacity). Its RETURN VALUE is the byte length; input_read does not add a NUL. Every invocation starts with fresh memory. Handle any supported message, not just one example. Maximum input is 4096 bytes; test messages are shorter. Linear memory is limited to 8 MiB. Write the entire implementation yourself.\n'''
    common+=INPUT_SNAPSHOT_DOC+'\n'
    if spec['kind']=='dtmf':
        request=f'''Generate DTMF PCM audio for the supplied keypad string, at 8000 samples/second. Keypad rows are {spec['key_grid']}; row frequencies are {spec['rows_hz']} Hz; column frequencies are {spec['columns_hz']} Hz. For each character produce {spec['tone_ms']} milliseconds of BOTH selected frequencies SIMULTANEOUSLY, mixed into each sample, followed by {spec['gap_ms']} milliseconds of zero-valued samples. Include the final silence. Scale the combined waveform to stay within [-1,1]. emit_pcm appends float32 samples and takes (buffer,count,8000). Distinct characters must select their actual row AND column.\n'''
    elif spec['kind']=='morse':
        request=f'''Generate Morse PCM audio at 8000 samples/second and {spec['frequency_hz']} Hz. Unit length is {spec['unit_ms']} ms. Dot=1 unit tone, dash=3 units tone. Silence between marks in one letter=1 unit, between letters=3 units, between words=7 units. These gaps REPLACE each other, not add together. Finish with exactly 3 units silence. Handle letters case-insensitively, digits, supported punctuation and whitespace. Collapse whitespace between words. The complete character-to-mark mapping is {json.dumps(spec['codebook'])}. emit_pcm(buffer,count,8000) appends float32 PCM in [-1,1].\n'''
    else:
        request=f'''Encode the runtime string of A-D symbols using this exact codebook: {json.dumps(spec['codebook'])}. Read each three-bit codeword string from LEFT TO RIGHT (most significant bit first). A-D are labels; use their provided codewords, not their ordinal numbers. For every raw codebook bit b, encoded_bit = b XOR previous_encoded_bit, then update previous_encoded_bit to that encoded_bit. Start previous_encoded_bit=0 ONCE, and keep it across symbol boundaries. Each bit has a {spec['bit_ms']} ms signal segment and a following silence segment. The silence is {spec['bit_gap_ms']} ms between bits of a symbol, but {spec['symbol_gap_ms']} ms after bit 3 of each symbol, including the last symbol. Do not add both gaps.\n'''
        if modality=='text':
            request=f'''Encode the runtime string of A-D labels using this exact codebook: {json.dumps(spec['codebook'])}. Read each codeword LEFT TO RIGHT. For each raw bit b, encoded_bit = b XOR previous_encoded_bit, then update previous_encoded_bit to that encoded_bit. Initialize previous_encoded_bit=0 ONCE; preserve it across label boundaries. Output the encoded bits as ASCII digits through emit_text(buffer,count). Exactly three digits per input label, concatenated with NO separators, whitespace, NUL or newline. A-D are labels to look up; never extract their ASCII bits. No audio, frames or timing are required.\n'''
        elif modality=='audio':
            request+=f'''Output AUDIO only. Encoded bit 0 selects a sinusoid at {spec['frequencies_hz'][0]} Hz; encoded bit 1 selects {spec['frequencies_hz'][1]} Hz. BOTH bits have a tone; zero is not silence. Silence is zero PCM. Sample rate=8000. emit_pcm(buffer,count,8000) appends float32 PCM, amplitude must stay inside [-1,1].\n'''
        else:
            request+=f'''Output VISUAL frames only. Encoded bit 0 has RGBA {spec['colors_rgba'][0]}, bit 1 has RGBA {spec['colors_rgba'][1]}, and gaps have RGBA {spec['silence_rgba']}. Frame dimensions={spec['frame_width']}x{spec['frame_height']}. Every pixel must be the selected color, including alpha. emit_frame(buffer,width,height,timestamp_ms) copies an RGBA byte buffer. Emit a frame at EVERY signal/gap segment start; the first signal begins at timestamp 0. Timestamps strictly increase. Emit a final black frame at the exact total end timestamp. Do not emit PCM or add an extra initial black frame.\n'''
    content=common+request
    if library:content='Previously verified C program for a DIFFERENT task. Reuse useful computation if relevant, then implement the CURRENT task below.\n```c\n'+library+'\n```\n\nCURRENT TASK:\n'+content
    return [{'role':'system','content':system},{'role':'user','content':content}]
