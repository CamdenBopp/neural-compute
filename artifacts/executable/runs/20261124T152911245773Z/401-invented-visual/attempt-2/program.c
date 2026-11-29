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

// Emit a frame for a given bit (0,1) or silence (0)
void emit_frame_for_bit(int bit, int timestamp_ms) {
    unsigned char rgba[8*8*4]; // 8x8 pixels, 4 bytes per pixel
    int idx = 0;
    for (int i = 0; i < 8; i++) {
        for (int j = 0; j < 8; j++) {
            if (bit == 1) {
                rgba[idx++] = 210;
                rgba[idx++] = 45;
                rgba[idx++] = 160;
                rgba[idx++] = 255;
            } else if (bit == 0) {
                rgba[idx++] = 38;
                rgba[idx++] = 180;
                rgba[idx++] = 70;
                rgba[idx++] = 255;
            } else {
                rgba[idx++] = 0;
                rgba[idx++] = 0;
                rgba[idx++] = 0;
                rgba[idx++] = 255;
            }
        }
    }
    emit_frame(rgba, 8, 8, timestamp_ms);
}

// Main function: reads input, decodes each symbol, generates visual frames
void run(void) {
    char buffer[4096];
    int len = input_read(buffer, 4096);

    int timestamp_ms = 0;

    // Emit first frame at 0 ms (first signal start)
    emit_frame_for_bit(0, 0);

    for (int i = 0; i < len; i++) {
        char c = buffer[i];
        if (c >= 'A' && c <= 'D') {
            int codeword = get_codeword_for_symbol(c);
            int bits[3];
            decode_codeword(codeword, bits);

            // Process each bit in the codeword (left to right)
            for (int bit_idx = 0; bit_idx < 3; bit_idx++) {
                int raw_bit = bits[bit_idx];
                int encoded_bit = raw_bit ^ prev_encoded_bit;
                prev_encoded_bit = encoded_bit;

                // Emit frame for this encoded bit (73 ms signal)
                timestamp_ms += 73;
                emit_frame_for_bit(encoded_bit, timestamp_ms);

                // After each bit, emit 17 ms silence (unless it's the last bit)
                if (bit_idx < 2) {
                    timestamp_ms += 17;
                }
            }

            // After the 3rd bit, emit 97 ms silence
            timestamp_ms += 97;
        }
    }

    // Emit final black frame at the exact total end timestamp
    emit_frame_for_bit(0, timestamp_ms);
}
