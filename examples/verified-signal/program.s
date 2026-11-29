	.text
	.file	"program.c"
	.file	1 "./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0" "program.c"
	.functype	sinf (f32) -> (f32)
	.globaltype	__stack_pointer, i32
	.functype	nc_bit_pulse (i32, i32, i32, i32) -> (i32)
	.functype	emit_pcm (i32, i32, i32) -> ()
	.import_module	emit_pcm, env
	.import_name	emit_pcm, emit_pcm
	.functype	nc_finish_sequence (i32) -> (i32)
	.functype	emit_text (i32, i32) -> ()
	.import_module	emit_text, env
	.import_name	emit_text, emit_text
	.functype	run () -> ()
	.functype	input_read (i32, i32) -> (i32)
	.import_module	input_read, env
	.import_name	input_read, input_read
	.section	.text.nc_bit_pulse,"",@
	.hidden	nc_bit_pulse                    # -- Begin function nc_bit_pulse
	.globl	nc_bit_pulse
	.type	nc_bit_pulse,@function
nc_bit_pulse:                           # @nc_bit_pulse
.Lfunc_begin0:
	.loc	1 12 0                          # program.c:12:0
	.functype	nc_bit_pulse (i32, i32, i32, i32) -> (i32)
	.local  	i32, i32, f32
# %bb.0:
	global.get	__stack_pointer
	i32.const	16
	i32.sub 
	local.tee	4
	global.set	__stack_pointer
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- !target-index(0,3)
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- !target-index(0,0)
.Ltmp0:
	.loc	1 13 9 prologue_end             # program.c:13:9
	block   	
	i32.const	0
	i32.load8_u	finished
.Ltmp1:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	0                               # 0: down to label0
.Ltmp2:
# %bb.1:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- !target-index(0,0)
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- !target-index(0,3)
	.loc	1 0 9                           # program.c:0:9
	i32.const	0
.Ltmp3:
	.loc	1 14 21 is_stmt 1               # program.c:14:21
	i32.load	output_cursor
	.loc	1 14 18 is_stmt 0               # program.c:14:18
	local.get	1
	i32.ne  
.Ltmp4:
	.loc	1 14 9                          # program.c:14:9
	br_if   	0                               # 0: down to label0
.Ltmp5:
# %bb.2:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- !target-index(0,0)
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- !target-index(0,3)
	.loc	1 0 9                           # program.c:0:9
	local.get	2
	i32.const	1
.Ltmp6:
	.loc	1 15 19 is_stmt 1               # program.c:15:19
	i32.lt_s
	.loc	1 15 24 is_stmt 0               # program.c:15:24
	br_if   	0                               # 0: down to label0
.Ltmp7:
# %bb.3:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- !target-index(0,0)
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- !target-index(0,3)
	.loc	1 0 24                          # program.c:0:24
	local.get	3
	i32.const	0
	.loc	1 15 24                         # program.c:15:24
	i32.le_s
	br_if   	0                               # 0: down to label0
.Ltmp8:
# %bb.4:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- !target-index(0,0)
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- !target-index(0,3)
	.loc	1 16 18 is_stmt 1               # program.c:16:18
	local.get	3
	local.get	2
	i32.add 
	.loc	1 16 30 is_stmt 0               # program.c:16:30
	local.tee	3
	local.get	1
	i32.add 
	local.tee	5
	i32.const	15001
	.loc	1 16 39                         # program.c:16:39
	i32.ge_s
.Ltmp9:
	.loc	1 16 9                          # program.c:16:9
	br_if   	0                               # 0: down to label0
.Ltmp10:
# %bb.5:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- !target-index(0,0)
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	0
	i32.const	2
.Ltmp11:
	.loc	1 17 25 is_stmt 1               # program.c:17:25
	i32.ge_u
	br_if   	0                               # 0: down to label0
.Ltmp12:
# %bb.6:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- !target-index(0,0)
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- undef
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	.loc	1 0 25 is_stmt 0                # program.c:0:25
	f32.const	0x1.2c62f4p0
	f32.const	0x1.fb7af6p-2
	.loc	1 28 26 is_stmt 1               # program.c:28:26
	local.get	0
	f32.select
	local.set	6
.Ltmp13:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: i <- 0
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- undef
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	local.get	3
	i32.const	3
	.loc	1 20 48 is_stmt 1               # program.c:20:48
	i32.shl 
.Ltmp14:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- !target-index(2,0)
	.loc	1 0 48 is_stmt 0                # program.c:0:48
	local.tee	1
.Ltmp15:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- undef
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- !target-index(0,1)
	i32.const	1
	local.get	1
	i32.const	1
.Ltmp16:
	.loc	1 31 5 is_stmt 1                # program.c:31:5
	i32.gt_u
	i32.select
	local.set	0
	i32.const	0
	local.set	1
.Ltmp17:
.LBB0_7:                                # =>This Inner Loop Header: Depth=1
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	.loc	1 0 5 is_stmt 0                 # program.c:0:5
	loop    	                                # label1:
.Ltmp18:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- undef
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	1
	i32.const	3
.Ltmp19:
	.loc	1 34 46 is_stmt 1               # program.c:34:46
	i32.shr_u
.Ltmp20:
	.loc	1 35 50                         # program.c:35:50
	local.get	2
	i32.ge_s
.Ltmp21:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label3
.Ltmp22:
# %bb.8:                                #   in Loop: Header=BB0_7 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	4
	local.get	6
	local.get	1
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp23:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp24:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp25:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	12
	local.get	4
	i32.const	12
	i32.add 
	local.set	3
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label2
.Ltmp26:
.LBB0_9:                                #   in Loop: Header=BB0_7 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label3:
	local.get	4
	i32.const	0
.Ltmp27:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	8
	local.get	4
	i32.const	8
	i32.add 
	local.set	3
.Ltmp28:
.LBB0_10:                               #   in Loop: Header=BB0_7 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label2:
	local.get	3
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp29:
	local.get	0
	local.get	1
	i32.const	1
.Ltmp30:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp31:
	#DEBUG_VALUE: i <- !target-index(2,1)
	.loc	1 31 23 is_stmt 0               # program.c:31:23
	local.tee	1
.Ltmp32:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,1)
	i32.ne  
.Ltmp33:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label1
.Ltmp34:
# %bb.11:
	#DEBUG_VALUE: i <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	end_loop
.Ltmp35:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	i32.const	0
	local.get	5
	i32.store	output_cursor
	.loc	1 47 5                          # program.c:47:5
	local.get	4
	i32.const	16
	i32.add 
	global.set	__stack_pointer
	local.get	5
	return
.Ltmp36:
.LBB0_12:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- !target-index(0,0)
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- !target-index(0,1)
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- !target-index(0,2)
	.loc	1 0 5 is_stmt 0                 # program.c:0:5
	end_block                               # label0:
	unreachable
	end_function
.Ltmp37:
.Lfunc_end0:
	.file	2 "./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0" "device_abi.h"
                                        # -- End function
	.section	.text.nc_finish_sequence,"",@
	.hidden	nc_finish_sequence              # -- Begin function nc_finish_sequence
	.globl	nc_finish_sequence
	.type	nc_finish_sequence,@function
nc_finish_sequence:                     # @nc_finish_sequence
.Lfunc_begin1:
	.functype	nc_finish_sequence (i32) -> (i32)
# %bb.0:
	#DEBUG_VALUE: nc_finish_sequence:end_ms <- !target-index(0,0)
	.loc	1 51 9 prologue_end is_stmt 1   # program.c:51:9
	block   	
	i32.const	0
	i32.load8_u	finished
.Ltmp38:
	.loc	1 51 9 is_stmt 0                # program.c:51:9
	br_if   	0                               # 0: down to label4
.Ltmp39:
# %bb.1:
	#DEBUG_VALUE: nc_finish_sequence:end_ms <- !target-index(0,0)
	.loc	1 0 9                           # program.c:0:9
	i32.const	0
.Ltmp40:
	.loc	1 52 9 is_stmt 1                # program.c:52:9
	i32.load	output_cursor
	.loc	1 52 23 is_stmt 0               # program.c:52:23
	local.get	0
	i32.ne  
.Ltmp41:
	.loc	1 52 9                          # program.c:52:9
	br_if   	0                               # 0: down to label4
.Ltmp42:
# %bb.2:
	#DEBUG_VALUE: nc_finish_sequence:end_ms <- !target-index(0,0)
	.loc	1 53 14 is_stmt 1               # program.c:53:14
	i32.const	0
	i32.const	1
	i32.store8	finished
	.loc	1 54 5                          # program.c:54:5
	i32.const	.L.str
	i32.const	4
	call	emit_text
.Ltmp43:
	.loc	1 54 26 is_stmt 0               # program.c:54:26
	local.get	0
	return
.Ltmp44:
.LBB1_3:
	#DEBUG_VALUE: nc_finish_sequence:end_ms <- !target-index(0,0)
	.loc	1 0 26                          # program.c:0:26
	end_block                               # label4:
	unreachable
	end_function
.Ltmp45:
.Lfunc_end1:
                                        # -- End function
	.section	.text.run,"",@
	.hidden	run                             # -- Begin function run
	.globl	run
	.type	run,@function
run:                                    # @run
.Lfunc_begin2:
	.loc	1 60 0 is_stmt 1                # program.c:60:0
	.functype	run () -> ()
	.local  	i32, i32, i32, i32, i32, i32, f32, i32, i32, i32
# %bb.0:
	global.get	__stack_pointer
	i32.const	4112
	i32.sub 
	local.tee	0
	global.set	__stack_pointer
.Ltmp46:
	#DEBUG_VALUE: run:len <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- 0
	#DEBUG_VALUE: run:cursor <- 0
	#DEBUG_VALUE: i <- 0
	i32.const	0
	local.set	1
	block   	
	block   	
	local.get	0
	i32.const	4096
.Ltmp47:
	.loc	1 62 15 prologue_end            # program.c:62:15
	call	input_read
.Ltmp48:
	#DEBUG_VALUE: run:len <- !target-index(2,0)
	.loc	1 0 15 is_stmt 0                # program.c:0:15
	local.tee	2
.Ltmp49:
	#DEBUG_VALUE: run:len <- undef
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	i32.const	1
.Ltmp50:
	.loc	1 67 23 is_stmt 1               # program.c:67:23
	i32.lt_s
.Ltmp51:
	.loc	1 67 5 is_stmt 0                # program.c:67:5
	br_if   	0                               # 0: down to label6
.Ltmp52:
# %bb.1:
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: i <- 0
	#DEBUG_VALUE: run:cursor <- 0
	#DEBUG_VALUE: run:prev_encoded_bit <- 0
	.loc	1 0 5                           # program.c:0:5
	i32.const	0
	local.set	3
	i32.const	0
	local.set	4
	i32.const	0
	local.set	1
.Ltmp53:
.LBB2_2:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB2_96 Depth 2
                                        #     Child Loop BB2_103 Depth 2
                                        #     Child Loop BB2_110 Depth 2
                                        #     Child Loop BB2_117 Depth 2
                                        #     Child Loop BB2_66 Depth 2
                                        #     Child Loop BB2_73 Depth 2
                                        #     Child Loop BB2_80 Depth 2
                                        #     Child Loop BB2_87 Depth 2
                                        #     Child Loop BB2_37 Depth 2
                                        #     Child Loop BB2_44 Depth 2
                                        #     Child Loop BB2_51 Depth 2
                                        #     Child Loop BB2_58 Depth 2
                                        #     Child Loop BB2_7 Depth 2
                                        #     Child Loop BB2_14 Depth 2
                                        #     Child Loop BB2_21 Depth 2
                                        #     Child Loop BB2_28 Depth 2
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 68 18 is_stmt 1               # program.c:68:18
	loop    	                                # label7:
.Ltmp54:
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: c <- undef
	block   	
	block   	
	block   	
	block   	
	block   	
	block   	
	local.get	0
	local.get	4
	i32.add 
	i32.load8_u	0
	i32.const	-65
	.loc	1 70 13                         # program.c:70:13
	i32.add 
	br_table 	{0, 1, 2, 3, 5}         # 1: down to label12
                                        # 2: down to label11
                                        # 3: down to label10
                                        # 5: down to label8
.Ltmp55:
.LBB2_3:                                #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 13 is_stmt 0                # program.c:0:13
	end_block                               # label13:
.Ltmp56:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	i32.const	0
.Ltmp57:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp58:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	7                               # 7: down to label5
.Ltmp59:
# %bb.4:                                #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	i32.const	0
.Ltmp60:
	.loc	1 14 21 is_stmt 1               # program.c:14:21
	i32.load	output_cursor
	.loc	1 14 18 is_stmt 0               # program.c:14:18
	local.get	1
	i32.ne  
.Ltmp61:
	.loc	1 14 9                          # program.c:14:9
	br_if   	7                               # 7: down to label5
.Ltmp62:
# %bb.5:                                #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14919
.Ltmp63:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.ge_s
.Ltmp64:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	7                               # 7: down to label5
.Ltmp65:
# %bb.6:                                #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	82
	i32.add 
	local.set	5
.Ltmp66:
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] 82
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	f32.const	0x1.2c62f4p0
	f32.const	0x1.fb7af6p-2
	.loc	1 28 26 is_stmt 1               # program.c:28:26
	local.get	3
	f32.select
	local.set	6
.Ltmp67:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	i32.const	0
	local.set	7
	#DEBUG_VALUE: i <- 0
.Ltmp68:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
.LBB2_7:                                #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label14:
.Ltmp69:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp70:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp71:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label16
.Ltmp72:
# %bb.8:                                #   in Loop: Header=BB2_7 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp73:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp74:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp75:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label15
.Ltmp76:
.LBB2_9:                                #   in Loop: Header=BB2_7 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label16:
	local.get	0
	i32.const	0
.Ltmp77:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp78:
.LBB2_10:                               #   in Loop: Header=BB2_7 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label15:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp79:
	local.get	7
	i32.const	1
