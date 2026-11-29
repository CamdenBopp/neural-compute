static int output_cursor = 0;
static int finished = 0;

int nc_bit_pulse(int encoded_bit, int start_ms, int signal_ms, int gap_ms) {
    if (finished) __builtin_trap();
    if (start_ms != output_cursor) __builtin_trap();
    if (signal_ms <= 0 || gap_ms <= 0) __builtin_trap();
    if (start_ms + signal_ms + gap_ms > 15000) __builtin_trap();
    if (encoded_bit < 0 || encoded_bit > 1) __builtin_trap();

    int total_duration = signal_ms + gap_ms;
    int sample_count = (total_duration * 8000) / 1000;
    int base_phase = 0;

    // Generate signal: bipolar sine wave at either NC_F0 or NC_F1
    float amplitude = 0.25f;
    float f0 = (float)NC_F0;
    float f1 = (float)NC_F1;
    float freq = encoded_bit ? f1 : f0;
    float angular_freq = 2.0f * M_PI * freq / 8000.0f;

    // Emit signal part
    for (int i = 0; i < sample_count; i++) {
        int sample_ms = i * 1000 / 8000;
        int signal_duration_ms = signal_ms;
        int current_ms = start_ms + i * 1000 / 8000;
        if (current_ms >= start_ms && current_ms < start_ms + signal_ms) {
            float t = (current_ms - start_ms) * 1000.0f / 8000.0f;
            float phase = angular_freq * i;
            float sine = sinf(phase);
            emit_pcm((float[]){amplitude * sine}, 1, 8000);
        } else if (current_ms >= start_ms + signal_ms) {
            // Gap part: zero
            emit_pcm((float[]){0.0f}, 1, 8000);
        }
    }

    output_cursor = start_ms + signal_ms + gap_ms;
    return output_cursor;
}

int nc_finish_sequence(int end_ms) {
    if (finished) __builtin_trap();
    if (output_cursor != end_ms) __builtin_trap();
    finished = 1;
    emit_text("DONE",4); return end_ms;
}

