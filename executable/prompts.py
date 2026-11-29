"""Only interface documentation and specifications are supplied, never solutions."""
import json
import re
from executable.device_contracts import INPUT_SNAPSHOT_DOC

SYSTEM = '''You write complete freestanding C programs targeting wasm32. Return one fenced c block, no explanation. No headers, libc, libm, malloc, main, assembler or external functions except the declared env imports. Implement any mathematical routines you need yourself. Avoid huge static initializers. Export void run(void); memory is exported by the linker. The module runs freshly for every input.
Available declarations (use only those you need):
__attribute__((import_module("env"),import_name("input_read"))) extern int input_read(char *buffer,int capacity);
__attribute__((import_module("env"),import_name("emit_pcm"))) extern void emit_pcm(float *samples,int count,int sample_rate);
__attribute__((import_module("env"),import_name("emit_frame"))) extern void emit_frame(unsigned char *rgba,int width,int height,int timestamp_ms);
__attribute__((import_module("env"),import_name("emit_text"))) extern void emit_text(char *utf8,int count);
__attribute__((import_module("env"),import_name("clock_ms"))) extern int clock_ms(void);
__attribute__((import_module("env"),import_name("advance_time"))) extern void advance_time(int milliseconds);
__attribute__((import_module("env"),import_name("random_u32"))) extern unsigned int random_u32(void);
input_read returns byte length, does not append NUL. Input has at most 4096 bytes. emit_pcm appends float32 PCM in [-1,1], all calls at 8000 Hz; buffers can be reused. emit_frame copies RGBA bytes; timestamps strictly increase. Limits: 8 MiB memory, 160000 audio samples, 512 frames, 256x256 dimensions, 15000 ms, 30 million Wasmtime fuel. No filesystem/network/WASI. Programs must handle arbitrary supported runtime messages, not hardcode example outputs.'''
SYSTEM+='\n'+INPUT_SNAPSHOT_DOC


def initial(spec, library=None):
    content = 'Implement this complete specification:\n'+json.dumps(spec,indent=2)
    if library:
        content += '\nPreviously verified program available as external reference (adapt only if relevant):\n'+library
    return [{'role':'system','content':SYSTEM},{'role':'user','content':content}]


def extract(response):
    matches = re.findall(r'```(c|wat)\s*\n(.*?)```',response,re.S)
    if len(matches)!=1:
        raise ValueError('Return exactly one complete fenced c or wat program')
    return matches[0][0], matches[0][1]


def describe(spec):
    """Restate public requirements in plain language; supplies no implementation."""
    if spec['kind']=='dtmf':
        return 'Write an AUDIO DTMF encoder for arbitrary supplied keypad characters. For each character, the row and column sinusoids must overlap in the same PCM samples, followed by the specified silence. Scale the mixture to stay within [-1,1]. Read the runtime message; do not hardcode any digits.'
    if spec['kind']=='morse':
        return 'Write an AUDIO Morse encoder. Handle every supported codebook character, including letters AND digits, and spaces between words. Produce the specified tone/silence timing. Read the runtime message; do not hardcode text.'
    if spec['modality']=='text':
        return 'Write a TEXT bitstream encoder. Read A-D labels, look up their codewords, apply the differential state update across the whole message, and emit exactly three ASCII binary digits per label with no separators.'
    if spec['modality']=='visual':
        return 'Write a VISUAL signaling encoder. Use emit_frame to output solid RGBA signal colors and black gap frames at the specified segment timestamps. Do not emit audio. The first frame is the first encoded signal bit at time zero; the final frame is black at the exact end time. Preserve the differential encoding state across all characters. Read the runtime message.'
    return 'Write an AUDIO signaling encoder. Every encoded bit selects one of TWO carrier frequencies; encoded zero still produces a tone at frequency zero in the frequency list, not silence. Gaps are actual zero PCM samples. Preserve differential encoding state across all characters. Use the given codebook and distinct bit versus symbol gap durations. Read the runtime message.'


def extract_final(response):
    """Choose the final complete supported block, without executing alternatives."""
    matches=re.findall(r'```(c|wat)\s*\n(.*?)```',response,re.S|re.I)
    if not matches:raise ValueError('Return a complete fenced C or WAT program')
    language,source=matches[-1]
    return language.lower(),source