.Ltmp80:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp81:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp82:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp83:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label14
.Ltmp84:
# %bb.11:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp85:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp86:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp87:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp88:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	7                               # 7: down to label5
.Ltmp89:
# %bb.12:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14836
.Ltmp90:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.gt_s
.Ltmp91:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	7                               # 7: down to label5
.Ltmp92:
# %bb.13:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	164
	i32.add 
	local.set	5
	i32.const	0
	local.set	7
.Ltmp93:
.LBB2_14:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label17:
.Ltmp94:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp95:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp96:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label19
.Ltmp97:
# %bb.15:                               #   in Loop: Header=BB2_14 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp98:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp99:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp100:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label18
.Ltmp101:
.LBB2_16:                               #   in Loop: Header=BB2_14 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label19:
	local.get	0
	i32.const	0
.Ltmp102:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp103:
.LBB2_17:                               #   in Loop: Header=BB2_14 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label18:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp104:
	local.get	7
	i32.const	1
.Ltmp105:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp106:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp107:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp108:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label17
.Ltmp109:
# %bb.18:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp110:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp111:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- [DW_OP_constu 1, DW_OP_xor, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp112:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp113:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	7                               # 7: down to label5
.Ltmp114:
# %bb.19:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14755
.Ltmp115:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.ge_s
.Ltmp116:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	7                               # 7: down to label5
.Ltmp117:
# %bb.20:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	3
	i32.const	1
	.loc	1 76 0 is_stmt 1                # program.c:76:0
	i32.xor 
	local.set	9
	local.get	1
	i32.const	246
.Ltmp118:
	.loc	1 0 0 is_stmt 0                 # program.c:0:0
	i32.add 
	local.set	5
.Ltmp119:
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] 82
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	f32.const	0x1.fb7af6p-2
	f32.const	0x1.2c62f4p0
	local.get	3
	i32.const	1
	.loc	1 27 18 is_stmt 1               # program.c:27:18
	i32.eq  
	.loc	1 28 26                         # program.c:28:26
	f32.select
	local.set	6
.Ltmp120:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	i32.const	0
	local.set	7
	#DEBUG_VALUE: i <- 0
.Ltmp121:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
.LBB2_21:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label20:
.Ltmp122:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp123:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp124:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label22
.Ltmp125:
# %bb.22:                               #   in Loop: Header=BB2_21 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp126:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp127:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp128:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label21
.Ltmp129:
.LBB2_23:                               #   in Loop: Header=BB2_21 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label22:
	local.get	0
	i32.const	0
.Ltmp130:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp131:
.LBB2_24:                               #   in Loop: Header=BB2_21 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label21:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp132:
	local.get	7
	i32.const	1
.Ltmp133:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp134:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp135:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp136:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label20
.Ltmp137:
# %bb.25:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp138:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp139:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp140:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp141:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	7                               # 7: down to label5
.Ltmp142:
# %bb.26:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14604
.Ltmp143:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.gt_s
.Ltmp144:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	7                               # 7: down to label5
.Ltmp145:
# %bb.27:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	396
	i32.add 
	local.set	1
	i32.const	0
	local.set	7
.Ltmp146:
.LBB2_28:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label23:
.Ltmp147:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp148:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp149:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label25
.Ltmp150:
# %bb.29:                               #   in Loop: Header=BB2_28 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp151:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp152:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp153:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label24
.Ltmp154:
.LBB2_30:                               #   in Loop: Header=BB2_28 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label25:
	local.get	0
	i32.const	0
.Ltmp155:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp156:
.LBB2_31:                               #   in Loop: Header=BB2_28 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label24:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp157:
	local.get	7
	i32.const	1
.Ltmp158:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp159:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp160:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	1200
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp161:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label23
.Ltmp162:
# %bb.32:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp163:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	1
	i32.store	output_cursor
.Ltmp164:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	local.get	9
	local.set	3
.Ltmp165:
	.loc	1 80 9 is_stmt 1                # program.c:80:9
	br      	4                               # 4: down to label8
.Ltmp166:
.LBB2_33:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label12:
.Ltmp167:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- [DW_OP_constu 1, DW_OP_xor, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	i32.const	0
.Ltmp168:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp169:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	6                               # 6: down to label5
.Ltmp170:
# %bb.34:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	i32.const	0
.Ltmp171:
	.loc	1 14 21 is_stmt 1               # program.c:14:21
	i32.load	output_cursor
	.loc	1 14 18 is_stmt 0               # program.c:14:18
	local.get	1
	i32.ne  
.Ltmp172:
	.loc	1 14 9                          # program.c:14:9
	br_if   	6                               # 6: down to label5
.Ltmp173:
# %bb.35:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14919
.Ltmp174:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.ge_s
.Ltmp175:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	6                               # 6: down to label5
.Ltmp176:
# %bb.36:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	82
	i32.add 
	local.set	5
.Ltmp177:
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] 82
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	f32.const	0x1.fb7af6p-2
	f32.const	0x1.2c62f4p0
	local.get	3
	i32.const	1
	.loc	1 27 18 is_stmt 1               # program.c:27:18
	i32.eq  
	.loc	1 28 26                         # program.c:28:26
	f32.select
	local.set	6
.Ltmp178:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	i32.const	0
	local.set	7
	#DEBUG_VALUE: i <- 0
.Ltmp179:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
.LBB2_37:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label26:
.Ltmp180:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp181:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp182:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label28
.Ltmp183:
# %bb.38:                               #   in Loop: Header=BB2_37 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp184:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp185:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp186:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label27
.Ltmp187:
.LBB2_39:                               #   in Loop: Header=BB2_37 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label28:
	local.get	0
	i32.const	0
.Ltmp188:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp189:
.LBB2_40:                               #   in Loop: Header=BB2_37 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label27:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp190:
	local.get	7
	i32.const	1
.Ltmp191:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp192:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp193:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp194:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label26
.Ltmp195:
# %bb.41:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp196:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp197:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- [DW_OP_constu 1, DW_OP_xor, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- [DW_OP_constu 1, DW_OP_xor, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp198:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp199:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	6                               # 6: down to label5
.Ltmp200:
# %bb.42:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14836
.Ltmp201:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.gt_s
.Ltmp202:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	6                               # 6: down to label5
.Ltmp203:
# %bb.43:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	164
	i32.add 
	local.set	5
	i32.const	0
	local.set	7
.Ltmp204:
.LBB2_44:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label29:
.Ltmp205:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp206:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp207:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label31
.Ltmp208:
# %bb.45:                               #   in Loop: Header=BB2_44 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp209:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp210:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp211:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label30
.Ltmp212:
.LBB2_46:                               #   in Loop: Header=BB2_44 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label31:
	local.get	0
	i32.const	0
.Ltmp213:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp214:
.LBB2_47:                               #   in Loop: Header=BB2_44 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label30:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp215:
	local.get	7
	i32.const	1
.Ltmp216:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp217:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp218:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp219:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label29
.Ltmp220:
# %bb.48:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp221:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp222:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- [DW_OP_constu 1, DW_OP_xor, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp223:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp224:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	6                               # 6: down to label5
.Ltmp225:
# %bb.49:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14755
.Ltmp226:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.ge_s
.Ltmp227:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	6                               # 6: down to label5
.Ltmp228:
# %bb.50:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	246
	i32.add 
	local.set	5
.Ltmp229:
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] 82
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	f32.const	0x1.2c62f4p0
	f32.const	0x1.fb7af6p-2
	.loc	1 28 26 is_stmt 1               # program.c:28:26
	local.get	3
	f32.select
	local.set	6
.Ltmp230:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	i32.const	0
	local.set	7
	#DEBUG_VALUE: i <- 0
.Ltmp231:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
.LBB2_51:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label32:
.Ltmp232:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp233:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp234:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label34
.Ltmp235:
# %bb.52:                               #   in Loop: Header=BB2_51 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp236:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp237:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp238:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label33
.Ltmp239:
.LBB2_53:                               #   in Loop: Header=BB2_51 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label34:
	local.get	0
	i32.const	0
.Ltmp240:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp241:
.LBB2_54:                               #   in Loop: Header=BB2_51 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label33:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp242:
	local.get	7
	i32.const	1
.Ltmp243:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp244:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp245:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp246:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label32
.Ltmp247:
# %bb.55:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp248:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp249:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp250:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp251:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	6                               # 6: down to label5
.Ltmp252:
# %bb.56:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14604
.Ltmp253:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.gt_s
.Ltmp254:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	6                               # 6: down to label5
.Ltmp255:
# %bb.57:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	396
	i32.add 
	local.set	1
	i32.const	0
	local.set	7
.Ltmp256:
.LBB2_58:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label35:
.Ltmp257:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp258:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp259:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label37
.Ltmp260:
# %bb.59:                               #   in Loop: Header=BB2_58 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp261:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp262:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp263:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label36
.Ltmp264:
.LBB2_60:                               #   in Loop: Header=BB2_58 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label37:
	local.get	0
	i32.const	0
.Ltmp265:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp266:
.LBB2_61:                               #   in Loop: Header=BB2_58 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label36:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp267:
	local.get	7
	i32.const	1
.Ltmp268:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp269:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp270:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	1200
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp271:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label35
	br      	3                               # 3: down to label9
.Ltmp272:
.LBB2_62:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 5                           # program.c:0:5
	end_loop
	end_block                               # label11:
.Ltmp273:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	i32.const	0
.Ltmp274:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp275:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	5                               # 5: down to label5
.Ltmp276:
# %bb.63:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	i32.const	0
.Ltmp277:
	.loc	1 14 21 is_stmt 1               # program.c:14:21
	i32.load	output_cursor
	.loc	1 14 18 is_stmt 0               # program.c:14:18
	local.get	1
	i32.ne  
.Ltmp278:
	.loc	1 14 9                          # program.c:14:9
	br_if   	5                               # 5: down to label5
.Ltmp279:
# %bb.64:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14919
.Ltmp280:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.ge_s
.Ltmp281:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	5                               # 5: down to label5
.Ltmp282:
# %bb.65:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	82
	i32.add 
	local.set	5
.Ltmp283:
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] 82
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	f32.const	0x1.2c62f4p0
	f32.const	0x1.fb7af6p-2
	.loc	1 28 26 is_stmt 1               # program.c:28:26
	local.get	3
	f32.select
	local.set	6
.Ltmp284:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	i32.const	0
	local.set	7
	#DEBUG_VALUE: i <- 0
.Ltmp285:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
.LBB2_66:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label38:
.Ltmp286:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp287:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp288:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label40
.Ltmp289:
# %bb.67:                               #   in Loop: Header=BB2_66 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp290:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp291:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp292:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label39
.Ltmp293:
.LBB2_68:                               #   in Loop: Header=BB2_66 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label40:
	local.get	0
	i32.const	0
.Ltmp294:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp295:
.LBB2_69:                               #   in Loop: Header=BB2_66 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label39:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp296:
	local.get	7
	i32.const	1
.Ltmp297:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp298:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp299:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp300:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label38
.Ltmp301:
# %bb.70:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp302:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp303:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp304:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp305:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	5                               # 5: down to label5
.Ltmp306:
# %bb.71:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14836
.Ltmp307:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.gt_s
.Ltmp308:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	5                               # 5: down to label5
.Ltmp309:
# %bb.72:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	164
	i32.add 
	local.set	5
	i32.const	0
	local.set	7
.Ltmp310:
.LBB2_73:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label41:
.Ltmp311:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp312:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp313:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label43
.Ltmp314:
# %bb.74:                               #   in Loop: Header=BB2_73 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp315:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp316:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp317:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label42
.Ltmp318:
.LBB2_75:                               #   in Loop: Header=BB2_73 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label43:
	local.get	0
	i32.const	0
.Ltmp319:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp320:
.LBB2_76:                               #   in Loop: Header=BB2_73 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label42:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp321:
	local.get	7
	i32.const	1
.Ltmp322:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp323:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp324:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp325:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label41
.Ltmp326:
# %bb.77:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp327:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp328:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp329:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp330:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	5                               # 5: down to label5
.Ltmp331:
# %bb.78:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14754
.Ltmp332:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.gt_s
.Ltmp333:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	5                               # 5: down to label5
.Ltmp334:
# %bb.79:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	246
	i32.add 
	local.set	5
	i32.const	0
	local.set	7
.Ltmp335:
.LBB2_80:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label44:
.Ltmp336:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp337:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp338:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label46
.Ltmp339:
# %bb.81:                               #   in Loop: Header=BB2_80 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp340:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp341:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp342:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label45
.Ltmp343:
.LBB2_82:                               #   in Loop: Header=BB2_80 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label46:
	local.get	0
	i32.const	0
.Ltmp344:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp345:
.LBB2_83:                               #   in Loop: Header=BB2_80 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label45:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp346:
	local.get	7
	i32.const	1
.Ltmp347:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp348:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp349:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp350:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label44
.Ltmp351:
# %bb.84:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp352:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp353:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- [DW_OP_constu 1, DW_OP_xor, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp354:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp355:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	5                               # 5: down to label5
.Ltmp356:
# %bb.85:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14605
.Ltmp357:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.ge_s
.Ltmp358:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	5                               # 5: down to label5
.Ltmp359:
# %bb.86:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	3
	i32.const	1
	.loc	1 98 0 is_stmt 1                # program.c:98:0
	i32.xor 
	local.set	5
	local.get	1
	i32.const	396
.Ltmp360:
	.loc	1 0 0 is_stmt 0                 # program.c:0:0
	i32.add 
	local.set	1
.Ltmp361:
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 150
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] 150
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	f32.const	0x1.fb7af6p-2
	f32.const	0x1.2c62f4p0
	local.get	3
	i32.const	1
	.loc	1 27 18 is_stmt 1               # program.c:27:18
	i32.eq  
	.loc	1 28 26                         # program.c:28:26
	f32.select
	local.set	6
.Ltmp362:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	i32.const	0
	local.set	7
	#DEBUG_VALUE: i <- 0
.Ltmp363:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 1200
.LBB2_87:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 1200
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 150
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label47:
.Ltmp364:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp365:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp366:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label49
.Ltmp367:
# %bb.88:                               #   in Loop: Header=BB2_87 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 1200
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 150
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp368:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp369:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp370:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label48
.Ltmp371:
.LBB2_89:                               #   in Loop: Header=BB2_87 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 1200
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 150
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label49:
	local.get	0
	i32.const	0
