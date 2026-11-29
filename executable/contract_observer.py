"""Failure-only guest contract diagnostics; no successful media transformation."""
import re

WRAPPER=r'''
/* NC_CONTRACT_OBSERVER_V1: failure-only, ordinary guest C, not a renderer. */
static int nc_observer_number(char *out,int value){
    char digits[10];int n=0,k=0;
    unsigned int u=value<0?0u-(unsigned int)value:(unsigned int)value;
    if(value<0)out[k++]='-';
    do{digits[n++]=(char)('0'+u%10);u/=10;}while(u);
    while(n)out[k++]=digits[--n];
    return k;
}
static void nc_observer_report(const char *reason,int a,int b,int c,int d,int expected){
    char out[200];int n=0;
    const char *prefix="NC_CONTRACT ";while(*prefix)out[n++]=*prefix++;
    while(*reason)out[n++]=*reason++;
    const int values[5]={a,b,c,d,expected};
    for(int i=0;i<5;i++){out[n++]=' ';n+=nc_observer_number(out+n,values[i]);}
    out[n++]='\n';emit_text(out,n);
}
int nc_bit_pulse(int bit,int start,int signal,int gap){
    const char *reason=0;
    if(finished)reason="pulse_after_finish";
    else if(start!=output_cursor)reason="pulse_cursor";
    else if(signal<=0 || gap<=0)reason="pulse_duration";
    else if((long long)start+signal+gap>15000)reason="pulse_end";
    else if(bit<0 || bit>1)reason="pulse_bit";
    if(reason)nc_observer_report(reason,bit,start,signal,gap,output_cursor);
    return nc_backend_bit_pulse(bit,start,signal,gap);
}
int nc_finish_sequence(int end){
    if(finished)nc_observer_report("finish_after_finish",end,0,0,0,output_cursor);
    else if(end!=output_cursor)nc_observer_report("finish_cursor",end,0,0,0,output_cursor);
    return nc_backend_finish_sequence(end);
}
'''

INTERNAL_SYMBOLS=['nc_backend_bit_pulse','nc_backend_finish_sequence','nc_observer_number','nc_observer_report']
DESCRIPTION=('Failure-only guest diagnostics: NC_CONTRACT <reason> <a> <b> <c> <d> <actual stored cursor>. '
             'For pulse records a,b,c,d are the actual bit,start,signal,gap arguments. For finish records a is the supplied end and b,c,d are unused zeros. '
             'This reports actual attempted arguments and existing backend state, not a target waveform, source edit or correct Morse plan.')


def instrument(source):
    if 'NC_CONTRACT_OBSERVER_V1' in source:raise ValueError('Already instrumented')
    if not all(re.search(r'\bstatic\s+int\s+'+name+r'\s*=',source) for name in ['output_cursor','finished']):
        raise ValueError('Expected the frozen stateful audio backend')
    for name in ['nc_bit_pulse','nc_finish_sequence']:
        pattern=r'\bint\s+('+name+r')(?=\s*\()'
        source,count=re.subn(pattern,lambda m:m.group().replace(name,'nc_backend_'+name.removeprefix('nc_')),source)
        if count!=1:raise ValueError('Expected one backend function definition: '+name)
    return source+WRAPPER


def remove(source):
    if not source.endswith(WRAPPER):raise ValueError('Observer wrapper differs')
    original=source[:-len(WRAPPER)]
    for name in ['nc_bit_pulse','nc_finish_sequence']:
        original=original.replace('nc_backend_'+name.removeprefix('nc_'),name)
    return original
