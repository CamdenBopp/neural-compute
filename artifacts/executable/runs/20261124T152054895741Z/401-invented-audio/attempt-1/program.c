#include <math.h>
#include <string.h>
#include <stdlib.h>

// Global state: previous encoded bit (persists across symbols)
static int prev_encoded_bit = 0;

// Function to look up a symbol and return its 3-bit codeword
int get_codeword_for_symbol(char c) {
    switch (c) {
        case 'A': return 0b001;
        case 'B': return 0b100;
        case 'C': return 0b010;
        case 'D': return 0b011;
        default: return 0;
    }
}

// Convert 3-bit codeword to individual bits (left to right)
void decode_codeword(int codeword, int bits[3]) {
    bits[0] = (codeword >> 2) & 1;
    bits[1] = (codeword >> 1) & 1;
    bits[2] = codeword & 1;
}

// Generate a tone based on encoded bit: 0 -> 649 Hz, 1 -> 1328 Hz
float generate_tone(int bit, int sample_idx, int sample_rate) {
    float freq = bit ? 1328.0f : 649.0f;
    float phase = 2.0f * M_PI * freq / sample_rate * sample_idx;
    return sinf(phase);
}

// Generate silence (0.0)
float silence_sample() {
    return 0.0f;
}

// Generate audio for a single symbol (A, B, C, D)
void generate_symbol_audio(char label, float *out, int *out_idx, int total_samples) {
    int codeword = get_codeword_for_symbol(label);
    int bits[3];
    decode_codeword(codeword, bits);

    // For each bit in the codeword
    for (int i = 0; i < 3; i++) {
        int encoded_bit = bits[i] ^ prev_encoded_bit;
        prev_encoded_bit = encoded_bit;

        // Generate 73 ms tone (73 * 8000 / 1000 = 584 samples)
        int tone_samples = 73 * 8000 / 1000;
        int start = *out_idx;
        int end = start + tone_samples;

        // Clamp to total_samples
        if (end > total_samples) {
            end = total_samples;
        }

        // Fill tone segment
        for (int j = start; j < end; j++) {
            out[j] = generate_tone(encoded_bit, j, 8000);
        }

        *out_idx = end;

        // After each bit, add 17 ms silence (17 * 8000 / 1000 = 136 samples)
        // But only if not the last bit — and we don't add after the 3rd
        if (i < 2) {
            int silence_samples = 17 * 8000 / 1000;
            int silence_start = *out_idx;
            int silence_end = silence_start + silence_samples;

            if (silence_end > total_samples) {
                silence_end = total_samples;
            }

            for (int j = silence_start; j < silence_end; j++) {
                out[j] = silence_sample();
            }

            *out_idx = silence_end;
        }
    }

    // After the 3rd bit, add 97 ms silence (97 * 8000 / 1000 = 776 samples)
    // This happens only once per symbol
    if (*out_idx < total_samples) {
        int silence_samples = 97 * 8000 / 1000;
        int silence_start = *out_idx;
        int silence_end = silence_start + silence_samples;

        if (silence_end > total_samples) {
            silence_end = total_samples;
        }

        for (int j = silence_start; j < silence_end; j++) {
            out[j] = silence_sample();
        }

        *out_idx = silence_end;
    }
}

// Main function: reads input, decodes each symbol, generates audio
void run(void) {
    char buffer[4096];
    int len = input_read(buffer, 4096);

    // Allocate output buffer (max 160000 samples)
    float *audio_buffer = (float*)malloc(160000 * sizeof(float));
    int sample_idx = 0;
    int total_samples = 160000;

    // Reset previous encoded bit
    prev_encoded_bit = 0;

    // Process each character in input
    for (int i = 0; i < len; i++) {
        char c = buffer[i];
        if (c >= 'A' && c <= 'D') {
            generate_symbol_audio(c, audio_buffer, &sample_idx, total_samples);
        } else {
            continue;
        }
    }

    // Emit only up to 160000 samples
    emit_pcm(audio_buffer, sample_idx, 8000);

    // Free allocated memory
    free(audio_buffer);
}