.Ltmp372:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp373:
.LBB2_90:                               #   in Loop: Header=BB2_87 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 1200
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 150
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label48:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp374:
	local.get	7
	i32.const	1
.Ltmp375:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp376:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp377:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	1200
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp378:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label47
.Ltmp379:
# %bb.91:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 1200
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 150
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp380:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	1
	i32.store	output_cursor
.Ltmp381:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	local.get	5
	local.set	3
.Ltmp382:
	.loc	1 100 9 is_stmt 1               # program.c:100:9
	br      	2                               # 2: down to label8
.Ltmp383:
.LBB2_92:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label10:
.Ltmp384:
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- [DW_OP_constu 1, DW_OP_xor, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	i32.const	0
.Ltmp385:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp386:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	4                               # 4: down to label5
.Ltmp387:
# %bb.93:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	i32.const	0
.Ltmp388:
	.loc	1 14 21 is_stmt 1               # program.c:14:21
	i32.load	output_cursor
	.loc	1 14 18 is_stmt 0               # program.c:14:18
	local.get	1
	i32.ne  
.Ltmp389:
	.loc	1 14 9                          # program.c:14:9
	br_if   	4                               # 4: down to label5
.Ltmp390:
# %bb.94:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14919
.Ltmp391:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.ge_s
.Ltmp392:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	4                               # 4: down to label5
.Ltmp393:
# %bb.95:                               #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	82
	i32.add 
	local.set	5
.Ltmp394:
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] 82
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	f32.const	0x1.fb7af6p-2
	f32.const	0x1.2c62f4p0
	local.get	3
	i32.const	1
	.loc	1 27 18 is_stmt 1               # program.c:27:18
	i32.eq  
	.loc	1 28 26                         # program.c:28:26
	f32.select
	local.set	6
.Ltmp395:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	i32.const	0
	local.set	7
	#DEBUG_VALUE: i <- 0
.Ltmp396:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
.LBB2_96:                               #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label50:
.Ltmp397:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp398:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp399:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label52
.Ltmp400:
# %bb.97:                               #   in Loop: Header=BB2_96 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp401:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp402:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp403:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label51
.Ltmp404:
.LBB2_98:                               #   in Loop: Header=BB2_96 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label52:
	local.get	0
	i32.const	0
.Ltmp405:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp406:
.LBB2_99:                               #   in Loop: Header=BB2_96 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label51:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp407:
	local.get	7
	i32.const	1
.Ltmp408:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp409:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp410:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp411:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label50
.Ltmp412:
# %bb.100:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp413:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp414:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- [DW_OP_constu 1, DW_OP_xor, DW_OP_stack_value] undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp415:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp416:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	4                               # 4: down to label5
.Ltmp417:
# %bb.101:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14837
.Ltmp418:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.ge_s
.Ltmp419:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	4                               # 4: down to label5
.Ltmp420:
# %bb.102:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	164
	i32.add 
	local.set	5
.Ltmp421:
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- [DW_OP_constu 3, DW_OP_shl, DW_OP_stack_value] 82
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:freq <- undef
	f32.const	0x1.2c62f4p0
	f32.const	0x1.fb7af6p-2
	.loc	1 28 26 is_stmt 1               # program.c:28:26
	local.get	3
	f32.select
	local.set	6
.Ltmp422:
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	i32.const	0
	local.set	7
	#DEBUG_VALUE: i <- 0
.Ltmp423:
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
.LBB2_103:                              #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label53:
.Ltmp424:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp425:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp426:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label55
.Ltmp427:
# %bb.104:                              #   in Loop: Header=BB2_103 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp428:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp429:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp430:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label54
.Ltmp431:
.LBB2_105:                              #   in Loop: Header=BB2_103 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label55:
	local.get	0
	i32.const	0
.Ltmp432:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp433:
.LBB2_106:                              #   in Loop: Header=BB2_103 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label54:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp434:
	local.get	7
	i32.const	1
.Ltmp435:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp436:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp437:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp438:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label53
.Ltmp439:
# %bb.107:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:sample_count <- 656
	#DEBUG_VALUE: nc_bit_pulse:angular_freq <- !target-index(0,6)
	#DEBUG_VALUE: nc_bit_pulse:f1 <- 1.494000e+03
	#DEBUG_VALUE: nc_bit_pulse:f0 <- 6.310000e+02
	#DEBUG_VALUE: nc_bit_pulse:amplitude <- 2.500000e-01
	#DEBUG_VALUE: nc_bit_pulse:base_phase <- 0
	#DEBUG_VALUE: nc_bit_pulse:total_duration <- 82
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp440:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp441:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp442:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp443:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	4                               # 4: down to label5
.Ltmp444:
# %bb.108:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14754
.Ltmp445:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.gt_s
.Ltmp446:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	4                               # 4: down to label5
.Ltmp447:
# %bb.109:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	246
	i32.add 
	local.set	5
	i32.const	0
	local.set	7
.Ltmp448:
.LBB2_110:                              #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label56:
.Ltmp449:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp450:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp451:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label58
.Ltmp452:
# %bb.111:                              #   in Loop: Header=BB2_110 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp453:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp454:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp455:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label57
.Ltmp456:
.LBB2_112:                              #   in Loop: Header=BB2_110 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label58:
	local.get	0
	i32.const	0
.Ltmp457:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp458:
.LBB2_113:                              #   in Loop: Header=BB2_110 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label57:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp459:
	local.get	7
	i32.const	1
.Ltmp460:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp461:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp462:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	656
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp463:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label56
.Ltmp464:
# %bb.114:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: i <- !target-index(0,7)
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 29
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	i32.const	0
.Ltmp465:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	5
	i32.store	output_cursor
.Ltmp466:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:encoded_bit <- undef
	#DEBUG_VALUE: nc_bit_pulse:start_ms <- undef
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	i32.const	0
.Ltmp467:
	.loc	1 13 9 is_stmt 1                # program.c:13:9
	i32.load8_u	finished
.Ltmp468:
	.loc	1 13 9 is_stmt 0                # program.c:13:9
	br_if   	4                               # 4: down to label5
.Ltmp469:
# %bb.115:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	14604
.Ltmp470:
	.loc	1 16 39 is_stmt 1               # program.c:16:39
	i32.gt_s
.Ltmp471:
	.loc	1 16 9 is_stmt 0                # program.c:16:9
	br_if   	4                               # 4: down to label5
.Ltmp472:
# %bb.116:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	local.get	1
	i32.const	396
	i32.add 
	local.set	1
	i32.const	0
	local.set	7
.Ltmp473:
.LBB2_117:                              #   Parent Loop BB2_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	loop    	                                # label59:
.Ltmp474:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: sample_ms <- [DW_OP_constu 1000, DW_OP_mul, DW_OP_constu 8000, DW_OP_div, DW_OP_stack_value] undef
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: current_ms <- [DW_OP_LLVM_arg 0, DW_OP_constu 3, DW_OP_shr, DW_OP_LLVM_arg 1, DW_OP_plus, DW_OP_stack_value] undef, undef
	block   	
	block   	
	local.get	7
	i32.const	423
.Ltmp475:
	.loc	1 35 50 is_stmt 1               # program.c:35:50
	i32.gt_u
.Ltmp476:
	.loc	1 35 13 is_stmt 0               # program.c:35:13
	br_if   	0                               # 0: down to label61
.Ltmp477:
# %bb.118:                              #   in Loop: Header=BB2_117 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	#DEBUG_VALUE: t <- undef
	.loc	1 37 42 is_stmt 1               # program.c:37:42
	local.get	0
	local.get	6
	local.get	7
	f32.convert_i32_u
	.loc	1 37 40 is_stmt 0               # program.c:37:40
	f32.mul 
.Ltmp478:
	#DEBUG_VALUE: phase <- !target-index(2,1)
	.loc	1 38 26 is_stmt 1               # program.c:38:26
	call	sinf
.Ltmp479:
	#DEBUG_VALUE: phase <- undef
	#DEBUG_VALUE: sine <- !target-index(2,1)
	.loc	1 0 26 is_stmt 0                # program.c:0:26
	f32.const	0x1p-2
	.loc	1 39 42 is_stmt 1               # program.c:39:42
	f32.mul 
.Ltmp480:
	#DEBUG_VALUE: sine <- undef
	.loc	1 39 31 is_stmt 0               # program.c:39:31
	f32.store	4108
	local.get	0
	i32.const	4108
	i32.add 
	local.set	8
	.loc	1 40 9 is_stmt 1                # program.c:40:9
	br      	1                               # 1: down to label60
.Ltmp481:
.LBB2_119:                              #   in Loop: Header=BB2_117 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9 is_stmt 0                 # program.c:0:9
	end_block                               # label61:
	local.get	0
	i32.const	0
.Ltmp482:
	.loc	1 42 31 is_stmt 1               # program.c:42:31
	i32.store	4104
	local.get	0
	i32.const	4104
	i32.add 
	local.set	8
.Ltmp483:
.LBB2_120:                              #   in Loop: Header=BB2_117 Depth=2
	#DEBUG_VALUE: signal_duration_ms <- 53
	#DEBUG_VALUE: nc_bit_pulse:gap_ms <- 97
	#DEBUG_VALUE: nc_bit_pulse:signal_ms <- 53
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 31 is_stmt 0                # program.c:0:31
	end_block                               # label60:
	local.get	8
	i32.const	1
	i32.const	8000
	call	emit_pcm
.Ltmp484:
	local.get	7
	i32.const	1
.Ltmp485:
	.loc	1 31 40 is_stmt 1               # program.c:31:40
	i32.add 
.Ltmp486:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 0 40 is_stmt 0                # program.c:0:40
	local.tee	7
.Ltmp487:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,7)
	i32.const	1200
	.loc	1 31 23                         # program.c:31:23
	i32.ne  
.Ltmp488:
	.loc	1 31 5                          # program.c:31:5
	br_if   	0                               # 0: up to label59
.Ltmp489:
.LBB2_121:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 31 5                          # program.c:31:5
	end_loop
	end_block                               # label9:
	i32.const	0
.Ltmp490:
	.loc	1 46 19 is_stmt 1               # program.c:46:19
	local.get	1
	i32.store	output_cursor
.Ltmp491:
	#DEBUG_VALUE: run:cursor <- undef
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
.LBB2_122:                              #   in Loop: Header=BB2_2 Depth=1
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 19 is_stmt 0                # program.c:0:19
	end_block                               # label8:
.Ltmp492:
	#DEBUG_VALUE: run:prev_encoded_bit <- undef
	#DEBUG_VALUE: run:cursor <- undef
	local.get	4
	i32.const	1
	.loc	1 67 31 is_stmt 1               # program.c:67:31
	i32.add 
.Ltmp493:
	#DEBUG_VALUE: i <- !target-index(2,0)
	.loc	1 67 23 is_stmt 0               # program.c:67:23
	local.tee	4
.Ltmp494:
	#DEBUG_VALUE: i <- undef
	#DEBUG_VALUE: i <- !target-index(0,4)
	local.get	2
	i32.ne  
.Ltmp495:
	.loc	1 67 5                          # program.c:67:5
	br_if   	0                               # 0: up to label7
.Ltmp496:
.LBB2_123:
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	end_loop
	end_block                               # label6:
.Ltmp497:
	#DEBUG_VALUE: nc_finish_sequence:end_ms <- undef
	.loc	1 0 5                           # program.c:0:5
	i32.const	0
.Ltmp498:
	.loc	1 51 9 is_stmt 1                # program.c:51:9
	i32.load8_u	finished
.Ltmp499:
	.loc	1 51 9 is_stmt 0                # program.c:51:9
	br_if   	0                               # 0: down to label5
.Ltmp500:
# %bb.124:
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 52 9 is_stmt 1                # program.c:52:9
	i32.const	0
	i32.load	output_cursor
	.loc	1 52 23 is_stmt 0               # program.c:52:23
	local.get	1
	i32.ne  
.Ltmp501:
	.loc	1 52 9                          # program.c:52:9
	br_if   	0                               # 0: down to label5
.Ltmp502:
# %bb.125:
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 9                           # program.c:0:9
	i32.const	0
	i32.const	1
	.loc	1 53 14 is_stmt 1               # program.c:53:14
	i32.store8	finished
	.loc	1 54 5                          # program.c:54:5
	i32.const	.L.str
	i32.const	4
	call	emit_text
.Ltmp503:
	.loc	1 118 1                         # program.c:118:1
	local.get	0
	i32.const	4112
	i32.add 
	global.set	__stack_pointer
	return
.Ltmp504:
.LBB2_126:
	#DEBUG_VALUE: run:len <- !target-index(0,2)
	.loc	1 0 1 is_stmt 0                 # program.c:0:1
	end_block                               # label5:
	unreachable
	end_function
.Ltmp505:
.Lfunc_end2:
                                        # -- End function
	.type	finished,@object                # @finished
	.section	.bss.finished,"",@
	.p2align	2, 0x0
finished:
	.int8	0                               # 0x0
	.size	finished, 1

	.type	output_cursor,@object           # @output_cursor
	.section	.bss.output_cursor,"",@
	.p2align	2, 0x0
output_cursor:
	.int32	0                               # 0x0
	.size	output_cursor, 4

	.type	.L.str,@object                  # @.str
	.section	.rodata..L.str,"S",@
.L.str:
	.asciz	"DONE"
	.size	.L.str, 5

	.section	.debug_loc,"",@
