"""Caller-domain documentation and optional compile-time diagnostics, not rendering."""
DOMAIN_DOC='nc_bit_pulse requires encoded_bit in {0,1}, start_ms >= 0, signal_ms > 0, gap_ms > 0, and start_ms + signal_ms + gap_ms <= 15000. Both durations must be positive; zero-duration pulse calls are outside the acquired contract. nc_finish_sequence accepts end_ms in [0,15000]. Each return value is the timestamp stated in the existing function contract.'
DECLARATIONS='''int nc_bit_pulse(int bit,int start,int signal,int gap)
 __attribute__((diagnose_if(bit<0 || bit>1,"nc_bit_pulse requires encoded_bit 0 or 1","error")))
 __attribute__((diagnose_if(signal<=0 || gap<=0,"nc_bit_pulse requires signal_ms > 0 and gap_ms > 0","error")))
 __attribute__((diagnose_if(start<0 || start>15000 || signal>15000 || gap>15000 || start+signal+gap>15000,"nc_bit_pulse arguments exceed the acquired time domain","error")));
int nc_finish_sequence(int end)
 __attribute__((diagnose_if(end<0 || end>15000,"nc_finish_sequence end_ms must be in [0,15000]","error")));
'''
