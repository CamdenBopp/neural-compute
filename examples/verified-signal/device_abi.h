#include <ctype.h>
#include <float.h>
#include <limits.h>
#include <math.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
__attribute__((import_module("env"),import_name("input_read"))) extern int input_read(char *buffer,int capacity);
__attribute__((import_module("env"),import_name("emit_pcm"))) extern void emit_pcm(float *samples,int count,int sample_rate);
__attribute__((import_module("env"),import_name("emit_frame"))) extern void emit_frame(unsigned char *rgba,int width,int height,int timestamp_ms);
__attribute__((import_module("env"),import_name("emit_text"))) extern void emit_text(char *utf8,int count);
__attribute__((import_module("env"),import_name("clock_ms"))) extern int clock_ms(void);
__attribute__((import_module("env"),import_name("advance_time"))) extern void advance_time(int milliseconds);
__attribute__((import_module("env"),import_name("random_u32"))) extern unsigned int random_u32(void);