.Ldebug_loc0:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Lfunc_begin0-.Lfunc_begin0
	.int32	.Ltmp10-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	3                               # 3
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc1:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Lfunc_begin0-.Lfunc_begin0
	.int32	.Ltmp17-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp36-.Lfunc_begin0
	.int32	.Lfunc_end0-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc2:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Lfunc_begin0-.Lfunc_begin0
	.int32	.Ltmp17-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp36-.Lfunc_begin0
	.int32	.Lfunc_end0-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc3:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp14-.Lfunc_begin0
	.int32	.Ltmp15-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp15-.Lfunc_begin0
	.int32	.Ltmp17-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc4:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp12-.Lfunc_begin0
	.int32	.Ltmp36-.Lfunc_begin0
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc5:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp12-.Lfunc_begin0
	.int32	.Ltmp36-.Lfunc_begin0
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc6:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp12-.Lfunc_begin0
	.int32	.Ltmp36-.Lfunc_begin0
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc7:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp12-.Lfunc_begin0
	.int32	.Ltmp36-.Lfunc_begin0
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc8:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp13-.Lfunc_begin0
	.int32	.Ltmp36-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc9:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp13-.Lfunc_begin0
	.int32	.Ltmp17-.Lfunc_begin0
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp31-.Lfunc_begin0
	.int32	.Ltmp32-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp32-.Lfunc_begin0
	.int32	.Ltmp36-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc10:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp23-.Lfunc_begin0
	.int32	.Ltmp24-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc11:
	.int32	-1
	.int32	.Lfunc_begin0                   #   base address
	.int32	.Ltmp24-.Lfunc_begin0
	.int32	.Ltmp25-.Lfunc_begin0
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc12:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp48-.Lfunc_begin2
	.int32	.Ltmp49-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp49-.Lfunc_begin2
	.int32	.Lfunc_end2-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	2                               # 2
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc13:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp46-.Lfunc_begin2
	.int32	.Ltmp53-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc14:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp46-.Lfunc_begin2
	.int32	.Ltmp53-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc15:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp46-.Lfunc_begin2
	.int32	.Ltmp53-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp493-.Lfunc_begin2
	.int32	.Ltmp494-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp494-.Lfunc_begin2
	.int32	.Ltmp496-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	4                               # 4
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc16:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp66-.Lfunc_begin2
	.int32	.Ltmp89-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc17:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp66-.Lfunc_begin2
	.int32	.Ltmp68-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	51                              # DW_OP_lit3
	.int8	36                              # DW_OP_shl
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp68-.Lfunc_begin2
	.int32	.Ltmp89-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	144                             # 656
	.int8	5                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc18:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp66-.Lfunc_begin2
	.int32	.Ltmp89-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc19:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp66-.Lfunc_begin2
	.int32	.Ltmp89-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc20:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp66-.Lfunc_begin2
	.int32	.Ltmp89-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc21:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp66-.Lfunc_begin2
	.int32	.Ltmp89-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc22:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp67-.Lfunc_begin2
	.int32	.Ltmp89-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc23:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp81-.Lfunc_begin2
	.int32	.Ltmp82-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp82-.Lfunc_begin2
	.int32	.Ltmp89-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc24:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp73-.Lfunc_begin2
	.int32	.Ltmp74-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc25:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp74-.Lfunc_begin2
	.int32	.Ltmp75-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc26:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp106-.Lfunc_begin2
	.int32	.Ltmp107-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp107-.Lfunc_begin2
	.int32	.Ltmp114-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc27:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp98-.Lfunc_begin2
	.int32	.Ltmp99-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc28:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp99-.Lfunc_begin2
	.int32	.Ltmp100-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc29:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp119-.Lfunc_begin2
	.int32	.Ltmp142-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc30:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp119-.Lfunc_begin2
	.int32	.Ltmp121-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	51                              # DW_OP_lit3
	.int8	36                              # DW_OP_shl
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp121-.Lfunc_begin2
	.int32	.Ltmp142-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	144                             # 656
	.int8	5                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc31:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp119-.Lfunc_begin2
	.int32	.Ltmp142-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc32:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp119-.Lfunc_begin2
	.int32	.Ltmp142-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc33:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp119-.Lfunc_begin2
	.int32	.Ltmp142-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc34:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp119-.Lfunc_begin2
	.int32	.Ltmp142-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc35:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp120-.Lfunc_begin2
	.int32	.Ltmp142-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc36:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp134-.Lfunc_begin2
	.int32	.Ltmp135-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp135-.Lfunc_begin2
	.int32	.Ltmp142-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc37:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp126-.Lfunc_begin2
	.int32	.Ltmp127-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc38:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp127-.Lfunc_begin2
	.int32	.Ltmp128-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc39:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp159-.Lfunc_begin2
	.int32	.Ltmp160-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp160-.Lfunc_begin2
	.int32	.Ltmp166-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc40:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp151-.Lfunc_begin2
	.int32	.Ltmp152-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc41:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp152-.Lfunc_begin2
	.int32	.Ltmp153-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc42:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp177-.Lfunc_begin2
	.int32	.Ltmp200-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc43:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp177-.Lfunc_begin2
	.int32	.Ltmp179-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	51                              # DW_OP_lit3
	.int8	36                              # DW_OP_shl
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp179-.Lfunc_begin2
	.int32	.Ltmp200-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	144                             # 656
	.int8	5                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc44:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp177-.Lfunc_begin2
	.int32	.Ltmp200-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc45:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp177-.Lfunc_begin2
	.int32	.Ltmp200-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc46:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp177-.Lfunc_begin2
	.int32	.Ltmp200-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc47:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp177-.Lfunc_begin2
	.int32	.Ltmp200-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc48:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp178-.Lfunc_begin2
	.int32	.Ltmp200-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc49:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp192-.Lfunc_begin2
	.int32	.Ltmp193-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp193-.Lfunc_begin2
	.int32	.Ltmp200-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc50:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp184-.Lfunc_begin2
	.int32	.Ltmp185-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc51:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp185-.Lfunc_begin2
	.int32	.Ltmp186-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc52:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp217-.Lfunc_begin2
	.int32	.Ltmp218-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp218-.Lfunc_begin2
	.int32	.Ltmp225-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc53:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp209-.Lfunc_begin2
	.int32	.Ltmp210-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc54:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp210-.Lfunc_begin2
	.int32	.Ltmp211-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc55:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp229-.Lfunc_begin2
	.int32	.Ltmp252-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc56:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp229-.Lfunc_begin2
	.int32	.Ltmp231-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	51                              # DW_OP_lit3
	.int8	36                              # DW_OP_shl
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp231-.Lfunc_begin2
	.int32	.Ltmp252-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	144                             # 656
	.int8	5                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc57:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp229-.Lfunc_begin2
	.int32	.Ltmp252-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc58:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp229-.Lfunc_begin2
	.int32	.Ltmp252-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc59:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp229-.Lfunc_begin2
	.int32	.Ltmp252-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc60:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp229-.Lfunc_begin2
	.int32	.Ltmp252-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc61:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp230-.Lfunc_begin2
	.int32	.Ltmp252-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc62:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp244-.Lfunc_begin2
	.int32	.Ltmp245-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp245-.Lfunc_begin2
	.int32	.Ltmp252-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc63:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp236-.Lfunc_begin2
	.int32	.Ltmp237-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc64:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp237-.Lfunc_begin2
	.int32	.Ltmp238-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc65:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp249-.Lfunc_begin2
	.int32	.Ltmp272-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	53                              # 53
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc66:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp249-.Lfunc_begin2
	.int32	.Ltmp272-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	225                             # 97
	.int8	0                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc67:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp269-.Lfunc_begin2
	.int32	.Ltmp270-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp270-.Lfunc_begin2
	.int32	.Ltmp272-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc68:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp261-.Lfunc_begin2
	.int32	.Ltmp262-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc69:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp262-.Lfunc_begin2
	.int32	.Ltmp263-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc70:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp283-.Lfunc_begin2
	.int32	.Ltmp306-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc71:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp283-.Lfunc_begin2
	.int32	.Ltmp285-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	51                              # DW_OP_lit3
	.int8	36                              # DW_OP_shl
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp285-.Lfunc_begin2
	.int32	.Ltmp306-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	144                             # 656
	.int8	5                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc72:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp283-.Lfunc_begin2
	.int32	.Ltmp306-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc73:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp283-.Lfunc_begin2
	.int32	.Ltmp306-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc74:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp283-.Lfunc_begin2
	.int32	.Ltmp306-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc75:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp283-.Lfunc_begin2
	.int32	.Ltmp306-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc76:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp284-.Lfunc_begin2
	.int32	.Ltmp306-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc77:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp298-.Lfunc_begin2
	.int32	.Ltmp299-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp299-.Lfunc_begin2
	.int32	.Ltmp306-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc78:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp290-.Lfunc_begin2
	.int32	.Ltmp291-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc79:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp291-.Lfunc_begin2
	.int32	.Ltmp292-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc80:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp323-.Lfunc_begin2
	.int32	.Ltmp324-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp324-.Lfunc_begin2
	.int32	.Ltmp331-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc81:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp315-.Lfunc_begin2
	.int32	.Ltmp316-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc82:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp316-.Lfunc_begin2
	.int32	.Ltmp317-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc83:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp348-.Lfunc_begin2
	.int32	.Ltmp349-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp349-.Lfunc_begin2
	.int32	.Ltmp356-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc84:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp340-.Lfunc_begin2
	.int32	.Ltmp341-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc85:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp341-.Lfunc_begin2
	.int32	.Ltmp342-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc86:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp361-.Lfunc_begin2
	.int32	.Ltmp383-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	150                             # 150
	.int8	1                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc87:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp361-.Lfunc_begin2
	.int32	.Ltmp363-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	150                             # 150
	.int8	1                               # 
	.int8	51                              # DW_OP_lit3
	.int8	36                              # DW_OP_shl
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp363-.Lfunc_begin2
	.int32	.Ltmp383-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	176                             # 1200
	.int8	9                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc88:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp361-.Lfunc_begin2
	.int32	.Ltmp383-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc89:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp361-.Lfunc_begin2
	.int32	.Ltmp383-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc90:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp361-.Lfunc_begin2
	.int32	.Ltmp383-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc91:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp361-.Lfunc_begin2
	.int32	.Ltmp383-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc92:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp362-.Lfunc_begin2
	.int32	.Ltmp383-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc93:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp376-.Lfunc_begin2
	.int32	.Ltmp377-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp377-.Lfunc_begin2
	.int32	.Ltmp383-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc94:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp368-.Lfunc_begin2
	.int32	.Ltmp369-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc95:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp369-.Lfunc_begin2
	.int32	.Ltmp370-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc96:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp394-.Lfunc_begin2
	.int32	.Ltmp417-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc97:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp394-.Lfunc_begin2
	.int32	.Ltmp396-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	51                              # DW_OP_lit3
	.int8	36                              # DW_OP_shl
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp396-.Lfunc_begin2
	.int32	.Ltmp417-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	144                             # 656
	.int8	5                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc98:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp394-.Lfunc_begin2
	.int32	.Ltmp417-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc99:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp394-.Lfunc_begin2
	.int32	.Ltmp417-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc100:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp394-.Lfunc_begin2
	.int32	.Ltmp417-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc101:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp394-.Lfunc_begin2
	.int32	.Ltmp417-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc102:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp395-.Lfunc_begin2
	.int32	.Ltmp417-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc103:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp409-.Lfunc_begin2
	.int32	.Ltmp410-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp410-.Lfunc_begin2
	.int32	.Ltmp417-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc104:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp401-.Lfunc_begin2
	.int32	.Ltmp402-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc105:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp402-.Lfunc_begin2
	.int32	.Ltmp403-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc106:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp421-.Lfunc_begin2
	.int32	.Ltmp444-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc107:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp421-.Lfunc_begin2
	.int32	.Ltmp423-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	210                             # 82
	.int8	0                               # 
	.int8	51                              # DW_OP_lit3
	.int8	36                              # DW_OP_shl
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp423-.Lfunc_begin2
	.int32	.Ltmp444-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	144                             # 656
	.int8	5                               # 
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc108:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp421-.Lfunc_begin2
	.int32	.Ltmp444-.Lfunc_begin2
	.int16	3                               # Loc expr size
	.int8	17                              # DW_OP_consts
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc109:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp421-.Lfunc_begin2
	.int32	.Ltmp444-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	0                               #  
	.int8	128                             # €
	.int8	62                              # >
	.int32	0
	.int32	0
.Ldebug_loc110:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp421-.Lfunc_begin2
	.int32	.Ltmp444-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	29 # 
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc111:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp421-.Lfunc_begin2
	.int32	.Ltmp444-.Lfunc_begin2
	.int16	6                               # Loc expr size
	.int8	158                             # DW_OP_implicit_value
	.int8	4                               # 4
	.int8	0                               #  
	.int8	192                             # À
	.int8	186 # º
	.int8	68                              # D
	.int32	0
	.int32	0
.Ldebug_loc112:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp422-.Lfunc_begin2
	.int32	.Ltmp444-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	6                               # 6
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc113:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp436-.Lfunc_begin2
	.int32	.Ltmp437-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp437-.Lfunc_begin2
	.int32	.Ltmp444-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc114:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp428-.Lfunc_begin2
	.int32	.Ltmp429-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc115:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp429-.Lfunc_begin2
	.int32	.Ltmp430-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc116:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp461-.Lfunc_begin2
	.int32	.Ltmp462-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp462-.Lfunc_begin2
	.int32	.Ltmp469-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc117:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp453-.Lfunc_begin2
	.int32	.Ltmp454-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc118:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp454-.Lfunc_begin2
	.int32	.Ltmp455-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc119:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp486-.Lfunc_begin2
	.int32	.Ltmp487-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	0                               # 0
	.int8	159                             # DW_OP_stack_value
	.int32	.Ltmp487-.Lfunc_begin2
	.int32	.Ltmp489-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	0                               # 0
	.int8	7                               # 7
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc120:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp478-.Lfunc_begin2
	.int32	.Ltmp479-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
