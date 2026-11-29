#include <string.h>

void run(void) {
    char buffer[4097];
    int len = input_read(buffer, 4096);
    
    int prev_encoded_bit = 0;
    int cursor = 0;
    
    for (int i = 0; i < len; i++) {
        char c = buffer[i];
        
        if (c == 'A') {
            // "0010" -> bits: 0,0,1,0
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 97);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
        } else if (c == 'B') {
            // "1010" -> bits: 1,0,1,0
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 97);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
        } else if (c == 'C') {
            // "0001" -> bits: 0,0,0,1
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 53, 97);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
        } else if (c == 'D') {
            // "1100" -> bits: 1,1,0,0
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(1 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 1 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 29);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
            cursor = nc_bit_pulse(0 ^ prev_encoded_bit, cursor, 53, 97);
            prev_encoded_bit = 0 ^ prev_encoded_bit;
        } else {
            // Invalid character, skip
            continue;
        }
    }
    
    // Final finish pulse after all symbols
    nc_finish_sequence(cursor);
}
