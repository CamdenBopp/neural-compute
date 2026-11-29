#include <string.h>

void run(void) {
    char buffer[4097];
    int len = input_read(buffer, 4096);
    
    int prev_encoded_bit = 0;
    int cursor = 0;
    
    for (int i = 0; i < len; i++) {
        char c = buffer[i];
        
        // Map character to codeword
        if (c == 'A') {
            // "0110"
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 73, 90); // 29 + 61 = 90? Wait, no: after 1111, gap is 83 ms after final bit
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 73, 83);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
        } else if (c == 'B') {
            // "1111"
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 73, 83);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
        } else if (c == 'C') {
            // "0010"
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 73, 83);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
        } else if (c == 'D') {
            // "0100"
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 73, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 73, 83);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
        } else {
            // Invalid character, skip
            continue;
        }
    }
    
    // Final finish pulse after all symbols
    nc_finish_sequence(cursor);
}