.Ldebug_loc121:
	.int32	-1
	.int32	.Lfunc_begin2                   #   base address
	.int32	.Ltmp479-.Lfunc_begin2
	.int32	.Ltmp480-.Lfunc_begin2
	.int16	4                               # Loc expr size
	.int8	237                             # DW_OP_WASM_location
	.int8	2                               # 2
	.int8	1                               # 1
	.int8	159                             # DW_OP_stack_value
	.int32	0
	.int32	0
	.section	.debug_abbrev,"",@
	.int8	1                               # Abbreviation Code
	.int8	17                              # DW_TAG_compile_unit
	.int8	1                               # DW_CHILDREN_yes
	.int8	37                              # DW_AT_producer
	.int8	14                              # DW_FORM_strp
	.int8	19                              # DW_AT_language
	.int8	5                               # DW_FORM_data2
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	16                              # DW_AT_stmt_list
	.int8	23                              # DW_FORM_sec_offset
	.int8	27                              # DW_AT_comp_dir
	.int8	14                              # DW_FORM_strp
	.int8	17                              # DW_AT_low_pc
	.int8	1                               # DW_FORM_addr
	.int8	85                              # DW_AT_ranges
	.int8	23                              # DW_FORM_sec_offset
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	2                               # Abbreviation Code
	.int8	52                              # DW_TAG_variable
	.int8	0                               # DW_CHILDREN_no
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	2                               # DW_AT_location
	.int8	24                              # DW_FORM_exprloc
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	3                               # Abbreviation Code
	.int8	1                               # DW_TAG_array_type
	.int8	1                               # DW_CHILDREN_yes
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	4                               # Abbreviation Code
	.int8	33                              # DW_TAG_subrange_type
	.int8	0                               # DW_CHILDREN_no
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	55                              # DW_AT_count
	.int8	11                              # DW_FORM_data1
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	5                               # Abbreviation Code
	.int8	36                              # DW_TAG_base_type
	.int8	0                               # DW_CHILDREN_no
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	62                              # DW_AT_encoding
	.int8	11                              # DW_FORM_data1
	.int8	11                              # DW_AT_byte_size
	.int8	11                              # DW_FORM_data1
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	6                               # Abbreviation Code
	.int8	36                              # DW_TAG_base_type
	.int8	0                               # DW_CHILDREN_no
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	11                              # DW_AT_byte_size
	.int8	11                              # DW_FORM_data1
	.int8	62                              # DW_AT_encoding
	.int8	11                              # DW_FORM_data1
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	7                               # Abbreviation Code
	.int8	52                              # DW_TAG_variable
	.int8	0                               # DW_CHILDREN_no
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	2                               # DW_AT_location
	.int8	24                              # DW_FORM_exprloc
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	8                               # Abbreviation Code
	.int8	46                              # DW_TAG_subprogram
	.int8	1                               # DW_CHILDREN_yes
	.int8	17                              # DW_AT_low_pc
	.int8	1                               # DW_FORM_addr
	.int8	18                              # DW_AT_high_pc
	.int8	6                               # DW_FORM_data4
	.int8	64                              # DW_AT_frame_base
	.int8	24                              # DW_FORM_exprloc
	.ascii	"\227B"                         # DW_AT_GNU_all_call_sites
	.int8	25                              # DW_FORM_flag_present
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	9                               # Abbreviation Code
	.int8	5                               # DW_TAG_formal_parameter
	.int8	0                               # DW_CHILDREN_no
	.int8	2                               # DW_AT_location
	.int8	23                              # DW_FORM_sec_offset
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	10                              # Abbreviation Code
	.int8	5                               # DW_TAG_formal_parameter
	.int8	0                               # DW_CHILDREN_no
	.int8	2                               # DW_AT_location
	.int8	24                              # DW_FORM_exprloc
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	11                              # Abbreviation Code
	.int8	52                              # DW_TAG_variable
	.int8	0                               # DW_CHILDREN_no
	.int8	2                               # DW_AT_location
	.int8	23                              # DW_FORM_sec_offset
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	12                              # Abbreviation Code
	.int8	52                              # DW_TAG_variable
	.int8	0                               # DW_CHILDREN_no
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	13                              # Abbreviation Code
	.int8	11                              # DW_TAG_lexical_block
	.int8	1                               # DW_CHILDREN_yes
	.int8	17                              # DW_AT_low_pc
	.int8	1                               # DW_FORM_addr
	.int8	18                              # DW_AT_high_pc
	.int8	6                               # DW_FORM_data4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	14                              # Abbreviation Code
	.ascii	"\211\202\001"                  # DW_TAG_GNU_call_site
	.int8	0                               # DW_CHILDREN_no
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	17                              # DW_AT_low_pc
	.int8	1                               # DW_FORM_addr
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	15                              # Abbreviation Code
	.int8	46                              # DW_TAG_subprogram
	.int8	1                               # DW_CHILDREN_yes
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	39                              # DW_AT_prototyped
	.int8	25                              # DW_FORM_flag_present
	.int8	60                              # DW_AT_declaration
	.int8	25                              # DW_FORM_flag_present
	.int8	63                              # DW_AT_external
	.int8	25                              # DW_FORM_flag_present
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	16                              # Abbreviation Code
	.int8	5                               # DW_TAG_formal_parameter
	.int8	0                               # DW_CHILDREN_no
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	17                              # Abbreviation Code
	.int8	15                              # DW_TAG_pointer_type
	.int8	0                               # DW_CHILDREN_no
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	18                              # Abbreviation Code
	.int8	46                              # DW_TAG_subprogram
	.int8	1                               # DW_CHILDREN_yes
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	39                              # DW_AT_prototyped
	.int8	25                              # DW_FORM_flag_present
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	63                              # DW_AT_external
	.int8	25                              # DW_FORM_flag_present
	.int8	32                              # DW_AT_inline
	.int8	11                              # DW_FORM_data1
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	19                              # Abbreviation Code
	.int8	5                               # DW_TAG_formal_parameter
	.int8	0                               # DW_CHILDREN_no
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	20                              # Abbreviation Code
	.int8	52                              # DW_TAG_variable
	.int8	0                               # DW_CHILDREN_no
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	21                              # Abbreviation Code
	.int8	11                              # DW_TAG_lexical_block
	.int8	1                               # DW_CHILDREN_yes
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	22                              # Abbreviation Code
	.int8	46                              # DW_TAG_subprogram
	.int8	1                               # DW_CHILDREN_yes
	.int8	17                              # DW_AT_low_pc
	.int8	1                               # DW_FORM_addr
	.int8	18                              # DW_AT_high_pc
	.int8	6                               # DW_FORM_data4
	.int8	64                              # DW_AT_frame_base
	.int8	24                              # DW_FORM_exprloc
	.ascii	"\227B"                         # DW_AT_GNU_all_call_sites
	.int8	25                              # DW_FORM_flag_present
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	39                              # DW_AT_prototyped
	.int8	25                              # DW_FORM_flag_present
	.int8	63                              # DW_AT_external
	.int8	25                              # DW_FORM_flag_present
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	23                              # Abbreviation Code
	.int8	52                              # DW_TAG_variable
	.int8	0                               # DW_CHILDREN_no
	.int8	2                               # DW_AT_location
	.int8	24                              # DW_FORM_exprloc
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	24                              # Abbreviation Code
	.int8	52                              # DW_TAG_variable
	.int8	0                               # DW_CHILDREN_no
	.int8	2                               # DW_AT_location
	.int8	23                              # DW_FORM_sec_offset
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	25                              # Abbreviation Code
	.int8	29                              # DW_TAG_inlined_subroutine
	.int8	1                               # DW_CHILDREN_yes
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	17                              # DW_AT_low_pc
	.int8	1                               # DW_FORM_addr
	.int8	18                              # DW_AT_high_pc
	.int8	6                               # DW_FORM_data4
	.int8	88                              # DW_AT_call_file
	.int8	11                              # DW_FORM_data1
	.int8	89                              # DW_AT_call_line
	.int8	11                              # DW_FORM_data1
	.int8	87                              # DW_AT_call_column
	.int8	11                              # DW_FORM_data1
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	26                              # Abbreviation Code
	.int8	5                               # DW_TAG_formal_parameter
	.int8	0                               # DW_CHILDREN_no
	.int8	28                              # DW_AT_const_value
	.int8	13                              # DW_FORM_sdata
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	27                              # Abbreviation Code
	.int8	52                              # DW_TAG_variable
	.int8	0                               # DW_CHILDREN_no
	.int8	28                              # DW_AT_const_value
	.int8	13                              # DW_FORM_sdata
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	28                              # Abbreviation Code
	.int8	29                              # DW_TAG_inlined_subroutine
	.int8	1                               # DW_CHILDREN_yes
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	85                              # DW_AT_ranges
	.int8	23                              # DW_FORM_sec_offset
	.int8	88                              # DW_AT_call_file
	.int8	11                              # DW_FORM_data1
	.int8	89                              # DW_AT_call_line
	.int8	11                              # DW_FORM_data1
	.int8	87                              # DW_AT_call_column
	.int8	11                              # DW_FORM_data1
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	29                              # Abbreviation Code
	.int8	11                              # DW_TAG_lexical_block
	.int8	1                               # DW_CHILDREN_yes
	.int8	85                              # DW_AT_ranges
	.int8	23                              # DW_FORM_sec_offset
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	30                              # Abbreviation Code
	.int8	29                              # DW_TAG_inlined_subroutine
	.int8	0                               # DW_CHILDREN_no
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	17                              # DW_AT_low_pc
	.int8	1                               # DW_FORM_addr
	.int8	18                              # DW_AT_high_pc
	.int8	6                               # DW_FORM_data4
	.int8	88                              # DW_AT_call_file
	.int8	11                              # DW_FORM_data1
	.int8	89                              # DW_AT_call_line
	.int8	11                              # DW_FORM_data1
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	31                              # Abbreviation Code
	.int8	29                              # DW_TAG_inlined_subroutine
	.int8	0                               # DW_CHILDREN_no
	.int8	49                              # DW_AT_abstract_origin
	.int8	19                              # DW_FORM_ref4
	.int8	17                              # DW_AT_low_pc
	.int8	1                               # DW_FORM_addr
	.int8	18                              # DW_AT_high_pc
	.int8	6                               # DW_FORM_data4
	.int8	88                              # DW_AT_call_file
	.int8	11                              # DW_FORM_data1
	.int8	89                              # DW_AT_call_line
	.int8	11                              # DW_FORM_data1
	.int8	87                              # DW_AT_call_column
	.int8	11                              # DW_FORM_data1
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	32                              # Abbreviation Code
	.int8	46                              # DW_TAG_subprogram
	.int8	1                               # DW_CHILDREN_yes
	.int8	3                               # DW_AT_name
	.int8	14                              # DW_FORM_strp
	.int8	58                              # DW_AT_decl_file
	.int8	11                              # DW_FORM_data1
	.int8	59                              # DW_AT_decl_line
	.int8	11                              # DW_FORM_data1
	.int8	39                              # DW_AT_prototyped
	.int8	25                              # DW_FORM_flag_present
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	60                              # DW_AT_declaration
	.int8	25                              # DW_FORM_flag_present
	.int8	63                              # DW_AT_external
	.int8	25                              # DW_FORM_flag_present
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	33                              # Abbreviation Code
	.int8	33                              # DW_TAG_subrange_type
	.int8	0                               # DW_CHILDREN_no
	.int8	73                              # DW_AT_type
	.int8	19                              # DW_FORM_ref4
	.int8	55                              # DW_AT_count
	.int8	5                               # DW_FORM_data2
	.int8	0                               # EOM(1)
	.int8	0                               # EOM(2)
	.int8	0                               # EOM(3)
	.section	.debug_info,"",@
.Lcu_begin0:
	.int32	.Ldebug_info_end0-.Ldebug_info_start0 # Length of Unit
.Ldebug_info_start0:
	.int16	4                               # DWARF version number
	.int32	.debug_abbrev0                  # Offset Into Abbrev. Section
	.int8	4                               # Address Size (in bytes)
	.int8	1                               # Abbrev [1] 0xb:0xbb3 DW_TAG_compile_unit
	.int32	.Linfo_string0                  # DW_AT_producer
	.int16	29                              # DW_AT_language
	.int32	.Linfo_string1                  # DW_AT_name
	.int32	.Lline_table_start0             # DW_AT_stmt_list
	.int32	.Linfo_string2                  # DW_AT_comp_dir
	.int32	0                               # DW_AT_low_pc
	.int32	.Ldebug_ranges4                 # DW_AT_ranges
	.int8	2                               # Abbrev [2] 0x26:0xd DW_TAG_variable
	.int32	51                              # DW_AT_type
	.int8	1                               # DW_AT_decl_file
	.int8	54                              # DW_AT_decl_line
	.int8	5                               # DW_AT_location
	.int8	3
	.int32	.L.str
	.int8	3                               # Abbrev [3] 0x33:0xc DW_TAG_array_type
	.int32	63                              # DW_AT_type
	.int8	4                               # Abbrev [4] 0x38:0x6 DW_TAG_subrange_type
	.int32	70                              # DW_AT_type
	.int8	5                               # DW_AT_count
	.int8	0                               # End Of Children Mark
	.int8	5                               # Abbrev [5] 0x3f:0x7 DW_TAG_base_type
	.int32	.Linfo_string3                  # DW_AT_name
	.int8	6                               # DW_AT_encoding
	.int8	1                               # DW_AT_byte_size
	.int8	6                               # Abbrev [6] 0x46:0x7 DW_TAG_base_type
	.int32	.Linfo_string4                  # DW_AT_name
	.int8	8                               # DW_AT_byte_size
	.int8	7                               # DW_AT_encoding
	.int8	7                               # Abbrev [7] 0x4d:0x18 DW_TAG_variable
	.int32	.Linfo_string5                  # DW_AT_name
	.int32	101                             # DW_AT_type
	.int8	1                               # DW_AT_decl_file
	.int8	10                              # DW_AT_decl_line
	.int8	12                              # DW_AT_location
	.int8	3
	.int32	finished
	.int8	148
	.int8	1
	.int8	49
	.int8	30
	.int8	48
	.int8	34
	.int8	159
	.int8	5                               # Abbrev [5] 0x65:0x7 DW_TAG_base_type
	.int32	.Linfo_string6                  # DW_AT_name
	.int8	5                               # DW_AT_encoding
	.int8	4                               # DW_AT_byte_size
	.int8	7                               # Abbrev [7] 0x6c:0x11 DW_TAG_variable
	.int32	.Linfo_string7                  # DW_AT_name
	.int32	101                             # DW_AT_type
	.int8	1                               # DW_AT_decl_file
	.int8	9                               # DW_AT_decl_line
	.int8	5                               # DW_AT_location
	.int8	3
	.int32	output_cursor
	.int8	5                               # Abbrev [5] 0x7d:0x7 DW_TAG_base_type
	.int32	.Linfo_string8                  # DW_AT_name
	.int8	4                               # DW_AT_encoding
	.int8	4                               # DW_AT_byte_size
	.int8	8                               # Abbrev [8] 0x84:0xce DW_TAG_subprogram
	.int32	.Lfunc_begin0                   # DW_AT_low_pc
	.int32	.Lfunc_end0-.Lfunc_begin0       # DW_AT_high_pc
	.int8	4                               # DW_AT_frame_base
	.int8	237
	.int8	0
	.int8	4
	.int8	159
                                        # DW_AT_GNU_all_call_sites
	.int32	430                             # DW_AT_abstract_origin
	.int8	9                               # Abbrev [9] 0x96:0x9 DW_TAG_formal_parameter
	.int32	.Ldebug_loc2                    # DW_AT_location
	.int32	442                             # DW_AT_abstract_origin
	.int8	9                               # Abbrev [9] 0x9f:0x9 DW_TAG_formal_parameter
	.int32	.Ldebug_loc1                    # DW_AT_location
	.int32	453                             # DW_AT_abstract_origin
	.int8	10                              # Abbrev [10] 0xa8:0xa DW_TAG_formal_parameter
	.int8	4                               # DW_AT_location
	.int8	237
	.int8	0
	.int8	2
	.int8	159
	.int32	464                             # DW_AT_abstract_origin
	.int8	9                               # Abbrev [9] 0xb2:0x9 DW_TAG_formal_parameter
	.int32	.Ldebug_loc0                    # DW_AT_location
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xbb:0x9 DW_TAG_variable
	.int32	.Ldebug_loc3                    # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xc4:0x9 DW_TAG_variable
	.int32	.Ldebug_loc4                    # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xcd:0x9 DW_TAG_variable
	.int32	.Ldebug_loc5                    # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xd6:0x9 DW_TAG_variable
	.int32	.Ldebug_loc6                    # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xdf:0x9 DW_TAG_variable
	.int32	.Ldebug_loc7                    # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xe8:0x9 DW_TAG_variable
	.int32	.Ldebug_loc8                    # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	12                              # Abbrev [12] 0xf1:0x5 DW_TAG_variable
	.int32	486                             # DW_AT_abstract_origin
	.int8	12                              # Abbrev [12] 0xf6:0x5 DW_TAG_variable
	.int32	563                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0xfb:0x4d DW_TAG_lexical_block
	.int32	.Ltmp16                         # DW_AT_low_pc
	.int32	.Ltmp35-.Ltmp16                 # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x104:0x9 DW_TAG_variable
	.int32	.Ldebug_loc9                    # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x10d:0x3a DW_TAG_lexical_block
	.int32	.Ltmp19                         # DW_AT_low_pc
	.int32	.Ltmp30-.Ltmp19                 # DW_AT_high_pc
	.int8	12                              # Abbrev [12] 0x116:0x5 DW_TAG_variable
	.int32	598                             # DW_AT_abstract_origin
	.int8	12                              # Abbrev [12] 0x11b:0x5 DW_TAG_variable
	.int32	587                             # DW_AT_abstract_origin
	.int8	12                              # Abbrev [12] 0x120:0x5 DW_TAG_variable
	.int32	609                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x125:0x21 DW_TAG_lexical_block
	.int32	.Ltmp22                         # DW_AT_low_pc
	.int32	.Ltmp26-.Ltmp22                 # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x12e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc10                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x137:0x9 DW_TAG_variable
	.int32	.Ldebug_loc11                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	12                              # Abbrev [12] 0x140:0x5 DW_TAG_variable
	.int32	643                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	14                              # Abbrev [14] 0x148:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp29                         # DW_AT_low_pc
	.int8	0                               # End Of Children Mark
	.int8	15                              # Abbrev [15] 0x152:0x17 DW_TAG_subprogram
	.int32	.Linfo_string9                  # DW_AT_name
	.int8	2                               # DW_AT_decl_file
	.int8	11                              # DW_AT_decl_line
                                        # DW_AT_prototyped
                                        # DW_AT_declaration
                                        # DW_AT_external
	.int8	16                              # Abbrev [16] 0x159:0x5 DW_TAG_formal_parameter
	.int32	361                             # DW_AT_type
	.int8	16                              # Abbrev [16] 0x15e:0x5 DW_TAG_formal_parameter
	.int32	101                             # DW_AT_type
	.int8	16                              # Abbrev [16] 0x163:0x5 DW_TAG_formal_parameter
	.int32	101                             # DW_AT_type
	.int8	0                               # End Of Children Mark
	.int8	17                              # Abbrev [17] 0x169:0x5 DW_TAG_pointer_type
	.int32	125                             # DW_AT_type
	.int8	8                               # Abbrev [8] 0x16e:0x29 DW_TAG_subprogram
	.int32	.Lfunc_begin1                   # DW_AT_low_pc
	.int32	.Lfunc_end1-.Lfunc_begin1       # DW_AT_high_pc
	.int8	7                               # DW_AT_frame_base
	.int8	237
	.int8	3
	.int32	__stack_pointer
	.int8	159
                                        # DW_AT_GNU_all_call_sites
	.int32	658                             # DW_AT_abstract_origin
	.int8	10                              # Abbrev [10] 0x183:0xa DW_TAG_formal_parameter
	.int8	4                               # DW_AT_location
	.int8	237
	.int8	0
	.int8	0
	.int8	159
	.int32	670                             # DW_AT_abstract_origin
	.int8	14                              # Abbrev [14] 0x18d:0x9 DW_TAG_GNU_call_site
	.int32	407                             # DW_AT_abstract_origin
	.int32	.Ltmp43                         # DW_AT_low_pc
	.int8	0                               # End Of Children Mark
	.int8	15                              # Abbrev [15] 0x197:0x12 DW_TAG_subprogram
	.int32	.Linfo_string10                 # DW_AT_name
	.int8	2                               # DW_AT_decl_file
	.int8	13                              # DW_AT_decl_line
                                        # DW_AT_prototyped
                                        # DW_AT_declaration
                                        # DW_AT_external
	.int8	16                              # Abbrev [16] 0x19e:0x5 DW_TAG_formal_parameter
	.int32	425                             # DW_AT_type
	.int8	16                              # Abbrev [16] 0x1a3:0x5 DW_TAG_formal_parameter
	.int32	101                             # DW_AT_type
	.int8	0                               # End Of Children Mark
	.int8	17                              # Abbrev [17] 0x1a9:0x5 DW_TAG_pointer_type
	.int32	63                              # DW_AT_type
	.int8	18                              # Abbrev [18] 0x1ae:0xe4 DW_TAG_subprogram
	.int32	.Linfo_string11                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	12                              # DW_AT_decl_line
                                        # DW_AT_prototyped
	.int32	101                             # DW_AT_type
                                        # DW_AT_external
	.int8	1                               # DW_AT_inline
	.int8	19                              # Abbrev [19] 0x1ba:0xb DW_TAG_formal_parameter
	.int32	.Linfo_string12                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	12                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	19                              # Abbrev [19] 0x1c5:0xb DW_TAG_formal_parameter
	.int32	.Linfo_string13                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	12                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	19                              # Abbrev [19] 0x1d0:0xb DW_TAG_formal_parameter
	.int32	.Linfo_string14                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	12                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	19                              # Abbrev [19] 0x1db:0xb DW_TAG_formal_parameter
	.int32	.Linfo_string15                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	12                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x1e6:0xb DW_TAG_variable
	.int32	.Linfo_string16                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	19                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x1f1:0xb DW_TAG_variable
	.int32	.Linfo_string17                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	20                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x1fc:0xb DW_TAG_variable
	.int32	.Linfo_string18                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	21                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x207:0xb DW_TAG_variable
	.int32	.Linfo_string19                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	24                              # DW_AT_decl_line
	.int32	125                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x212:0xb DW_TAG_variable
	.int32	.Linfo_string20                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	25                              # DW_AT_decl_line
	.int32	125                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x21d:0xb DW_TAG_variable
	.int32	.Linfo_string21                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	26                              # DW_AT_decl_line
	.int32	125                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x228:0xb DW_TAG_variable
	.int32	.Linfo_string22                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	28                              # DW_AT_decl_line
	.int32	125                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x233:0xb DW_TAG_variable
	.int32	.Linfo_string23                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	27                              # DW_AT_decl_line
	.int32	125                             # DW_AT_type
	.int8	21                              # Abbrev [21] 0x23e:0x53 DW_TAG_lexical_block
	.int8	20                              # Abbrev [20] 0x23f:0xb DW_TAG_variable
	.int32	.Linfo_string24                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	31                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	21                              # Abbrev [21] 0x24a:0x46 DW_TAG_lexical_block
	.int8	20                              # Abbrev [20] 0x24b:0xb DW_TAG_variable
	.int32	.Linfo_string25                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	33                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x256:0xb DW_TAG_variable
	.int32	.Linfo_string26                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	32                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x261:0xb DW_TAG_variable
	.int32	.Linfo_string27                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	34                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	21                              # Abbrev [21] 0x26c:0x23 DW_TAG_lexical_block
	.int8	20                              # Abbrev [20] 0x26d:0xb DW_TAG_variable
	.int32	.Linfo_string28                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	37                              # DW_AT_decl_line
	.int32	125                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x278:0xb DW_TAG_variable
	.int32	.Linfo_string29                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	38                              # DW_AT_decl_line
	.int32	125                             # DW_AT_type
	.int8	20                              # Abbrev [20] 0x283:0xb DW_TAG_variable
	.int32	.Linfo_string30                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	36                              # DW_AT_decl_line
	.int32	125                             # DW_AT_type
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	18                              # Abbrev [18] 0x292:0x18 DW_TAG_subprogram
	.int32	.Linfo_string31                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	50                              # DW_AT_decl_line
                                        # DW_AT_prototyped
	.int32	101                             # DW_AT_type
                                        # DW_AT_external
	.int8	1                               # DW_AT_inline
	.int8	19                              # Abbrev [19] 0x29e:0xb DW_TAG_formal_parameter
	.int32	.Linfo_string32                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	50                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	0                               # End Of Children Mark
	.int8	22                              # Abbrev [22] 0x2aa:0x8f0 DW_TAG_subprogram
	.int32	.Lfunc_begin2                   # DW_AT_low_pc
	.int32	.Lfunc_end2-.Lfunc_begin2       # DW_AT_high_pc
	.int8	4                               # DW_AT_frame_base
	.int8	237
	.int8	0
	.int8	0
	.int8	159
                                        # DW_AT_GNU_all_call_sites
	.int32	.Linfo_string34                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	60                              # DW_AT_decl_line
                                        # DW_AT_prototyped
                                        # DW_AT_external
	.int8	23                              # Abbrev [23] 0x2be:0xe DW_TAG_variable
	.int8	2                               # DW_AT_location
	.int8	145
	.int8	0
	.int32	.Linfo_string35                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	61                              # DW_AT_decl_line
	.int32	2992                            # DW_AT_type
	.int8	24                              # Abbrev [24] 0x2cc:0xf DW_TAG_variable
	.int32	.Ldebug_loc12                   # DW_AT_location
	.int32	.Linfo_string36                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	62                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	24                              # Abbrev [24] 0x2db:0xf DW_TAG_variable
	.int32	.Ldebug_loc13                   # DW_AT_location
	.int32	.Linfo_string37                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	64                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	24                              # Abbrev [24] 0x2ea:0xf DW_TAG_variable
	.int32	.Ldebug_loc14                   # DW_AT_location
	.int32	.Linfo_string38                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	65                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	13                              # Abbrev [13] 0x2f9:0x7ee DW_TAG_lexical_block
	.int32	.Ltmp50                         # DW_AT_low_pc
	.int32	.Ltmp498-.Ltmp50                # DW_AT_high_pc
	.int8	24                              # Abbrev [24] 0x302:0xf DW_TAG_variable
	.int32	.Ldebug_loc15                   # DW_AT_location
	.int32	.Linfo_string24                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	67                              # DW_AT_decl_line
	.int32	101                             # DW_AT_type
	.int8	13                              # Abbrev [13] 0x311:0x7d5 DW_TAG_lexical_block
	.int32	.Ltmp53                         # DW_AT_low_pc
	.int32	.Ltmp491-.Ltmp53                # DW_AT_high_pc
	.int8	20                              # Abbrev [20] 0x31a:0xb DW_TAG_variable
	.int32	.Linfo_string39                 # DW_AT_name
	.int8	1                               # DW_AT_decl_file
	.int8	68                              # DW_AT_decl_line
	.int32	63                              # DW_AT_type
	.int8	25                              # Abbrev [25] 0x325:0x9b DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp57                         # DW_AT_low_pc
	.int32	.Ltmp87-.Ltmp57                 # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	72                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x335:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x33b:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x341:0x9 DW_TAG_variable
	.int32	.Ldebug_loc16                   # DW_AT_location
	.int32	486                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x34a:0x9 DW_TAG_variable
	.int32	.Ldebug_loc17                   # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x353:0x9 DW_TAG_variable
	.int32	.Ldebug_loc18                   # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x35c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc19                   # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x365:0x9 DW_TAG_variable
	.int32	.Ldebug_loc20                   # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x36e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc21                   # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x377:0x9 DW_TAG_variable
	.int32	.Ldebug_loc22                   # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x380:0x3f DW_TAG_lexical_block
	.int32	.Ltmp70                         # DW_AT_low_pc
	.int32	.Ltmp85-.Ltmp70                 # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x389:0x9 DW_TAG_variable
	.int32	.Ldebug_loc23                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x392:0x2c DW_TAG_lexical_block
	.int32	.Ltmp70                         # DW_AT_low_pc
	.int32	.Ltmp80-.Ltmp70                 # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x39b:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x3a1:0x1c DW_TAG_lexical_block
	.int32	.Ltmp72                         # DW_AT_low_pc
	.int32	.Ltmp76-.Ltmp72                 # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x3aa:0x9 DW_TAG_variable
	.int32	.Ldebug_loc24                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x3b3:0x9 DW_TAG_variable
	.int32	.Ldebug_loc25                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x3c0:0x5c DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp87                         # DW_AT_low_pc
	.int32	.Ltmp112-.Ltmp87                # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	74                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x3d0:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x3d6:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x3dc:0x3f DW_TAG_lexical_block
	.int32	.Ltmp95                         # DW_AT_low_pc
	.int32	.Ltmp110-.Ltmp95                # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x3e5:0x9 DW_TAG_variable
	.int32	.Ldebug_loc26                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x3ee:0x2c DW_TAG_lexical_block
	.int32	.Ltmp95                         # DW_AT_low_pc
	.int32	.Ltmp105-.Ltmp95                # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x3f7:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x3fd:0x1c DW_TAG_lexical_block
	.int32	.Ltmp97                         # DW_AT_low_pc
	.int32	.Ltmp101-.Ltmp97                # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x406:0x9 DW_TAG_variable
	.int32	.Ldebug_loc27                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x40f:0x9 DW_TAG_variable
	.int32	.Ldebug_loc28                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	28                              # Abbrev [28] 0x41c:0x97 DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ldebug_ranges0                 # DW_AT_ranges
	.int8	1                               # DW_AT_call_file
	.int8	76                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x428:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x42e:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x434:0x9 DW_TAG_variable
	.int32	.Ldebug_loc29                   # DW_AT_location
	.int32	486                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x43d:0x9 DW_TAG_variable
	.int32	.Ldebug_loc30                   # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x446:0x9 DW_TAG_variable
	.int32	.Ldebug_loc31                   # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x44f:0x9 DW_TAG_variable
	.int32	.Ldebug_loc32                   # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x458:0x9 DW_TAG_variable
	.int32	.Ldebug_loc33                   # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x461:0x9 DW_TAG_variable
	.int32	.Ldebug_loc34                   # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x46a:0x9 DW_TAG_variable
	.int32	.Ldebug_loc35                   # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x473:0x3f DW_TAG_lexical_block
	.int32	.Ltmp123                        # DW_AT_low_pc
	.int32	.Ltmp138-.Ltmp123               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x47c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc36                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x485:0x2c DW_TAG_lexical_block
	.int32	.Ltmp123                        # DW_AT_low_pc
	.int32	.Ltmp133-.Ltmp123               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x48e:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x494:0x1c DW_TAG_lexical_block
	.int32	.Ltmp125                        # DW_AT_low_pc
	.int32	.Ltmp129-.Ltmp125               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x49d:0x9 DW_TAG_variable
	.int32	.Ldebug_loc37                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x4a6:0x9 DW_TAG_variable
	.int32	.Ldebug_loc38                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x4b3:0x5d DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp140                        # DW_AT_low_pc
	.int32	.Ltmp165-.Ltmp140               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	78                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x4c3:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x4c9:0x7 DW_TAG_formal_parameter
	.asciz	"\341"                          # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x4d0:0x3f DW_TAG_lexical_block
	.int32	.Ltmp148                        # DW_AT_low_pc
	.int32	.Ltmp163-.Ltmp148               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x4d9:0x9 DW_TAG_variable
	.int32	.Ldebug_loc39                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x4e2:0x2c DW_TAG_lexical_block
	.int32	.Ltmp148                        # DW_AT_low_pc
	.int32	.Ltmp158-.Ltmp148               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x4eb:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x4f1:0x1c DW_TAG_lexical_block
	.int32	.Ltmp150                        # DW_AT_low_pc
	.int32	.Ltmp154-.Ltmp150               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x4fa:0x9 DW_TAG_variable
	.int32	.Ldebug_loc40                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x503:0x9 DW_TAG_variable
	.int32	.Ldebug_loc41                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x510:0x9b DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp168                        # DW_AT_low_pc
	.int32	.Ltmp198-.Ltmp168               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	82                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x520:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x526:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x52c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc42                   # DW_AT_location
	.int32	486                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x535:0x9 DW_TAG_variable
	.int32	.Ldebug_loc43                   # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x53e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc44                   # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x547:0x9 DW_TAG_variable
	.int32	.Ldebug_loc45                   # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x550:0x9 DW_TAG_variable
	.int32	.Ldebug_loc46                   # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x559:0x9 DW_TAG_variable
	.int32	.Ldebug_loc47                   # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x562:0x9 DW_TAG_variable
	.int32	.Ldebug_loc48                   # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x56b:0x3f DW_TAG_lexical_block
	.int32	.Ltmp181                        # DW_AT_low_pc
	.int32	.Ltmp196-.Ltmp181               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x574:0x9 DW_TAG_variable
	.int32	.Ldebug_loc49                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x57d:0x2c DW_TAG_lexical_block
	.int32	.Ltmp181                        # DW_AT_low_pc
	.int32	.Ltmp191-.Ltmp181               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x586:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x58c:0x1c DW_TAG_lexical_block
	.int32	.Ltmp183                        # DW_AT_low_pc
	.int32	.Ltmp187-.Ltmp183               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x595:0x9 DW_TAG_variable
	.int32	.Ldebug_loc50                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x59e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc51                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x5ab:0x5c DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp198                        # DW_AT_low_pc
	.int32	.Ltmp223-.Ltmp198               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	84                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x5bb:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x5c1:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x5c7:0x3f DW_TAG_lexical_block
	.int32	.Ltmp206                        # DW_AT_low_pc
	.int32	.Ltmp221-.Ltmp206               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x5d0:0x9 DW_TAG_variable
	.int32	.Ldebug_loc52                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x5d9:0x2c DW_TAG_lexical_block
	.int32	.Ltmp206                        # DW_AT_low_pc
	.int32	.Ltmp216-.Ltmp206               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x5e2:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x5e8:0x1c DW_TAG_lexical_block
	.int32	.Ltmp208                        # DW_AT_low_pc
	.int32	.Ltmp212-.Ltmp208               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x5f1:0x9 DW_TAG_variable
	.int32	.Ldebug_loc53                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x5fa:0x9 DW_TAG_variable
	.int32	.Ldebug_loc54                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x607:0x9b DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp223                        # DW_AT_low_pc
	.int32	.Ltmp250-.Ltmp223               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	86                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x617:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x61d:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x623:0x9 DW_TAG_variable
	.int32	.Ldebug_loc55                   # DW_AT_location
	.int32	486                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x62c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc56                   # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x635:0x9 DW_TAG_variable
	.int32	.Ldebug_loc57                   # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x63e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc58                   # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x647:0x9 DW_TAG_variable
	.int32	.Ldebug_loc59                   # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x650:0x9 DW_TAG_variable
	.int32	.Ldebug_loc60                   # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x659:0x9 DW_TAG_variable
	.int32	.Ldebug_loc61                   # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x662:0x3f DW_TAG_lexical_block
	.int32	.Ltmp233                        # DW_AT_low_pc
	.int32	.Ltmp248-.Ltmp233               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x66b:0x9 DW_TAG_variable
	.int32	.Ldebug_loc62                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x674:0x2c DW_TAG_lexical_block
	.int32	.Ltmp233                        # DW_AT_low_pc
	.int32	.Ltmp243-.Ltmp233               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x67d:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x683:0x1c DW_TAG_lexical_block
	.int32	.Ltmp235                        # DW_AT_low_pc
	.int32	.Ltmp239-.Ltmp235               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x68c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc63                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x695:0x9 DW_TAG_variable
	.int32	.Ldebug_loc64                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	28                              # Abbrev [28] 0x6a2:0x5a DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ldebug_ranges1                 # DW_AT_ranges
	.int8	1                               # DW_AT_call_file
	.int8	88                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	9                               # Abbrev [9] 0x6ae:0x9 DW_TAG_formal_parameter
	.int32	.Ldebug_loc65                   # DW_AT_location
	.int32	464                             # DW_AT_abstract_origin
	.int8	9                               # Abbrev [9] 0x6b7:0x9 DW_TAG_formal_parameter
	.int32	.Ldebug_loc66                   # DW_AT_location
	.int32	475                             # DW_AT_abstract_origin
	.int8	29                              # Abbrev [29] 0x6c0:0x3b DW_TAG_lexical_block
	.int32	.Ldebug_ranges2                 # DW_AT_ranges
	.int8	11                              # Abbrev [11] 0x6c5:0x9 DW_TAG_variable
	.int32	.Ldebug_loc67                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x6ce:0x2c DW_TAG_lexical_block
	.int32	.Ltmp258                        # DW_AT_low_pc
	.int32	.Ltmp268-.Ltmp258               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x6d7:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x6dd:0x1c DW_TAG_lexical_block
	.int32	.Ltmp260                        # DW_AT_low_pc
	.int32	.Ltmp264-.Ltmp260               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x6e6:0x9 DW_TAG_variable
	.int32	.Ldebug_loc68                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x6ef:0x9 DW_TAG_variable
	.int32	.Ldebug_loc69                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x6fc:0x9b DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp274                        # DW_AT_low_pc
	.int32	.Ltmp304-.Ltmp274               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	92                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x70c:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x712:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x718:0x9 DW_TAG_variable
	.int32	.Ldebug_loc70                   # DW_AT_location
	.int32	486                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x721:0x9 DW_TAG_variable
	.int32	.Ldebug_loc71                   # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x72a:0x9 DW_TAG_variable
	.int32	.Ldebug_loc72                   # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x733:0x9 DW_TAG_variable
	.int32	.Ldebug_loc73                   # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x73c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc74                   # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x745:0x9 DW_TAG_variable
	.int32	.Ldebug_loc75                   # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x74e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc76                   # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x757:0x3f DW_TAG_lexical_block
	.int32	.Ltmp287                        # DW_AT_low_pc
	.int32	.Ltmp302-.Ltmp287               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x760:0x9 DW_TAG_variable
	.int32	.Ldebug_loc77                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x769:0x2c DW_TAG_lexical_block
	.int32	.Ltmp287                        # DW_AT_low_pc
	.int32	.Ltmp297-.Ltmp287               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x772:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x778:0x1c DW_TAG_lexical_block
	.int32	.Ltmp289                        # DW_AT_low_pc
	.int32	.Ltmp293-.Ltmp289               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x781:0x9 DW_TAG_variable
	.int32	.Ldebug_loc78                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x78a:0x9 DW_TAG_variable
	.int32	.Ldebug_loc79                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x797:0x5c DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp304                        # DW_AT_low_pc
	.int32	.Ltmp329-.Ltmp304               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	94                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x7a7:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x7ad:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x7b3:0x3f DW_TAG_lexical_block
	.int32	.Ltmp312                        # DW_AT_low_pc
	.int32	.Ltmp327-.Ltmp312               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x7bc:0x9 DW_TAG_variable
	.int32	.Ldebug_loc80                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x7c5:0x2c DW_TAG_lexical_block
	.int32	.Ltmp312                        # DW_AT_low_pc
	.int32	.Ltmp322-.Ltmp312               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x7ce:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x7d4:0x1c DW_TAG_lexical_block
	.int32	.Ltmp314                        # DW_AT_low_pc
	.int32	.Ltmp318-.Ltmp314               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x7dd:0x9 DW_TAG_variable
	.int32	.Ldebug_loc81                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x7e6:0x9 DW_TAG_variable
	.int32	.Ldebug_loc82                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x7f3:0x5c DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp329                        # DW_AT_low_pc
	.int32	.Ltmp354-.Ltmp329               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	96                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x803:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x809:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x80f:0x3f DW_TAG_lexical_block
	.int32	.Ltmp337                        # DW_AT_low_pc
	.int32	.Ltmp352-.Ltmp337               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x818:0x9 DW_TAG_variable
	.int32	.Ldebug_loc83                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x821:0x2c DW_TAG_lexical_block
	.int32	.Ltmp337                        # DW_AT_low_pc
	.int32	.Ltmp347-.Ltmp337               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x82a:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x830:0x1c DW_TAG_lexical_block
	.int32	.Ltmp339                        # DW_AT_low_pc
	.int32	.Ltmp343-.Ltmp339               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x839:0x9 DW_TAG_variable
	.int32	.Ldebug_loc84                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x842:0x9 DW_TAG_variable
	.int32	.Ldebug_loc85                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	28                              # Abbrev [28] 0x84f:0x98 DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ldebug_ranges3                 # DW_AT_ranges
	.int8	1                               # DW_AT_call_file
	.int8	98                              # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x85b:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x861:0x7 DW_TAG_formal_parameter
	.asciz	"\341"                          # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x868:0x9 DW_TAG_variable
	.int32	.Ldebug_loc86                   # DW_AT_location
	.int32	486                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x871:0x9 DW_TAG_variable
	.int32	.Ldebug_loc87                   # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x87a:0x9 DW_TAG_variable
	.int32	.Ldebug_loc88                   # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x883:0x9 DW_TAG_variable
	.int32	.Ldebug_loc89                   # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x88c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc90                   # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x895:0x9 DW_TAG_variable
	.int32	.Ldebug_loc91                   # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x89e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc92                   # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x8a7:0x3f DW_TAG_lexical_block
	.int32	.Ltmp365                        # DW_AT_low_pc
	.int32	.Ltmp380-.Ltmp365               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x8b0:0x9 DW_TAG_variable
	.int32	.Ldebug_loc93                   # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x8b9:0x2c DW_TAG_lexical_block
	.int32	.Ltmp365                        # DW_AT_low_pc
	.int32	.Ltmp375-.Ltmp365               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x8c2:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x8c8:0x1c DW_TAG_lexical_block
	.int32	.Ltmp367                        # DW_AT_low_pc
	.int32	.Ltmp371-.Ltmp367               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x8d1:0x9 DW_TAG_variable
	.int32	.Ldebug_loc94                   # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x8da:0x9 DW_TAG_variable
	.int32	.Ldebug_loc95                   # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x8e7:0x9b DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp385                        # DW_AT_low_pc
	.int32	.Ltmp415-.Ltmp385               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	102                             # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x8f7:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x8fd:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x903:0x9 DW_TAG_variable
	.int32	.Ldebug_loc96                   # DW_AT_location
	.int32	486                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x90c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc97                   # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x915:0x9 DW_TAG_variable
	.int32	.Ldebug_loc98                   # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x91e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc99                   # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x927:0x9 DW_TAG_variable
	.int32	.Ldebug_loc100                  # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x930:0x9 DW_TAG_variable
	.int32	.Ldebug_loc101                  # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x939:0x9 DW_TAG_variable
	.int32	.Ldebug_loc102                  # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x942:0x3f DW_TAG_lexical_block
	.int32	.Ltmp398                        # DW_AT_low_pc
	.int32	.Ltmp413-.Ltmp398               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x94b:0x9 DW_TAG_variable
	.int32	.Ldebug_loc103                  # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x954:0x2c DW_TAG_lexical_block
	.int32	.Ltmp398                        # DW_AT_low_pc
	.int32	.Ltmp408-.Ltmp398               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x95d:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x963:0x1c DW_TAG_lexical_block
	.int32	.Ltmp400                        # DW_AT_low_pc
	.int32	.Ltmp404-.Ltmp400               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x96c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc104                  # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x975:0x9 DW_TAG_variable
	.int32	.Ldebug_loc105                  # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0x982:0x9b DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp415                        # DW_AT_low_pc
	.int32	.Ltmp442-.Ltmp415               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	104                             # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0x992:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0x998:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x99e:0x9 DW_TAG_variable
	.int32	.Ldebug_loc106                  # DW_AT_location
	.int32	486                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x9a7:0x9 DW_TAG_variable
	.int32	.Ldebug_loc107                  # DW_AT_location
	.int32	497                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x9b0:0x9 DW_TAG_variable
	.int32	.Ldebug_loc108                  # DW_AT_location
	.int32	508                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x9b9:0x9 DW_TAG_variable
	.int32	.Ldebug_loc109                  # DW_AT_location
	.int32	519                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x9c2:0x9 DW_TAG_variable
	.int32	.Ldebug_loc110                  # DW_AT_location
	.int32	530                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x9cb:0x9 DW_TAG_variable
	.int32	.Ldebug_loc111                  # DW_AT_location
	.int32	541                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0x9d4:0x9 DW_TAG_variable
	.int32	.Ldebug_loc112                  # DW_AT_location
	.int32	552                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x9dd:0x3f DW_TAG_lexical_block
	.int32	.Ltmp425                        # DW_AT_low_pc
	.int32	.Ltmp440-.Ltmp425               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0x9e6:0x9 DW_TAG_variable
	.int32	.Ldebug_loc113                  # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x9ef:0x2c DW_TAG_lexical_block
	.int32	.Ltmp425                        # DW_AT_low_pc
	.int32	.Ltmp435-.Ltmp425               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0x9f8:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0x9fe:0x1c DW_TAG_lexical_block
	.int32	.Ltmp427                        # DW_AT_low_pc
	.int32	.Ltmp431-.Ltmp427               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0xa07:0x9 DW_TAG_variable
	.int32	.Ldebug_loc114                  # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xa10:0x9 DW_TAG_variable
	.int32	.Ldebug_loc115                  # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0xa1d:0x5c DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp442                        # DW_AT_low_pc
	.int32	.Ltmp467-.Ltmp442               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	106                             # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0xa2d:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0xa33:0x6 DW_TAG_formal_parameter
	.int8	29                              # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0xa39:0x3f DW_TAG_lexical_block
	.int32	.Ltmp450                        # DW_AT_low_pc
	.int32	.Ltmp465-.Ltmp450               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0xa42:0x9 DW_TAG_variable
	.int32	.Ldebug_loc116                  # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0xa4b:0x2c DW_TAG_lexical_block
	.int32	.Ltmp450                        # DW_AT_low_pc
	.int32	.Ltmp460-.Ltmp450               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0xa54:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0xa5a:0x1c DW_TAG_lexical_block
	.int32	.Ltmp452                        # DW_AT_low_pc
	.int32	.Ltmp456-.Ltmp452               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0xa63:0x9 DW_TAG_variable
	.int32	.Ldebug_loc117                  # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xa6c:0x9 DW_TAG_variable
	.int32	.Ldebug_loc118                  # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	25                              # Abbrev [25] 0xa79:0x5d DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp467                        # DW_AT_low_pc
	.int32	.Ltmp489-.Ltmp467               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	108                             # DW_AT_call_line
	.int8	22                              # DW_AT_call_column
	.int8	26                              # Abbrev [26] 0xa89:0x6 DW_TAG_formal_parameter
	.int8	53                              # DW_AT_const_value
	.int32	464                             # DW_AT_abstract_origin
	.int8	26                              # Abbrev [26] 0xa8f:0x7 DW_TAG_formal_parameter
	.asciz	"\341"                          # DW_AT_const_value
	.int32	475                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0xa96:0x3f DW_TAG_lexical_block
	.int32	.Ltmp475                        # DW_AT_low_pc
	.int32	.Ltmp489-.Ltmp475               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0xa9f:0x9 DW_TAG_variable
	.int32	.Ldebug_loc119                  # DW_AT_location
	.int32	575                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0xaa8:0x2c DW_TAG_lexical_block
	.int32	.Ltmp475                        # DW_AT_low_pc
	.int32	.Ltmp485-.Ltmp475               # DW_AT_high_pc
	.int8	27                              # Abbrev [27] 0xab1:0x6 DW_TAG_variable
	.int8	53                              # DW_AT_const_value
	.int32	587                             # DW_AT_abstract_origin
	.int8	13                              # Abbrev [13] 0xab7:0x1c DW_TAG_lexical_block
	.int32	.Ltmp477                        # DW_AT_low_pc
	.int32	.Ltmp481-.Ltmp477               # DW_AT_high_pc
	.int8	11                              # Abbrev [11] 0xac0:0x9 DW_TAG_variable
	.int32	.Ldebug_loc120                  # DW_AT_location
	.int32	621                             # DW_AT_abstract_origin
	.int8	11                              # Abbrev [11] 0xac9:0x9 DW_TAG_variable
	.int32	.Ldebug_loc121                  # DW_AT_location
	.int32	632                             # DW_AT_abstract_origin
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	30                              # Abbrev [30] 0xad6:0xf DW_TAG_inlined_subroutine
	.int32	430                             # DW_AT_abstract_origin
	.int32	.Ltmp490                        # DW_AT_low_pc
	.int32	.Ltmp491-.Ltmp490               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	0                               # DW_AT_call_line
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
	.int8	31                              # Abbrev [31] 0xae7:0x10 DW_TAG_inlined_subroutine
	.int32	658                             # DW_AT_abstract_origin
	.int32	.Ltmp498                        # DW_AT_low_pc
	.int32	.Ltmp503-.Ltmp498               # DW_AT_high_pc
	.int8	1                               # DW_AT_call_file
	.int8	117                             # DW_AT_call_line
	.int8	5                               # DW_AT_call_column
	.int8	14                              # Abbrev [14] 0xaf7:0x9 DW_TAG_GNU_call_site
	.int32	2970                            # DW_AT_abstract_origin
	.int32	.Ltmp48                         # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb00:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp79                         # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb09:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp104                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb12:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp132                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb1b:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp157                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb24:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp190                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb2d:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp215                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb36:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp242                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb3f:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp267                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb48:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp296                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb51:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp321                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb5a:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp346                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb63:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp374                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb6c:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp407                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb75:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp434                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb7e:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp459                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb87:0x9 DW_TAG_GNU_call_site
	.int32	338                             # DW_AT_abstract_origin
	.int32	.Ltmp484                        # DW_AT_low_pc
	.int8	14                              # Abbrev [14] 0xb90:0x9 DW_TAG_GNU_call_site
	.int32	407                             # DW_AT_abstract_origin
	.int32	.Ltmp503                        # DW_AT_low_pc
	.int8	0                               # End Of Children Mark
	.int8	32                              # Abbrev [32] 0xb9a:0x16 DW_TAG_subprogram
	.int32	.Linfo_string33                 # DW_AT_name
	.int8	2                               # DW_AT_decl_file
	.int8	10                              # DW_AT_decl_line
                                        # DW_AT_prototyped
	.int32	101                             # DW_AT_type
                                        # DW_AT_declaration
                                        # DW_AT_external
	.int8	16                              # Abbrev [16] 0xba5:0x5 DW_TAG_formal_parameter
	.int32	425                             # DW_AT_type
	.int8	16                              # Abbrev [16] 0xbaa:0x5 DW_TAG_formal_parameter
	.int32	101                             # DW_AT_type
	.int8	0                               # End Of Children Mark
	.int8	3                               # Abbrev [3] 0xbb0:0xd DW_TAG_array_type
	.int32	63                              # DW_AT_type
	.int8	33                              # Abbrev [33] 0xbb5:0x7 DW_TAG_subrange_type
	.int32	70                              # DW_AT_type
	.int16	4097                            # DW_AT_count
	.int8	0                               # End Of Children Mark
	.int8	0                               # End Of Children Mark
.Ldebug_info_end0:
	.section	.debug_ranges,"",@
.Ldebug_ranges0:
	.int32	.Ltmp112
	.int32	.Ltmp117
	.int32	.Ltmp118
	.int32	.Ltmp140
	.int32	0
	.int32	0
.Ldebug_ranges1:
	.int32	.Ltmp250
	.int32	.Ltmp272
	.int32	.Ltmp489
	.int32	.Ltmp490
	.int32	0
	.int32	0
.Ldebug_ranges2:
	.int32	.Ltmp258
	.int32	.Ltmp272
	.int32	.Ltmp489
	.int32	.Ltmp490
	.int32	0
	.int32	0
.Ldebug_ranges3:
	.int32	.Ltmp354
	.int32	.Ltmp359
	.int32	.Ltmp360
	.int32	.Ltmp382
	.int32	0
	.int32	0
.Ldebug_ranges4:
	.int32	.Lfunc_begin0
	.int32	.Lfunc_end0
	.int32	.Lfunc_begin1
	.int32	.Lfunc_end1
	.int32	.Lfunc_begin2
	.int32	.Lfunc_end2
	.int32	0
	.int32	0
	.section	.debug_str,"S",@
.Linfo_string0:
	.asciz	"clang version 19.1.7 (https://github.com/ziglang/zig-bootstrap de1b01a8c1dddf75a560123ac1c2ab182b4830da)" # string offset=0
.Linfo_string1:
	.asciz	"./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0/program.c" # string offset=105
.Linfo_string2:
	.asciz	"./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0" # string offset=246
.Linfo_string3:
	.asciz	"char"                          # string offset=377
.Linfo_string4:
	.asciz	"__ARRAY_SIZE_TYPE__"           # string offset=382
.Linfo_string5:
	.asciz	"finished"                      # string offset=402
.Linfo_string6:
	.asciz	"int"                           # string offset=411
.Linfo_string7:
	.asciz	"output_cursor"                 # string offset=415
.Linfo_string8:
	.asciz	"float"                         # string offset=429
.Linfo_string9:
	.asciz	"emit_pcm"                      # string offset=435
.Linfo_string10:
	.asciz	"emit_text"                     # string offset=444
.Linfo_string11:
	.asciz	"nc_bit_pulse"                  # string offset=454
.Linfo_string12:
	.asciz	"encoded_bit"                   # string offset=467
.Linfo_string13:
	.asciz	"start_ms"                      # string offset=479
.Linfo_string14:
	.asciz	"signal_ms"                     # string offset=488
.Linfo_string15:
	.asciz	"gap_ms"                        # string offset=498
.Linfo_string16:
	.asciz	"total_duration"                # string offset=505
.Linfo_string17:
	.asciz	"sample_count"                  # string offset=520
.Linfo_string18:
	.asciz	"base_phase"                    # string offset=533
.Linfo_string19:
	.asciz	"amplitude"                     # string offset=544
.Linfo_string20:
	.asciz	"f0"                            # string offset=554
.Linfo_string21:
	.asciz	"f1"                            # string offset=557
.Linfo_string22:
	.asciz	"angular_freq"                  # string offset=560
.Linfo_string23:
	.asciz	"freq"                          # string offset=573
.Linfo_string24:
	.asciz	"i"                             # string offset=578
.Linfo_string25:
	.asciz	"signal_duration_ms"            # string offset=580
.Linfo_string26:
	.asciz	"sample_ms"                     # string offset=599
.Linfo_string27:
	.asciz	"current_ms"                    # string offset=609
.Linfo_string28:
	.asciz	"phase"                         # string offset=620
.Linfo_string29:
	.asciz	"sine"                          # string offset=626
.Linfo_string30:
	.asciz	"t"                             # string offset=631
.Linfo_string31:
	.asciz	"nc_finish_sequence"            # string offset=633
.Linfo_string32:
	.asciz	"end_ms"                        # string offset=652
.Linfo_string33:
	.asciz	"input_read"                    # string offset=659
.Linfo_string34:
	.asciz	"run"                           # string offset=670
.Linfo_string35:
	.asciz	"buffer"                        # string offset=674
.Linfo_string36:
	.asciz	"len"                           # string offset=681
.Linfo_string37:
	.asciz	"prev_encoded_bit"              # string offset=685
.Linfo_string38:
	.asciz	"cursor"                        # string offset=702
.Linfo_string39:
	.asciz	"c"                             # string offset=709
	.ident	"clang version 19.1.7 (https://github.com/ziglang/zig-bootstrap de1b01a8c1dddf75a560123ac1c2ab182b4830da)"
	.section	.custom_section.producers,"",@
	.int8	2
	.int8	8
	.ascii	"language"
	.int8	1
	.int8	3
	.ascii	"C11"
	.int8	0
	.int8	12
	.ascii	"processed-by"
	.int8	1
	.int8	5
	.ascii	"clang"
	.int8	90
	.ascii	"19.1.7 (https://github.com/ziglang/zig-bootstrap de1b01a8c1dddf75a560123ac1c2ab182b4830da)"
	.section	.debug_str,"S",@
	.section	.custom_section.target_features,"",@
	.int8	6
	.int8	43
	.int8	11
	.ascii	"bulk-memory"
	.int8	43
	.int8	14
	.ascii	"extended-const"
	.int8	43
	.int8	10
	.ascii	"multivalue"
	.int8	43
	.int8	15
	.ascii	"mutable-globals"
	.int8	43
	.int8	19
	.ascii	"nontrapping-fptoint"
	.int8	43
	.int8	8
	.ascii	"sign-ext"
	.section	.debug_str,"S",@
	.section	.debug_line,"",@
.Lline_table_start0:
