; ModuleID = './artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0/program.c'
source_filename = "./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0/program.c"
target datalayout = "e-m:e-p:32:32-p10:8:8-p20:8:8-i64:64-n32:64-S128-ni:1:10:20"
target triple = "wasm32-unknown-wasi0.1.0-unknown"

@finished = internal unnamed_addr global i1 false, align 4, !dbg !0
@output_cursor = internal unnamed_addr global i32 0, align 4, !dbg !15
@.str = private unnamed_addr constant [5 x i8] c"DONE\00", align 1, !dbg !7

; Function Attrs: nounwind uwtable
define hidden range(i32 2, 15001) i32 @nc_bit_pulse(i32 noundef %0, i32 noundef %1, i32 noundef %2, i32 noundef %3) local_unnamed_addr #0 !dbg !25 {
  %5 = alloca [1 x float], align 4
  %6 = alloca [1 x float], align 4
    #dbg_value(i32 %0, !29, !DIExpression(), !53)
    #dbg_value(i32 %1, !30, !DIExpression(), !53)
    #dbg_value(i32 %2, !31, !DIExpression(), !53)
    #dbg_value(i32 %3, !32, !DIExpression(), !53)
  %7 = load i1, ptr @finished, align 4, !dbg !54
  br i1 %7, label %8, label %9, !dbg !56

8:                                                ; preds = %4
  tail call void @llvm.trap(), !dbg !57
  unreachable, !dbg !57

9:                                                ; preds = %4
  %10 = load i32, ptr @output_cursor, align 4, !dbg !58, !tbaa !60
  %11 = icmp eq i32 %10, %1, !dbg !64
  br i1 %11, label %13, label %12, !dbg !65

12:                                               ; preds = %9
  tail call void @llvm.trap(), !dbg !66
  unreachable, !dbg !66

13:                                               ; preds = %9
  %14 = icmp slt i32 %2, 1, !dbg !67
  %15 = icmp slt i32 %3, 1
  %16 = or i1 %14, %15, !dbg !69
  br i1 %16, label %17, label %18, !dbg !69

17:                                               ; preds = %13
  tail call void @llvm.trap(), !dbg !70
  unreachable, !dbg !70

18:                                               ; preds = %13
  %19 = add nuw nsw i32 %3, %2, !dbg !71
  %20 = add nuw nsw i32 %19, %1, !dbg !73
  %21 = icmp sgt i32 %20, 15000, !dbg !74
  br i1 %21, label %22, label %23, !dbg !75

22:                                               ; preds = %18
  tail call void @llvm.trap(), !dbg !76
  unreachable, !dbg !76

23:                                               ; preds = %18
  %24 = icmp ugt i32 %0, 1, !dbg !77
  br i1 %24, label %25, label %26, !dbg !77

25:                                               ; preds = %23
  tail call void @llvm.trap(), !dbg !79
  unreachable, !dbg !79

26:                                               ; preds = %23
    #dbg_value(i32 %19, !33, !DIExpression(), !53)
    #dbg_value(i32 %19, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !53)
    #dbg_value(i32 0, !35, !DIExpression(), !53)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !53)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !53)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !53)
  %27 = icmp eq i32 %0, 0, !dbg !80
    #dbg_value(float poison, !39, !DIExpression(), !53)
  %28 = select i1 %27, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !81
    #dbg_value(float %28, !40, !DIExpression(), !53)
    #dbg_value(i32 0, !41, !DIExpression(), !82)
  %29 = shl i32 %19, 3, !dbg !83
    #dbg_value(i32 %29, !34, !DIExpression(), !53)
  %30 = tail call i32 @llvm.umax.i32(i32 %29, i32 1), !dbg !84
  br label %32, !dbg !84

31:                                               ; preds = %42
  store i32 %20, ptr @output_cursor, align 4, !dbg !85, !tbaa !60
  ret i32 %20, !dbg !86

32:                                               ; preds = %26, %42
  %33 = phi i32 [ %44, %42 ], [ 0, %26 ]
    #dbg_value(i32 %33, !41, !DIExpression(), !82)
    #dbg_value(i32 %33, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !87)
    #dbg_value(i32 %2, !46, !DIExpression(), !87)
    #dbg_value(!DIArgList(i32 %33, i32 %1), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !87)
  %34 = lshr i32 %33, 3, !dbg !88
    #dbg_value(!DIArgList(i32 %34, i32 %1), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !87)
  %35 = icmp slt i32 %34, %2, !dbg !89
  br i1 %35, label %36, label %41, !dbg !90

36:                                               ; preds = %32
    #dbg_value(float poison, !48, !DIExpression(), !91)
  %37 = uitofp nneg i32 %33 to float, !dbg !92
  %38 = fmul float %28, %37, !dbg !93
    #dbg_value(float %38, !51, !DIExpression(), !91)
  %39 = call float @llvm.sin.f32(float %38), !dbg !94
    #dbg_value(float %39, !52, !DIExpression(), !91)
  %40 = fmul float %39, 2.500000e-01, !dbg !95
  store float %40, ptr %5, align 4, !dbg !96, !tbaa !97
  br label %42, !dbg !99

41:                                               ; preds = %32
  store float 0.000000e+00, ptr %6, align 4, !dbg !100, !tbaa !97
  br label %42, !dbg !103

42:                                               ; preds = %41, %36
  %43 = phi ptr [ %6, %41 ], [ %5, %36 ]
  call void @emit_pcm(ptr noundef nonnull %43, i32 noundef 1, i32 noundef 8000) #8, !dbg !104
  %44 = add nuw i32 %33, 1, !dbg !105
    #dbg_value(i32 %44, !41, !DIExpression(), !82)
  %45 = icmp eq i32 %44, %30, !dbg !106
  br i1 %45, label %31, label %32, !dbg !84, !llvm.loop !107
}

; Function Attrs: cold noreturn nounwind memory(inaccessiblemem: write)
declare void @llvm.trap() #1

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #2

; Function Attrs: mustprogress nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare float @llvm.sin.f32(float) #3

declare !dbg !110 void @emit_pcm(ptr noundef, i32 noundef, i32 noundef) local_unnamed_addr #4

; Function Attrs: mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #2

; Function Attrs: nounwind uwtable
define hidden range(i32 0, 15001) i32 @nc_finish_sequence(i32 noundef returned %0) local_unnamed_addr #0 !dbg !115 {
    #dbg_value(i32 %0, !119, !DIExpression(), !120)
  %2 = load i1, ptr @finished, align 4, !dbg !121
  br i1 %2, label %3, label %4, !dbg !123

3:                                                ; preds = %1
  tail call void @llvm.trap(), !dbg !124
  unreachable, !dbg !124

4:                                                ; preds = %1
  %5 = load i32, ptr @output_cursor, align 4, !dbg !125, !tbaa !60
  %6 = icmp eq i32 %5, %0, !dbg !127
  br i1 %6, label %8, label %7, !dbg !128

7:                                                ; preds = %4
  tail call void @llvm.trap(), !dbg !129
  unreachable, !dbg !129

8:                                                ; preds = %4
  store i1 true, ptr @finished, align 4, !dbg !130
  tail call void @emit_text(ptr noundef nonnull @.str, i32 noundef 4) #8, !dbg !131
  ret i32 %0, !dbg !132
}

declare !dbg !133 void @emit_text(ptr noundef, i32 noundef) local_unnamed_addr #5

; Function Attrs: nounwind uwtable
define hidden void @run() local_unnamed_addr #0 !dbg !137 {
  %1 = alloca [1 x float], align 4
  %2 = alloca [1 x float], align 4
  %3 = alloca [1 x float], align 4
  %4 = alloca [1 x float], align 4
  %5 = alloca [1 x float], align 4
  %6 = alloca [1 x float], align 4
  %7 = alloca [1 x float], align 4
  %8 = alloca [1 x float], align 4
  %9 = alloca [1 x float], align 4
  %10 = alloca [1 x float], align 4
  %11 = alloca [1 x float], align 4
  %12 = alloca [1 x float], align 4
  %13 = alloca [1 x float], align 4
  %14 = alloca [1 x float], align 4
  %15 = alloca [1 x float], align 4
  %16 = alloca [1 x float], align 4
  %17 = alloca [1 x float], align 4
  %18 = alloca [1 x float], align 4
  %19 = alloca [1 x float], align 4
  %20 = alloca [1 x float], align 4
  %21 = alloca [1 x float], align 4
  %22 = alloca [1 x float], align 4
  %23 = alloca [1 x float], align 4
  %24 = alloca [1 x float], align 4
  %25 = alloca [1 x float], align 4
  %26 = alloca [1 x float], align 4
  %27 = alloca [1 x float], align 4
  %28 = alloca [1 x float], align 4
  %29 = alloca [1 x float], align 4
  %30 = alloca [1 x float], align 4
  %31 = alloca [1 x float], align 4
  %32 = alloca [1 x float], align 4
  %33 = alloca [4097 x i8], align 16, !DIAssignID !153
    #dbg_assign(i1 undef, !141, !DIExpression(), !153, ptr %33, !DIExpression(), !154)
  call void @llvm.lifetime.start.p0(i64 4097, ptr nonnull %33) #8, !dbg !155
  %34 = call i32 @input_read(ptr noundef nonnull %33, i32 noundef 4096) #8, !dbg !156
    #dbg_value(i32 %34, !145, !DIExpression(), !154)
    #dbg_value(i32 0, !146, !DIExpression(), !154)
    #dbg_value(i32 0, !147, !DIExpression(), !154)
    #dbg_value(i32 0, !148, !DIExpression(), !157)
  %35 = icmp sgt i32 %34, 0, !dbg !158
  br i1 %35, label %45, label %36, !dbg !159

36:                                               ; preds = %417, %0
  %37 = phi i32 [ 0, %0 ], [ %418, %417 ], !dbg !154
    #dbg_value(i32 %37, !119, !DIExpression(), !160)
  %38 = load i1, ptr @finished, align 4, !dbg !162
  br i1 %38, label %39, label %40, !dbg !163

39:                                               ; preds = %36
  call void @llvm.trap(), !dbg !164
  unreachable, !dbg !164

40:                                               ; preds = %36
  %41 = load i32, ptr @output_cursor, align 4, !dbg !165, !tbaa !60
  %42 = icmp eq i32 %41, %37, !dbg !166
  br i1 %42, label %44, label %43, !dbg !167

43:                                               ; preds = %40
  call void @llvm.trap(), !dbg !168
  unreachable, !dbg !168

44:                                               ; preds = %40
  store i1 true, ptr @finished, align 4, !dbg !169
  call void @emit_text(ptr noundef nonnull @.str, i32 noundef 4) #8, !dbg !170
  call void @llvm.lifetime.end.p0(i64 4097, ptr nonnull %33) #8, !dbg !171
  ret void, !dbg !171

45:                                               ; preds = %0, %417
  %46 = phi i32 [ %419, %417 ], [ 0, %0 ]
  %47 = phi i32 [ %420, %417 ], [ 0, %0 ]
  %48 = phi i32 [ %418, %417 ], [ 0, %0 ]
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
    #dbg_value(i32 %47, !148, !DIExpression(), !157)
    #dbg_value(i32 %48, !147, !DIExpression(), !154)
  %49 = getelementptr inbounds [4097 x i8], ptr %33, i32 0, i32 %47, !dbg !172
  %50 = load i8, ptr %49, align 1, !dbg !172, !tbaa !173
    #dbg_value(i8 %50, !150, !DIExpression(), !174)
  switch i8 %50, label %417 [
    i8 65, label %51
    i8 66, label %143
    i8 67, label %234
    i8 68, label %326
  ], !dbg !175

51:                                               ; preds = %45
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %31), !dbg !176
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %32), !dbg !176
    #dbg_value(i32 %46, !29, !DIExpression(), !180)
    #dbg_value(i32 %48, !30, !DIExpression(), !180)
    #dbg_value(i32 53, !31, !DIExpression(), !180)
    #dbg_value(i32 29, !32, !DIExpression(), !180)
  %52 = load i1, ptr @finished, align 4, !dbg !176
  br i1 %52, label %53, label %54, !dbg !181

53:                                               ; preds = %51
  call void @llvm.trap(), !dbg !182
  unreachable, !dbg !182

54:                                               ; preds = %51
  %55 = load i32, ptr @output_cursor, align 4, !dbg !183, !tbaa !60
  %56 = icmp eq i32 %55, %48, !dbg !184
  br i1 %56, label %58, label %57, !dbg !185

57:                                               ; preds = %54
  call void @llvm.trap(), !dbg !186
  unreachable, !dbg !186

58:                                               ; preds = %54
  %59 = add nuw nsw i32 %48, 82, !dbg !187
  %60 = icmp sgt i32 %48, 14918, !dbg !188
  br i1 %60, label %61, label %62, !dbg !189

61:                                               ; preds = %58
  call void @llvm.trap(), !dbg !190
  unreachable, !dbg !190

62:                                               ; preds = %58
    #dbg_value(i32 82, !33, !DIExpression(), !180)
    #dbg_value(i32 82, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !180)
    #dbg_value(i32 0, !35, !DIExpression(), !180)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !180)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !180)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !180)
  %63 = icmp eq i32 %46, 0, !dbg !191
    #dbg_value(float poison, !39, !DIExpression(), !180)
  %64 = select i1 %63, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !192
    #dbg_value(float %64, !40, !DIExpression(), !180)
    #dbg_value(i32 0, !41, !DIExpression(), !193)
    #dbg_value(i32 656, !34, !DIExpression(), !180)
  br label %65, !dbg !194

65:                                               ; preds = %74, %62
  %66 = phi i32 [ %76, %74 ], [ 0, %62 ]
    #dbg_value(i32 %66, !41, !DIExpression(), !193)
    #dbg_value(i32 %66, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !195)
    #dbg_value(i32 53, !46, !DIExpression(), !195)
    #dbg_value(!DIArgList(i32 %66, i32 %48), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !195)
  %67 = icmp ult i32 %66, 424, !dbg !196
  br i1 %67, label %68, label %73, !dbg !197

68:                                               ; preds = %65
    #dbg_value(float poison, !48, !DIExpression(), !198)
  %69 = uitofp nneg i32 %66 to float, !dbg !199
  %70 = fmul float %64, %69, !dbg !200
    #dbg_value(float %70, !51, !DIExpression(), !198)
  %71 = call float @llvm.sin.f32(float %70), !dbg !201
    #dbg_value(float %71, !52, !DIExpression(), !198)
  %72 = fmul float %71, 2.500000e-01, !dbg !202
  store float %72, ptr %31, align 4, !dbg !203, !tbaa !97
  br label %74, !dbg !204

73:                                               ; preds = %65
  store float 0.000000e+00, ptr %32, align 4, !dbg !205, !tbaa !97
  br label %74, !dbg !206

74:                                               ; preds = %73, %68
  %75 = phi ptr [ %32, %73 ], [ %31, %68 ]
  call void @emit_pcm(ptr noundef nonnull %75, i32 noundef 1, i32 noundef 8000) #8, !dbg !207
  %76 = add nuw nsw i32 %66, 1, !dbg !208
    #dbg_value(i32 %76, !41, !DIExpression(), !193)
  %77 = icmp eq i32 %76, 656, !dbg !209
  br i1 %77, label %78, label %65, !dbg !194, !llvm.loop !210

78:                                               ; preds = %74
  store i32 %59, ptr @output_cursor, align 4, !dbg !212, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %31), !dbg !213
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %32), !dbg !213
    #dbg_value(i32 %59, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %29), !dbg !214
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %30), !dbg !214
    #dbg_value(i32 %46, !29, !DIExpression(), !216)
    #dbg_value(i32 %59, !30, !DIExpression(), !216)
    #dbg_value(i32 53, !31, !DIExpression(), !216)
    #dbg_value(i32 29, !32, !DIExpression(), !216)
  %79 = load i1, ptr @finished, align 4, !dbg !214
  br i1 %79, label %80, label %81, !dbg !217

80:                                               ; preds = %78
  call void @llvm.trap(), !dbg !218
  unreachable, !dbg !218

81:                                               ; preds = %78
  %82 = add nuw nsw i32 %48, 164, !dbg !219
  %83 = icmp sgt i32 %48, 14836, !dbg !220
  br i1 %83, label %84, label %85, !dbg !221

84:                                               ; preds = %81
  call void @llvm.trap(), !dbg !222
  unreachable, !dbg !222

85:                                               ; preds = %81, %94
  %86 = phi i32 [ %96, %94 ], [ 0, %81 ]
    #dbg_value(i32 %86, !41, !DIExpression(), !223)
    #dbg_value(i32 %86, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !224)
    #dbg_value(i32 53, !46, !DIExpression(), !224)
    #dbg_value(!DIArgList(i32 %86, i32 %59), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !224)
  %87 = icmp ult i32 %86, 424, !dbg !225
  br i1 %87, label %88, label %93, !dbg !226

88:                                               ; preds = %85
    #dbg_value(float poison, !48, !DIExpression(), !227)
  %89 = uitofp nneg i32 %86 to float, !dbg !228
  %90 = fmul float %64, %89, !dbg !229
    #dbg_value(float %90, !51, !DIExpression(), !227)
  %91 = call float @llvm.sin.f32(float %90), !dbg !230
    #dbg_value(float %91, !52, !DIExpression(), !227)
  %92 = fmul float %91, 2.500000e-01, !dbg !231
  store float %92, ptr %29, align 4, !dbg !232, !tbaa !97
  br label %94, !dbg !233

93:                                               ; preds = %85
  store float 0.000000e+00, ptr %30, align 4, !dbg !234, !tbaa !97
  br label %94, !dbg !235

94:                                               ; preds = %93, %88
  %95 = phi ptr [ %30, %93 ], [ %29, %88 ]
  call void @emit_pcm(ptr noundef nonnull %95, i32 noundef 1, i32 noundef 8000) #8, !dbg !236
  %96 = add nuw nsw i32 %86, 1, !dbg !237
    #dbg_value(i32 %96, !41, !DIExpression(), !223)
  %97 = icmp eq i32 %96, 656, !dbg !238
  br i1 %97, label %98, label %85, !dbg !239, !llvm.loop !240

98:                                               ; preds = %94
  store i32 %82, ptr @output_cursor, align 4, !dbg !242, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %29), !dbg !243
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %30), !dbg !243
    #dbg_value(i32 %82, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  %99 = xor i32 %46, 1, !dbg !244
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %27), !dbg !245
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %28), !dbg !245
    #dbg_value(i32 %46, !29, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !247)
    #dbg_value(i32 %82, !30, !DIExpression(), !247)
    #dbg_value(i32 53, !31, !DIExpression(), !247)
    #dbg_value(i32 29, !32, !DIExpression(), !247)
  %100 = load i1, ptr @finished, align 4, !dbg !245
  br i1 %100, label %101, label %102, !dbg !248

101:                                              ; preds = %98
  call void @llvm.trap(), !dbg !249
  unreachable, !dbg !249

102:                                              ; preds = %98
  %103 = add nuw nsw i32 %48, 246, !dbg !250
  %104 = icmp sgt i32 %48, 14754, !dbg !251
  br i1 %104, label %105, label %106, !dbg !252

105:                                              ; preds = %102
  call void @llvm.trap(), !dbg !253
  unreachable, !dbg !253

106:                                              ; preds = %102
    #dbg_value(i32 82, !33, !DIExpression(), !247)
    #dbg_value(i32 82, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !247)
    #dbg_value(i32 0, !35, !DIExpression(), !247)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !247)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !247)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !247)
  %107 = icmp eq i32 %46, 1, !dbg !254
    #dbg_value(float poison, !39, !DIExpression(), !247)
  %108 = select i1 %107, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !255
    #dbg_value(float %108, !40, !DIExpression(), !247)
    #dbg_value(i32 0, !41, !DIExpression(), !256)
    #dbg_value(i32 656, !34, !DIExpression(), !247)
  br label %109, !dbg !257

109:                                              ; preds = %118, %106
  %110 = phi i32 [ %120, %118 ], [ 0, %106 ]
    #dbg_value(i32 %110, !41, !DIExpression(), !256)
    #dbg_value(i32 %110, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !258)
    #dbg_value(i32 53, !46, !DIExpression(), !258)
    #dbg_value(!DIArgList(i32 %110, i32 %82), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !258)
  %111 = icmp ult i32 %110, 424, !dbg !259
  br i1 %111, label %112, label %117, !dbg !260

112:                                              ; preds = %109
    #dbg_value(float poison, !48, !DIExpression(), !261)
  %113 = uitofp nneg i32 %110 to float, !dbg !262
  %114 = fmul float %108, %113, !dbg !263
    #dbg_value(float %114, !51, !DIExpression(), !261)
  %115 = call float @llvm.sin.f32(float %114), !dbg !264
    #dbg_value(float %115, !52, !DIExpression(), !261)
  %116 = fmul float %115, 2.500000e-01, !dbg !265
  store float %116, ptr %27, align 4, !dbg !266, !tbaa !97
  br label %118, !dbg !267

117:                                              ; preds = %109
  store float 0.000000e+00, ptr %28, align 4, !dbg !268, !tbaa !97
  br label %118, !dbg !269

118:                                              ; preds = %117, %112
  %119 = phi ptr [ %28, %117 ], [ %27, %112 ]
  call void @emit_pcm(ptr noundef nonnull %119, i32 noundef 1, i32 noundef 8000) #8, !dbg !270
  %120 = add nuw nsw i32 %110, 1, !dbg !271
    #dbg_value(i32 %120, !41, !DIExpression(), !256)
  %121 = icmp eq i32 %120, 656, !dbg !272
  br i1 %121, label %122, label %109, !dbg !257, !llvm.loop !273

122:                                              ; preds = %118
  store i32 %103, ptr @output_cursor, align 4, !dbg !275, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %27), !dbg !276
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %28), !dbg !276
    #dbg_value(i32 %103, !147, !DIExpression(), !154)
    #dbg_value(i32 undef, !146, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %25), !dbg !277
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %26), !dbg !277
    #dbg_value(i32 undef, !29, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !279)
    #dbg_value(i32 %103, !30, !DIExpression(), !279)
    #dbg_value(i32 53, !31, !DIExpression(), !279)
    #dbg_value(i32 97, !32, !DIExpression(), !279)
  %123 = load i1, ptr @finished, align 4, !dbg !277
  br i1 %123, label %124, label %125, !dbg !280

124:                                              ; preds = %122
  call void @llvm.trap(), !dbg !281
  unreachable, !dbg !281

125:                                              ; preds = %122
  %126 = add nuw nsw i32 %48, 396, !dbg !282
  %127 = icmp sgt i32 %48, 14604, !dbg !283
  br i1 %127, label %128, label %129, !dbg !284

128:                                              ; preds = %125
  call void @llvm.trap(), !dbg !285
  unreachable, !dbg !285

129:                                              ; preds = %125, %138
  %130 = phi i32 [ %140, %138 ], [ 0, %125 ]
    #dbg_value(i32 %130, !41, !DIExpression(), !286)
    #dbg_value(i32 %130, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !287)
    #dbg_value(i32 53, !46, !DIExpression(), !287)
    #dbg_value(!DIArgList(i32 %130, i32 %103), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !287)
  %131 = icmp ult i32 %130, 424, !dbg !288
  br i1 %131, label %132, label %137, !dbg !289

132:                                              ; preds = %129
    #dbg_value(float poison, !48, !DIExpression(), !290)
  %133 = uitofp nneg i32 %130 to float, !dbg !291
  %134 = fmul float %108, %133, !dbg !292
    #dbg_value(float %134, !51, !DIExpression(), !290)
  %135 = call float @llvm.sin.f32(float %134), !dbg !293
    #dbg_value(float %135, !52, !DIExpression(), !290)
  %136 = fmul float %135, 2.500000e-01, !dbg !294
  store float %136, ptr %25, align 4, !dbg !295, !tbaa !97
  br label %138, !dbg !296

137:                                              ; preds = %129
  store float 0.000000e+00, ptr %26, align 4, !dbg !297, !tbaa !97
  br label %138, !dbg !298

138:                                              ; preds = %137, %132
  %139 = phi ptr [ %26, %137 ], [ %25, %132 ]
  call void @emit_pcm(ptr noundef nonnull %139, i32 noundef 1, i32 noundef 8000) #8, !dbg !299
  %140 = add nuw nsw i32 %130, 1, !dbg !300
    #dbg_value(i32 %140, !41, !DIExpression(), !286)
  %141 = icmp eq i32 %140, 1200, !dbg !301
  br i1 %141, label %142, label %129, !dbg !302, !llvm.loop !303

142:                                              ; preds = %138
  store i32 %126, ptr @output_cursor, align 4, !dbg !305, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %25), !dbg !306
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %26), !dbg !306
    #dbg_value(i32 %126, !147, !DIExpression(), !154)
    #dbg_value(i32 undef, !146, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !154)
  br label %417, !dbg !307

143:                                              ; preds = %45
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %23), !dbg !308
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %24), !dbg !308
    #dbg_value(i32 %46, !29, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !312)
    #dbg_value(i32 %48, !30, !DIExpression(), !312)
    #dbg_value(i32 53, !31, !DIExpression(), !312)
    #dbg_value(i32 29, !32, !DIExpression(), !312)
  %144 = load i1, ptr @finished, align 4, !dbg !308
  br i1 %144, label %145, label %146, !dbg !313

145:                                              ; preds = %143
  call void @llvm.trap(), !dbg !314
  unreachable, !dbg !314

146:                                              ; preds = %143
  %147 = load i32, ptr @output_cursor, align 4, !dbg !315, !tbaa !60
  %148 = icmp eq i32 %147, %48, !dbg !316
  br i1 %148, label %150, label %149, !dbg !317

149:                                              ; preds = %146
  call void @llvm.trap(), !dbg !318
  unreachable, !dbg !318

150:                                              ; preds = %146
  %151 = add nuw nsw i32 %48, 82, !dbg !319
  %152 = icmp sgt i32 %48, 14918, !dbg !320
  br i1 %152, label %153, label %154, !dbg !321

153:                                              ; preds = %150
  call void @llvm.trap(), !dbg !322
  unreachable, !dbg !322

154:                                              ; preds = %150
    #dbg_value(i32 82, !33, !DIExpression(), !312)
    #dbg_value(i32 82, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !312)
    #dbg_value(i32 0, !35, !DIExpression(), !312)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !312)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !312)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !312)
  %155 = icmp eq i32 %46, 1, !dbg !323
    #dbg_value(float poison, !39, !DIExpression(), !312)
  %156 = select i1 %155, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !324
    #dbg_value(float %156, !40, !DIExpression(), !312)
    #dbg_value(i32 0, !41, !DIExpression(), !325)
    #dbg_value(i32 656, !34, !DIExpression(), !312)
  br label %157, !dbg !326

157:                                              ; preds = %166, %154
  %158 = phi i32 [ %168, %166 ], [ 0, %154 ]
    #dbg_value(i32 %158, !41, !DIExpression(), !325)
    #dbg_value(i32 %158, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !327)
    #dbg_value(i32 53, !46, !DIExpression(), !327)
    #dbg_value(!DIArgList(i32 %158, i32 %48), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !327)
  %159 = icmp ult i32 %158, 424, !dbg !328
  br i1 %159, label %160, label %165, !dbg !329

160:                                              ; preds = %157
    #dbg_value(float poison, !48, !DIExpression(), !330)
  %161 = uitofp nneg i32 %158 to float, !dbg !331
  %162 = fmul float %156, %161, !dbg !332
    #dbg_value(float %162, !51, !DIExpression(), !330)
  %163 = call float @llvm.sin.f32(float %162), !dbg !333
    #dbg_value(float %163, !52, !DIExpression(), !330)
  %164 = fmul float %163, 2.500000e-01, !dbg !334
  store float %164, ptr %23, align 4, !dbg !335, !tbaa !97
  br label %166, !dbg !336

165:                                              ; preds = %157
  store float 0.000000e+00, ptr %24, align 4, !dbg !337, !tbaa !97
  br label %166, !dbg !338

166:                                              ; preds = %165, %160
  %167 = phi ptr [ %24, %165 ], [ %23, %160 ]
  call void @emit_pcm(ptr noundef nonnull %167, i32 noundef 1, i32 noundef 8000) #8, !dbg !339
  %168 = add nuw nsw i32 %158, 1, !dbg !340
    #dbg_value(i32 %168, !41, !DIExpression(), !325)
  %169 = icmp eq i32 %168, 656, !dbg !341
  br i1 %169, label %170, label %157, !dbg !326, !llvm.loop !342

170:                                              ; preds = %166
  store i32 %151, ptr @output_cursor, align 4, !dbg !344, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %23), !dbg !345
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %24), !dbg !345
    #dbg_value(i32 %151, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %21), !dbg !346
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %22), !dbg !346
    #dbg_value(i32 %46, !29, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !348)
    #dbg_value(i32 %151, !30, !DIExpression(), !348)
    #dbg_value(i32 53, !31, !DIExpression(), !348)
    #dbg_value(i32 29, !32, !DIExpression(), !348)
  %171 = load i1, ptr @finished, align 4, !dbg !346
  br i1 %171, label %172, label %173, !dbg !349

172:                                              ; preds = %170
  call void @llvm.trap(), !dbg !350
  unreachable, !dbg !350

173:                                              ; preds = %170
  %174 = add nuw nsw i32 %48, 164, !dbg !351
  %175 = icmp sgt i32 %48, 14836, !dbg !352
  br i1 %175, label %176, label %177, !dbg !353

176:                                              ; preds = %173
  call void @llvm.trap(), !dbg !354
  unreachable, !dbg !354

177:                                              ; preds = %173, %186
  %178 = phi i32 [ %188, %186 ], [ 0, %173 ]
    #dbg_value(i32 %178, !41, !DIExpression(), !355)
    #dbg_value(i32 %178, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !356)
    #dbg_value(i32 53, !46, !DIExpression(), !356)
    #dbg_value(!DIArgList(i32 %178, i32 %151), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !356)
  %179 = icmp ult i32 %178, 424, !dbg !357
  br i1 %179, label %180, label %185, !dbg !358

180:                                              ; preds = %177
    #dbg_value(float poison, !48, !DIExpression(), !359)
  %181 = uitofp nneg i32 %178 to float, !dbg !360
  %182 = fmul float %156, %181, !dbg !361
    #dbg_value(float %182, !51, !DIExpression(), !359)
  %183 = call float @llvm.sin.f32(float %182), !dbg !362
    #dbg_value(float %183, !52, !DIExpression(), !359)
  %184 = fmul float %183, 2.500000e-01, !dbg !363
  store float %184, ptr %21, align 4, !dbg !364, !tbaa !97
  br label %186, !dbg !365

185:                                              ; preds = %177
  store float 0.000000e+00, ptr %22, align 4, !dbg !366, !tbaa !97
  br label %186, !dbg !367

186:                                              ; preds = %185, %180
  %187 = phi ptr [ %22, %185 ], [ %21, %180 ]
  call void @emit_pcm(ptr noundef nonnull %187, i32 noundef 1, i32 noundef 8000) #8, !dbg !368
  %188 = add nuw nsw i32 %178, 1, !dbg !369
    #dbg_value(i32 %188, !41, !DIExpression(), !355)
  %189 = icmp eq i32 %188, 656, !dbg !370
  br i1 %189, label %190, label %177, !dbg !371, !llvm.loop !372

190:                                              ; preds = %186
  store i32 %174, ptr @output_cursor, align 4, !dbg !374, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %21), !dbg !375
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %22), !dbg !375
    #dbg_value(i32 %174, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %19), !dbg !376
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %20), !dbg !376
    #dbg_value(i32 %46, !29, !DIExpression(), !378)
    #dbg_value(i32 %174, !30, !DIExpression(), !378)
    #dbg_value(i32 53, !31, !DIExpression(), !378)
    #dbg_value(i32 29, !32, !DIExpression(), !378)
  %191 = load i1, ptr @finished, align 4, !dbg !376
  br i1 %191, label %192, label %193, !dbg !379

192:                                              ; preds = %190
  call void @llvm.trap(), !dbg !380
  unreachable, !dbg !380

193:                                              ; preds = %190
  %194 = add nuw nsw i32 %48, 246, !dbg !381
  %195 = icmp sgt i32 %48, 14754, !dbg !382
  br i1 %195, label %196, label %197, !dbg !383

196:                                              ; preds = %193
  call void @llvm.trap(), !dbg !384
  unreachable, !dbg !384

197:                                              ; preds = %193
    #dbg_value(i32 82, !33, !DIExpression(), !378)
    #dbg_value(i32 82, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !378)
    #dbg_value(i32 0, !35, !DIExpression(), !378)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !378)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !378)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !378)
  %198 = icmp eq i32 %46, 0, !dbg !385
    #dbg_value(float poison, !39, !DIExpression(), !378)
  %199 = select i1 %198, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !386
    #dbg_value(float %199, !40, !DIExpression(), !378)
    #dbg_value(i32 0, !41, !DIExpression(), !387)
    #dbg_value(i32 656, !34, !DIExpression(), !378)
  br label %200, !dbg !388

200:                                              ; preds = %209, %197
  %201 = phi i32 [ %211, %209 ], [ 0, %197 ]
    #dbg_value(i32 %201, !41, !DIExpression(), !387)
    #dbg_value(i32 %201, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !389)
    #dbg_value(i32 53, !46, !DIExpression(), !389)
    #dbg_value(!DIArgList(i32 %201, i32 %174), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !389)
  %202 = icmp ult i32 %201, 424, !dbg !390
  br i1 %202, label %203, label %208, !dbg !391

203:                                              ; preds = %200
    #dbg_value(float poison, !48, !DIExpression(), !392)
  %204 = uitofp nneg i32 %201 to float, !dbg !393
  %205 = fmul float %199, %204, !dbg !394
    #dbg_value(float %205, !51, !DIExpression(), !392)
  %206 = call float @llvm.sin.f32(float %205), !dbg !395
    #dbg_value(float %206, !52, !DIExpression(), !392)
  %207 = fmul float %206, 2.500000e-01, !dbg !396
  store float %207, ptr %19, align 4, !dbg !397, !tbaa !97
  br label %209, !dbg !398

208:                                              ; preds = %200
  store float 0.000000e+00, ptr %20, align 4, !dbg !399, !tbaa !97
  br label %209, !dbg !400

209:                                              ; preds = %208, %203
  %210 = phi ptr [ %20, %208 ], [ %19, %203 ]
  call void @emit_pcm(ptr noundef nonnull %210, i32 noundef 1, i32 noundef 8000) #8, !dbg !401
  %211 = add nuw nsw i32 %201, 1, !dbg !402
    #dbg_value(i32 %211, !41, !DIExpression(), !387)
  %212 = icmp eq i32 %211, 656, !dbg !403
  br i1 %212, label %213, label %200, !dbg !388, !llvm.loop !404

213:                                              ; preds = %209
  store i32 %194, ptr @output_cursor, align 4, !dbg !406, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %19), !dbg !407
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %20), !dbg !407
    #dbg_value(i32 %194, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %17), !dbg !408
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %18), !dbg !408
    #dbg_value(i32 %46, !29, !DIExpression(), !410)
    #dbg_value(i32 %194, !30, !DIExpression(), !410)
    #dbg_value(i32 53, !31, !DIExpression(), !410)
    #dbg_value(i32 97, !32, !DIExpression(), !410)
  %214 = load i1, ptr @finished, align 4, !dbg !408
  br i1 %214, label %215, label %216, !dbg !411

215:                                              ; preds = %213
  call void @llvm.trap(), !dbg !412
  unreachable, !dbg !412

216:                                              ; preds = %213
  %217 = add nuw nsw i32 %48, 396, !dbg !413
  %218 = icmp sgt i32 %48, 14604, !dbg !414
  br i1 %218, label %219, label %220, !dbg !415

219:                                              ; preds = %216
  call void @llvm.trap(), !dbg !416
  unreachable, !dbg !416

220:                                              ; preds = %216, %229
  %221 = phi i32 [ %231, %229 ], [ 0, %216 ]
    #dbg_value(i32 %221, !41, !DIExpression(), !417)
    #dbg_value(i32 %221, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !418)
    #dbg_value(i32 53, !46, !DIExpression(), !418)
    #dbg_value(!DIArgList(i32 %221, i32 %194), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !418)
  %222 = icmp ult i32 %221, 424, !dbg !419
  br i1 %222, label %223, label %228, !dbg !420

223:                                              ; preds = %220
    #dbg_value(float poison, !48, !DIExpression(), !421)
  %224 = uitofp nneg i32 %221 to float, !dbg !422
  %225 = fmul float %199, %224, !dbg !423
    #dbg_value(float %225, !51, !DIExpression(), !421)
  %226 = call float @llvm.sin.f32(float %225), !dbg !424
    #dbg_value(float %226, !52, !DIExpression(), !421)
  %227 = fmul float %226, 2.500000e-01, !dbg !425
  store float %227, ptr %17, align 4, !dbg !426, !tbaa !97
  br label %229, !dbg !427

228:                                              ; preds = %220
  store float 0.000000e+00, ptr %18, align 4, !dbg !428, !tbaa !97
  br label %229, !dbg !429

229:                                              ; preds = %228, %223
  %230 = phi ptr [ %18, %228 ], [ %17, %223 ]
  call void @emit_pcm(ptr noundef nonnull %230, i32 noundef 1, i32 noundef 8000) #8, !dbg !430
  %231 = add nuw nsw i32 %221, 1, !dbg !431
    #dbg_value(i32 %231, !41, !DIExpression(), !417)
  %232 = icmp eq i32 %231, 1200, !dbg !432
  br i1 %232, label %233, label %220, !dbg !433, !llvm.loop !434

233:                                              ; preds = %229
  store i32 %217, ptr @output_cursor, align 4, !dbg !436, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %17), !dbg !437
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %18), !dbg !437
    #dbg_value(i32 %217, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  br label %417, !dbg !438

234:                                              ; preds = %45
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %15), !dbg !439
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %16), !dbg !439
    #dbg_value(i32 %46, !29, !DIExpression(), !443)
    #dbg_value(i32 %48, !30, !DIExpression(), !443)
    #dbg_value(i32 53, !31, !DIExpression(), !443)
    #dbg_value(i32 29, !32, !DIExpression(), !443)
  %235 = load i1, ptr @finished, align 4, !dbg !439
  br i1 %235, label %236, label %237, !dbg !444

236:                                              ; preds = %234
  call void @llvm.trap(), !dbg !445
  unreachable, !dbg !445

237:                                              ; preds = %234
  %238 = load i32, ptr @output_cursor, align 4, !dbg !446, !tbaa !60
  %239 = icmp eq i32 %238, %48, !dbg !447
  br i1 %239, label %241, label %240, !dbg !448

240:                                              ; preds = %237
  call void @llvm.trap(), !dbg !449
  unreachable, !dbg !449

241:                                              ; preds = %237
  %242 = add nuw nsw i32 %48, 82, !dbg !450
  %243 = icmp sgt i32 %48, 14918, !dbg !451
  br i1 %243, label %244, label %245, !dbg !452

244:                                              ; preds = %241
  call void @llvm.trap(), !dbg !453
  unreachable, !dbg !453

245:                                              ; preds = %241
    #dbg_value(i32 82, !33, !DIExpression(), !443)
    #dbg_value(i32 82, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !443)
    #dbg_value(i32 0, !35, !DIExpression(), !443)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !443)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !443)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !443)
  %246 = icmp eq i32 %46, 0, !dbg !454
    #dbg_value(float poison, !39, !DIExpression(), !443)
  %247 = select i1 %246, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !455
    #dbg_value(float %247, !40, !DIExpression(), !443)
    #dbg_value(i32 0, !41, !DIExpression(), !456)
    #dbg_value(i32 656, !34, !DIExpression(), !443)
  br label %248, !dbg !457

248:                                              ; preds = %257, %245
  %249 = phi i32 [ %259, %257 ], [ 0, %245 ]
    #dbg_value(i32 %249, !41, !DIExpression(), !456)
    #dbg_value(i32 %249, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !458)
    #dbg_value(i32 53, !46, !DIExpression(), !458)
    #dbg_value(!DIArgList(i32 %249, i32 %48), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !458)
  %250 = icmp ult i32 %249, 424, !dbg !459
  br i1 %250, label %251, label %256, !dbg !460

251:                                              ; preds = %248
    #dbg_value(float poison, !48, !DIExpression(), !461)
  %252 = uitofp nneg i32 %249 to float, !dbg !462
  %253 = fmul float %247, %252, !dbg !463
    #dbg_value(float %253, !51, !DIExpression(), !461)
  %254 = call float @llvm.sin.f32(float %253), !dbg !464
    #dbg_value(float %254, !52, !DIExpression(), !461)
  %255 = fmul float %254, 2.500000e-01, !dbg !465
  store float %255, ptr %15, align 4, !dbg !466, !tbaa !97
  br label %257, !dbg !467

256:                                              ; preds = %248
  store float 0.000000e+00, ptr %16, align 4, !dbg !468, !tbaa !97
  br label %257, !dbg !469

257:                                              ; preds = %256, %251
  %258 = phi ptr [ %16, %256 ], [ %15, %251 ]
  call void @emit_pcm(ptr noundef nonnull %258, i32 noundef 1, i32 noundef 8000) #8, !dbg !470
  %259 = add nuw nsw i32 %249, 1, !dbg !471
    #dbg_value(i32 %259, !41, !DIExpression(), !456)
  %260 = icmp eq i32 %259, 656, !dbg !472
  br i1 %260, label %261, label %248, !dbg !457, !llvm.loop !473

261:                                              ; preds = %257
  store i32 %242, ptr @output_cursor, align 4, !dbg !475, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %15), !dbg !476
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %16), !dbg !476
    #dbg_value(i32 %242, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %13), !dbg !477
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %14), !dbg !477
    #dbg_value(i32 %46, !29, !DIExpression(), !479)
    #dbg_value(i32 %242, !30, !DIExpression(), !479)
    #dbg_value(i32 53, !31, !DIExpression(), !479)
    #dbg_value(i32 29, !32, !DIExpression(), !479)
  %262 = load i1, ptr @finished, align 4, !dbg !477
  br i1 %262, label %263, label %264, !dbg !480

263:                                              ; preds = %261
  call void @llvm.trap(), !dbg !481
  unreachable, !dbg !481

264:                                              ; preds = %261
  %265 = add nuw nsw i32 %48, 164, !dbg !482
  %266 = icmp sgt i32 %48, 14836, !dbg !483
  br i1 %266, label %267, label %268, !dbg !484

267:                                              ; preds = %264
  call void @llvm.trap(), !dbg !485
  unreachable, !dbg !485

268:                                              ; preds = %264, %277
  %269 = phi i32 [ %279, %277 ], [ 0, %264 ]
    #dbg_value(i32 %269, !41, !DIExpression(), !486)
    #dbg_value(i32 %269, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !487)
    #dbg_value(i32 53, !46, !DIExpression(), !487)
    #dbg_value(!DIArgList(i32 %269, i32 %242), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !487)
  %270 = icmp ult i32 %269, 424, !dbg !488
  br i1 %270, label %271, label %276, !dbg !489

271:                                              ; preds = %268
    #dbg_value(float poison, !48, !DIExpression(), !490)
  %272 = uitofp nneg i32 %269 to float, !dbg !491
  %273 = fmul float %247, %272, !dbg !492
    #dbg_value(float %273, !51, !DIExpression(), !490)
  %274 = call float @llvm.sin.f32(float %273), !dbg !493
    #dbg_value(float %274, !52, !DIExpression(), !490)
  %275 = fmul float %274, 2.500000e-01, !dbg !494
  store float %275, ptr %13, align 4, !dbg !495, !tbaa !97
  br label %277, !dbg !496

276:                                              ; preds = %268
  store float 0.000000e+00, ptr %14, align 4, !dbg !497, !tbaa !97
  br label %277, !dbg !498

277:                                              ; preds = %276, %271
  %278 = phi ptr [ %14, %276 ], [ %13, %271 ]
  call void @emit_pcm(ptr noundef nonnull %278, i32 noundef 1, i32 noundef 8000) #8, !dbg !499
  %279 = add nuw nsw i32 %269, 1, !dbg !500
    #dbg_value(i32 %279, !41, !DIExpression(), !486)
  %280 = icmp eq i32 %279, 656, !dbg !501
  br i1 %280, label %281, label %268, !dbg !502, !llvm.loop !503

281:                                              ; preds = %277
  store i32 %265, ptr @output_cursor, align 4, !dbg !505, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %13), !dbg !506
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %14), !dbg !506
    #dbg_value(i32 %265, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %11), !dbg !507
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %12), !dbg !507
    #dbg_value(i32 %46, !29, !DIExpression(), !509)
    #dbg_value(i32 %265, !30, !DIExpression(), !509)
    #dbg_value(i32 53, !31, !DIExpression(), !509)
    #dbg_value(i32 29, !32, !DIExpression(), !509)
  %282 = load i1, ptr @finished, align 4, !dbg !507
  br i1 %282, label %283, label %284, !dbg !510

283:                                              ; preds = %281
  call void @llvm.trap(), !dbg !511
  unreachable, !dbg !511

284:                                              ; preds = %281
  %285 = add nuw nsw i32 %48, 246, !dbg !512
  %286 = icmp sgt i32 %48, 14754, !dbg !513
  br i1 %286, label %287, label %288, !dbg !514

287:                                              ; preds = %284
  call void @llvm.trap(), !dbg !515
  unreachable, !dbg !515

288:                                              ; preds = %284, %297
  %289 = phi i32 [ %299, %297 ], [ 0, %284 ]
    #dbg_value(i32 %289, !41, !DIExpression(), !516)
    #dbg_value(i32 %289, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !517)
    #dbg_value(i32 53, !46, !DIExpression(), !517)
    #dbg_value(!DIArgList(i32 %289, i32 %265), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !517)
  %290 = icmp ult i32 %289, 424, !dbg !518
  br i1 %290, label %291, label %296, !dbg !519

291:                                              ; preds = %288
    #dbg_value(float poison, !48, !DIExpression(), !520)
  %292 = uitofp nneg i32 %289 to float, !dbg !521
  %293 = fmul float %247, %292, !dbg !522
    #dbg_value(float %293, !51, !DIExpression(), !520)
  %294 = call float @llvm.sin.f32(float %293), !dbg !523
    #dbg_value(float %294, !52, !DIExpression(), !520)
  %295 = fmul float %294, 2.500000e-01, !dbg !524
  store float %295, ptr %11, align 4, !dbg !525, !tbaa !97
  br label %297, !dbg !526

296:                                              ; preds = %288
  store float 0.000000e+00, ptr %12, align 4, !dbg !527, !tbaa !97
  br label %297, !dbg !528

297:                                              ; preds = %296, %291
  %298 = phi ptr [ %12, %296 ], [ %11, %291 ]
  call void @emit_pcm(ptr noundef nonnull %298, i32 noundef 1, i32 noundef 8000) #8, !dbg !529
  %299 = add nuw nsw i32 %289, 1, !dbg !530
    #dbg_value(i32 %299, !41, !DIExpression(), !516)
  %300 = icmp eq i32 %299, 656, !dbg !531
  br i1 %300, label %301, label %288, !dbg !532, !llvm.loop !533

301:                                              ; preds = %297
  store i32 %285, ptr @output_cursor, align 4, !dbg !535, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %11), !dbg !536
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %12), !dbg !536
    #dbg_value(i32 %285, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  %302 = xor i32 %46, 1, !dbg !537
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %9), !dbg !538
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %10), !dbg !538
    #dbg_value(i32 %46, !29, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !540)
    #dbg_value(i32 %285, !30, !DIExpression(), !540)
    #dbg_value(i32 53, !31, !DIExpression(), !540)
    #dbg_value(i32 97, !32, !DIExpression(), !540)
  %303 = load i1, ptr @finished, align 4, !dbg !538
  br i1 %303, label %304, label %305, !dbg !541

304:                                              ; preds = %301
  call void @llvm.trap(), !dbg !542
  unreachable, !dbg !542

305:                                              ; preds = %301
  %306 = add nuw nsw i32 %48, 396, !dbg !543
  %307 = icmp sgt i32 %48, 14604, !dbg !544
  br i1 %307, label %308, label %309, !dbg !545

308:                                              ; preds = %305
  call void @llvm.trap(), !dbg !546
  unreachable, !dbg !546

309:                                              ; preds = %305
    #dbg_value(i32 150, !33, !DIExpression(), !540)
    #dbg_value(i32 150, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !540)
    #dbg_value(i32 0, !35, !DIExpression(), !540)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !540)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !540)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !540)
  %310 = icmp eq i32 %46, 1, !dbg !547
    #dbg_value(float poison, !39, !DIExpression(), !540)
  %311 = select i1 %310, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !548
    #dbg_value(float %311, !40, !DIExpression(), !540)
    #dbg_value(i32 0, !41, !DIExpression(), !549)
    #dbg_value(i32 1200, !34, !DIExpression(), !540)
  br label %312, !dbg !550

312:                                              ; preds = %321, %309
  %313 = phi i32 [ %323, %321 ], [ 0, %309 ]
    #dbg_value(i32 %313, !41, !DIExpression(), !549)
    #dbg_value(i32 %313, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !551)
    #dbg_value(i32 53, !46, !DIExpression(), !551)
    #dbg_value(!DIArgList(i32 %313, i32 %285), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !551)
  %314 = icmp ult i32 %313, 424, !dbg !552
  br i1 %314, label %315, label %320, !dbg !553

315:                                              ; preds = %312
    #dbg_value(float poison, !48, !DIExpression(), !554)
  %316 = uitofp nneg i32 %313 to float, !dbg !555
  %317 = fmul float %311, %316, !dbg !556
    #dbg_value(float %317, !51, !DIExpression(), !554)
  %318 = call float @llvm.sin.f32(float %317), !dbg !557
    #dbg_value(float %318, !52, !DIExpression(), !554)
  %319 = fmul float %318, 2.500000e-01, !dbg !558
  store float %319, ptr %9, align 4, !dbg !559, !tbaa !97
  br label %321, !dbg !560

320:                                              ; preds = %312
  store float 0.000000e+00, ptr %10, align 4, !dbg !561, !tbaa !97
  br label %321, !dbg !562

321:                                              ; preds = %320, %315
  %322 = phi ptr [ %10, %320 ], [ %9, %315 ]
  call void @emit_pcm(ptr noundef nonnull %322, i32 noundef 1, i32 noundef 8000) #8, !dbg !563
  %323 = add nuw nsw i32 %313, 1, !dbg !564
    #dbg_value(i32 %323, !41, !DIExpression(), !549)
  %324 = icmp eq i32 %323, 1200, !dbg !565
  br i1 %324, label %325, label %312, !dbg !550, !llvm.loop !566

325:                                              ; preds = %321
  store i32 %306, ptr @output_cursor, align 4, !dbg !568, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %9), !dbg !569
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %10), !dbg !569
    #dbg_value(i32 %306, !147, !DIExpression(), !154)
    #dbg_value(i32 undef, !146, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !154)
  br label %417, !dbg !570

326:                                              ; preds = %45
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %7), !dbg !571
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %8), !dbg !571
    #dbg_value(i32 %46, !29, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !575)
    #dbg_value(i32 %48, !30, !DIExpression(), !575)
    #dbg_value(i32 53, !31, !DIExpression(), !575)
    #dbg_value(i32 29, !32, !DIExpression(), !575)
  %327 = load i1, ptr @finished, align 4, !dbg !571
  br i1 %327, label %328, label %329, !dbg !576

328:                                              ; preds = %326
  call void @llvm.trap(), !dbg !577
  unreachable, !dbg !577

329:                                              ; preds = %326
  %330 = load i32, ptr @output_cursor, align 4, !dbg !578, !tbaa !60
  %331 = icmp eq i32 %330, %48, !dbg !579
  br i1 %331, label %333, label %332, !dbg !580

332:                                              ; preds = %329
  call void @llvm.trap(), !dbg !581
  unreachable, !dbg !581

333:                                              ; preds = %329
  %334 = add nuw nsw i32 %48, 82, !dbg !582
  %335 = icmp sgt i32 %48, 14918, !dbg !583
  br i1 %335, label %336, label %337, !dbg !584

336:                                              ; preds = %333
  call void @llvm.trap(), !dbg !585
  unreachable, !dbg !585

337:                                              ; preds = %333
    #dbg_value(i32 82, !33, !DIExpression(), !575)
    #dbg_value(i32 82, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !575)
    #dbg_value(i32 0, !35, !DIExpression(), !575)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !575)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !575)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !575)
  %338 = icmp eq i32 %46, 1, !dbg !586
    #dbg_value(float poison, !39, !DIExpression(), !575)
  %339 = select i1 %338, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !587
    #dbg_value(float %339, !40, !DIExpression(), !575)
    #dbg_value(i32 0, !41, !DIExpression(), !588)
    #dbg_value(i32 656, !34, !DIExpression(), !575)
  br label %340, !dbg !589

340:                                              ; preds = %349, %337
  %341 = phi i32 [ %351, %349 ], [ 0, %337 ]
    #dbg_value(i32 %341, !41, !DIExpression(), !588)
    #dbg_value(i32 %341, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !590)
    #dbg_value(i32 53, !46, !DIExpression(), !590)
    #dbg_value(!DIArgList(i32 %341, i32 %48), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !590)
  %342 = icmp ult i32 %341, 424, !dbg !591
  br i1 %342, label %343, label %348, !dbg !592

343:                                              ; preds = %340
    #dbg_value(float poison, !48, !DIExpression(), !593)
  %344 = uitofp nneg i32 %341 to float, !dbg !594
  %345 = fmul float %339, %344, !dbg !595
    #dbg_value(float %345, !51, !DIExpression(), !593)
  %346 = call float @llvm.sin.f32(float %345), !dbg !596
    #dbg_value(float %346, !52, !DIExpression(), !593)
  %347 = fmul float %346, 2.500000e-01, !dbg !597
  store float %347, ptr %7, align 4, !dbg !598, !tbaa !97
  br label %349, !dbg !599

348:                                              ; preds = %340
  store float 0.000000e+00, ptr %8, align 4, !dbg !600, !tbaa !97
  br label %349, !dbg !601

349:                                              ; preds = %348, %343
  %350 = phi ptr [ %8, %348 ], [ %7, %343 ]
  call void @emit_pcm(ptr noundef nonnull %350, i32 noundef 1, i32 noundef 8000) #8, !dbg !602
  %351 = add nuw nsw i32 %341, 1, !dbg !603
    #dbg_value(i32 %351, !41, !DIExpression(), !588)
  %352 = icmp eq i32 %351, 656, !dbg !604
  br i1 %352, label %353, label %340, !dbg !589, !llvm.loop !605

353:                                              ; preds = %349
  store i32 %334, ptr @output_cursor, align 4, !dbg !607, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %7), !dbg !608
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %8), !dbg !608
    #dbg_value(i32 %334, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(DW_OP_constu, 1, DW_OP_xor, DW_OP_stack_value), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %5), !dbg !609
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %6), !dbg !609
    #dbg_value(i32 %46, !29, !DIExpression(), !611)
    #dbg_value(i32 %334, !30, !DIExpression(), !611)
    #dbg_value(i32 53, !31, !DIExpression(), !611)
    #dbg_value(i32 29, !32, !DIExpression(), !611)
  %354 = load i1, ptr @finished, align 4, !dbg !609
  br i1 %354, label %355, label %356, !dbg !612

355:                                              ; preds = %353
  call void @llvm.trap(), !dbg !613
  unreachable, !dbg !613

356:                                              ; preds = %353
  %357 = add nuw nsw i32 %48, 164, !dbg !614
  %358 = icmp sgt i32 %48, 14836, !dbg !615
  br i1 %358, label %359, label %360, !dbg !616

359:                                              ; preds = %356
  call void @llvm.trap(), !dbg !617
  unreachable, !dbg !617

360:                                              ; preds = %356
    #dbg_value(i32 82, !33, !DIExpression(), !611)
    #dbg_value(i32 82, !34, !DIExpression(DW_OP_constu, 3, DW_OP_shl, DW_OP_stack_value), !611)
    #dbg_value(i32 0, !35, !DIExpression(), !611)
    #dbg_value(float 2.500000e-01, !36, !DIExpression(), !611)
    #dbg_value(float 6.310000e+02, !37, !DIExpression(), !611)
    #dbg_value(float 1.494000e+03, !38, !DIExpression(), !611)
  %361 = icmp eq i32 %46, 0, !dbg !618
    #dbg_value(float poison, !39, !DIExpression(), !611)
  %362 = select i1 %361, float 0x3FDFB7AF60000000, float 0x3FF2C62F40000000, !dbg !619
    #dbg_value(float %362, !40, !DIExpression(), !611)
    #dbg_value(i32 0, !41, !DIExpression(), !620)
    #dbg_value(i32 656, !34, !DIExpression(), !611)
  br label %363, !dbg !621

363:                                              ; preds = %372, %360
  %364 = phi i32 [ %374, %372 ], [ 0, %360 ]
    #dbg_value(i32 %364, !41, !DIExpression(), !620)
    #dbg_value(i32 %364, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !622)
    #dbg_value(i32 53, !46, !DIExpression(), !622)
    #dbg_value(!DIArgList(i32 %364, i32 %334), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !622)
  %365 = icmp ult i32 %364, 424, !dbg !623
  br i1 %365, label %366, label %371, !dbg !624

366:                                              ; preds = %363
    #dbg_value(float poison, !48, !DIExpression(), !625)
  %367 = uitofp nneg i32 %364 to float, !dbg !626
  %368 = fmul float %362, %367, !dbg !627
    #dbg_value(float %368, !51, !DIExpression(), !625)
  %369 = call float @llvm.sin.f32(float %368), !dbg !628
    #dbg_value(float %369, !52, !DIExpression(), !625)
  %370 = fmul float %369, 2.500000e-01, !dbg !629
  store float %370, ptr %5, align 4, !dbg !630, !tbaa !97
  br label %372, !dbg !631

371:                                              ; preds = %363
  store float 0.000000e+00, ptr %6, align 4, !dbg !632, !tbaa !97
  br label %372, !dbg !633

372:                                              ; preds = %371, %366
  %373 = phi ptr [ %6, %371 ], [ %5, %366 ]
  call void @emit_pcm(ptr noundef nonnull %373, i32 noundef 1, i32 noundef 8000) #8, !dbg !634
  %374 = add nuw nsw i32 %364, 1, !dbg !635
    #dbg_value(i32 %374, !41, !DIExpression(), !620)
  %375 = icmp eq i32 %374, 656, !dbg !636
  br i1 %375, label %376, label %363, !dbg !621, !llvm.loop !637

376:                                              ; preds = %372
  store i32 %357, ptr @output_cursor, align 4, !dbg !639, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %5), !dbg !640
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %6), !dbg !640
    #dbg_value(i32 %357, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %3), !dbg !641
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %4), !dbg !641
    #dbg_value(i32 %46, !29, !DIExpression(), !643)
    #dbg_value(i32 %357, !30, !DIExpression(), !643)
    #dbg_value(i32 53, !31, !DIExpression(), !643)
    #dbg_value(i32 29, !32, !DIExpression(), !643)
  %377 = load i1, ptr @finished, align 4, !dbg !641
  br i1 %377, label %378, label %379, !dbg !644

378:                                              ; preds = %376
  call void @llvm.trap(), !dbg !645
  unreachable, !dbg !645

379:                                              ; preds = %376
  %380 = add nuw nsw i32 %48, 246, !dbg !646
  %381 = icmp sgt i32 %48, 14754, !dbg !647
  br i1 %381, label %382, label %383, !dbg !648

382:                                              ; preds = %379
  call void @llvm.trap(), !dbg !649
  unreachable, !dbg !649

383:                                              ; preds = %379, %392
  %384 = phi i32 [ %394, %392 ], [ 0, %379 ]
    #dbg_value(i32 %384, !41, !DIExpression(), !650)
    #dbg_value(i32 %384, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !651)
    #dbg_value(i32 53, !46, !DIExpression(), !651)
    #dbg_value(!DIArgList(i32 %384, i32 %357), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !651)
  %385 = icmp ult i32 %384, 424, !dbg !652
  br i1 %385, label %386, label %391, !dbg !653

386:                                              ; preds = %383
    #dbg_value(float poison, !48, !DIExpression(), !654)
  %387 = uitofp nneg i32 %384 to float, !dbg !655
  %388 = fmul float %362, %387, !dbg !656
    #dbg_value(float %388, !51, !DIExpression(), !654)
  %389 = call float @llvm.sin.f32(float %388), !dbg !657
    #dbg_value(float %389, !52, !DIExpression(), !654)
  %390 = fmul float %389, 2.500000e-01, !dbg !658
  store float %390, ptr %3, align 4, !dbg !659, !tbaa !97
  br label %392, !dbg !660

391:                                              ; preds = %383
  store float 0.000000e+00, ptr %4, align 4, !dbg !661, !tbaa !97
  br label %392, !dbg !662

392:                                              ; preds = %391, %386
  %393 = phi ptr [ %4, %391 ], [ %3, %386 ]
  call void @emit_pcm(ptr noundef nonnull %393, i32 noundef 1, i32 noundef 8000) #8, !dbg !663
  %394 = add nuw nsw i32 %384, 1, !dbg !664
    #dbg_value(i32 %394, !41, !DIExpression(), !650)
  %395 = icmp eq i32 %394, 656, !dbg !665
  br i1 %395, label %396, label %383, !dbg !666, !llvm.loop !667

396:                                              ; preds = %392
  store i32 %380, ptr @output_cursor, align 4, !dbg !669, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %3), !dbg !670
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %4), !dbg !670
    #dbg_value(i32 %380, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %1), !dbg !671
  call void @llvm.lifetime.start.p0(i64 4, ptr nonnull %2), !dbg !671
    #dbg_value(i32 %46, !29, !DIExpression(), !673)
    #dbg_value(i32 %380, !30, !DIExpression(), !673)
    #dbg_value(i32 53, !31, !DIExpression(), !673)
    #dbg_value(i32 97, !32, !DIExpression(), !673)
  %397 = load i1, ptr @finished, align 4, !dbg !671
  br i1 %397, label %398, label %399, !dbg !674

398:                                              ; preds = %396
  call void @llvm.trap(), !dbg !675
  unreachable, !dbg !675

399:                                              ; preds = %396
  %400 = add nuw nsw i32 %48, 396, !dbg !676
  %401 = icmp sgt i32 %48, 14604, !dbg !677
  br i1 %401, label %402, label %403, !dbg !678

402:                                              ; preds = %399
  call void @llvm.trap(), !dbg !679
  unreachable, !dbg !679

403:                                              ; preds = %399, %412
  %404 = phi i32 [ %414, %412 ], [ 0, %399 ]
    #dbg_value(i32 %404, !41, !DIExpression(), !680)
    #dbg_value(i32 %404, !43, !DIExpression(DW_OP_constu, 1000, DW_OP_mul, DW_OP_constu, 8000, DW_OP_div, DW_OP_stack_value), !681)
    #dbg_value(i32 53, !46, !DIExpression(), !681)
    #dbg_value(!DIArgList(i32 %404, i32 %380), !47, !DIExpression(DW_OP_LLVM_arg, 0, DW_OP_constu, 3, DW_OP_shr, DW_OP_LLVM_arg, 1, DW_OP_plus, DW_OP_stack_value), !681)
  %405 = icmp ult i32 %404, 424, !dbg !682
  br i1 %405, label %406, label %411, !dbg !683

406:                                              ; preds = %403
    #dbg_value(float poison, !48, !DIExpression(), !684)
  %407 = uitofp nneg i32 %404 to float, !dbg !685
  %408 = fmul float %362, %407, !dbg !686
    #dbg_value(float %408, !51, !DIExpression(), !684)
  %409 = call float @llvm.sin.f32(float %408), !dbg !687
    #dbg_value(float %409, !52, !DIExpression(), !684)
  %410 = fmul float %409, 2.500000e-01, !dbg !688
  store float %410, ptr %1, align 4, !dbg !689, !tbaa !97
  br label %412, !dbg !690

411:                                              ; preds = %403
  store float 0.000000e+00, ptr %2, align 4, !dbg !691, !tbaa !97
  br label %412, !dbg !692

412:                                              ; preds = %411, %406
  %413 = phi ptr [ %2, %411 ], [ %1, %406 ]
  call void @emit_pcm(ptr noundef nonnull %413, i32 noundef 1, i32 noundef 8000) #8, !dbg !693
  %414 = add nuw nsw i32 %404, 1, !dbg !694
    #dbg_value(i32 %414, !41, !DIExpression(), !680)
  %415 = icmp eq i32 %414, 1200, !dbg !695
  br i1 %415, label %416, label %403, !dbg !696, !llvm.loop !697

416:                                              ; preds = %412
  store i32 %400, ptr @output_cursor, align 4, !dbg !699, !tbaa !60
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %1), !dbg !700
  call void @llvm.lifetime.end.p0(i64 4, ptr nonnull %2), !dbg !700
    #dbg_value(i32 %400, !147, !DIExpression(), !154)
    #dbg_value(i32 %46, !146, !DIExpression(), !154)
  br label %417

417:                                              ; preds = %142, %325, %416, %233, %45
  %418 = phi i32 [ %48, %45 ], [ %126, %142 ], [ %217, %233 ], [ %306, %325 ], [ %400, %416 ], !dbg !154
  %419 = phi i32 [ %46, %45 ], [ %99, %142 ], [ %46, %233 ], [ %302, %325 ], [ %46, %416 ], !dbg !154
    #dbg_value(i32 %419, !146, !DIExpression(), !154)
    #dbg_value(i32 %418, !147, !DIExpression(), !154)
  %420 = add nuw nsw i32 %47, 1, !dbg !701
    #dbg_value(i32 %420, !148, !DIExpression(), !157)
  %421 = icmp eq i32 %420, %34, !dbg !158
  br i1 %421, label %36, label %45, !dbg !159, !llvm.loop !702
}

declare !dbg !704 i32 @input_read(ptr noundef, i32 noundef) local_unnamed_addr #6

; Function Attrs: nocallback nofree nosync nounwind speculatable willreturn memory(none)
declare i32 @llvm.umax.i32(i32, i32) #7

attributes #0 = { nounwind uwtable "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="generic" "target-features"="+bulk-memory,+extended-const,+multivalue,+mutable-globals,+nontrapping-fptoint,+sign-ext,-atomics,-exception-handling,-half-precision,-multimemory,-reference-types,-relaxed-simd,-simd128,-tail-call" }
attributes #1 = { cold noreturn nounwind memory(inaccessiblemem: write) }
attributes #2 = { mustprogress nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #3 = { mustprogress nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #4 = { "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="generic" "target-features"="+bulk-memory,+extended-const,+multivalue,+mutable-globals,+nontrapping-fptoint,+sign-ext,-atomics,-exception-handling,-half-precision,-multimemory,-reference-types,-relaxed-simd,-simd128,-tail-call" "wasm-import-module"="env" "wasm-import-name"="emit_pcm" }
attributes #5 = { "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="generic" "target-features"="+bulk-memory,+extended-const,+multivalue,+mutable-globals,+nontrapping-fptoint,+sign-ext,-atomics,-exception-handling,-half-precision,-multimemory,-reference-types,-relaxed-simd,-simd128,-tail-call" "wasm-import-module"="env" "wasm-import-name"="emit_text" }
attributes #6 = { "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="generic" "target-features"="+bulk-memory,+extended-const,+multivalue,+mutable-globals,+nontrapping-fptoint,+sign-ext,-atomics,-exception-handling,-half-precision,-multimemory,-reference-types,-relaxed-simd,-simd128,-tail-call" "wasm-import-module"="env" "wasm-import-name"="input_read" }
attributes #7 = { nocallback nofree nosync nounwind speculatable willreturn memory(none) }
attributes #8 = { nounwind }

!llvm.dbg.cu = !{!2}
!llvm.module.flags = !{!18, !19, !20, !21, !22, !23}
!llvm.ident = !{!24}

!0 = !DIGlobalVariableExpression(var: !1, expr: !DIExpression(DW_OP_deref_size, 1, DW_OP_constu, 1, DW_OP_mul, DW_OP_constu, 0, DW_OP_plus, DW_OP_stack_value))
!1 = distinct !DIGlobalVariable(name: "finished", scope: !2, file: !9, line: 10, type: !17, isLocal: true, isDefinition: true)
!2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "clang version 19.1.7 (https://github.com/ziglang/zig-bootstrap de1b01a8c1dddf75a560123ac1c2ab182b4830da)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
!3 = !DIFile(filename: "./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0/program.c", directory: "./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0")
!4 = !{!5}
!5 = !DIBasicType(name: "float", size: 32, encoding: DW_ATE_float)
!6 = !{!7, !14, !15}
!7 = !DIGlobalVariableExpression(var: !8, expr: !DIExpression())
!8 = distinct !DIGlobalVariable(scope: null, file: !9, line: 54, type: !10, isLocal: true, isDefinition: true)
!9 = !DIFile(filename: "program.c", directory: "./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0")
!10 = !DICompositeType(tag: DW_TAG_array_type, baseType: !11, size: 40, elements: !12)
!11 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
!12 = !{!13}
!13 = !DISubrange(count: 5)
!14 = !DIGlobalVariableExpression(var: !1, expr: !DIExpression())
!15 = !DIGlobalVariableExpression(var: !16, expr: !DIExpression())
!16 = distinct !DIGlobalVariable(name: "output_cursor", scope: !2, file: !9, line: 9, type: !17, isLocal: true, isDefinition: true)
!17 = !DIBasicType(name: "int", size: 32, encoding: DW_ATE_signed)
!18 = !{i32 7, !"Dwarf Version", i32 4}
!19 = !{i32 2, !"Debug Info Version", i32 3}
!20 = !{i32 1, !"wchar_size", i32 4}
!21 = !{i32 7, !"uwtable", i32 2}
!22 = !{i32 7, !"frame-pointer", i32 2}
!23 = !{i32 7, !"debug-info-assignment-tracking", i1 true}
!24 = !{!"clang version 19.1.7 (https://github.com/ziglang/zig-bootstrap de1b01a8c1dddf75a560123ac1c2ab182b4830da)"}
!25 = distinct !DISubprogram(name: "nc_bit_pulse", scope: !9, file: !9, line: 12, type: !26, scopeLine: 12, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !28)
!26 = !DISubroutineType(types: !27)
!27 = !{!17, !17, !17, !17, !17}
!28 = !{!29, !30, !31, !32, !33, !34, !35, !36, !37, !38, !39, !40, !41, !43, !46, !47, !48, !51, !52}
!29 = !DILocalVariable(name: "encoded_bit", arg: 1, scope: !25, file: !9, line: 12, type: !17)
!30 = !DILocalVariable(name: "start_ms", arg: 2, scope: !25, file: !9, line: 12, type: !17)
!31 = !DILocalVariable(name: "signal_ms", arg: 3, scope: !25, file: !9, line: 12, type: !17)
!32 = !DILocalVariable(name: "gap_ms", arg: 4, scope: !25, file: !9, line: 12, type: !17)
!33 = !DILocalVariable(name: "total_duration", scope: !25, file: !9, line: 19, type: !17)
!34 = !DILocalVariable(name: "sample_count", scope: !25, file: !9, line: 20, type: !17)
!35 = !DILocalVariable(name: "base_phase", scope: !25, file: !9, line: 21, type: !17)
!36 = !DILocalVariable(name: "amplitude", scope: !25, file: !9, line: 24, type: !5)
!37 = !DILocalVariable(name: "f0", scope: !25, file: !9, line: 25, type: !5)
!38 = !DILocalVariable(name: "f1", scope: !25, file: !9, line: 26, type: !5)
!39 = !DILocalVariable(name: "freq", scope: !25, file: !9, line: 27, type: !5)
!40 = !DILocalVariable(name: "angular_freq", scope: !25, file: !9, line: 28, type: !5)
!41 = !DILocalVariable(name: "i", scope: !42, file: !9, line: 31, type: !17)
!42 = distinct !DILexicalBlock(scope: !25, file: !9, line: 31, column: 5)
!43 = !DILocalVariable(name: "sample_ms", scope: !44, file: !9, line: 32, type: !17)
!44 = distinct !DILexicalBlock(scope: !45, file: !9, line: 31, column: 44)
!45 = distinct !DILexicalBlock(scope: !42, file: !9, line: 31, column: 5)
!46 = !DILocalVariable(name: "signal_duration_ms", scope: !44, file: !9, line: 33, type: !17)
!47 = !DILocalVariable(name: "current_ms", scope: !44, file: !9, line: 34, type: !17)
!48 = !DILocalVariable(name: "t", scope: !49, file: !9, line: 36, type: !5)
!49 = distinct !DILexicalBlock(scope: !50, file: !9, line: 35, column: 74)
!50 = distinct !DILexicalBlock(scope: !44, file: !9, line: 35, column: 13)
!51 = !DILocalVariable(name: "phase", scope: !49, file: !9, line: 37, type: !5)
!52 = !DILocalVariable(name: "sine", scope: !49, file: !9, line: 38, type: !5)
!53 = !DILocation(line: 0, scope: !25)
!54 = !DILocation(line: 13, column: 9, scope: !55)
!55 = distinct !DILexicalBlock(scope: !25, file: !9, line: 13, column: 9)
!56 = !DILocation(line: 13, column: 9, scope: !25)
!57 = !DILocation(line: 13, column: 19, scope: !55)
!58 = !DILocation(line: 14, column: 21, scope: !59)
!59 = distinct !DILexicalBlock(scope: !25, file: !9, line: 14, column: 9)
!60 = !{!61, !61, i64 0}
!61 = !{!"int", !62, i64 0}
!62 = !{!"omnipotent char", !63, i64 0}
!63 = !{!"Simple C/C++ TBAA"}
!64 = !DILocation(line: 14, column: 18, scope: !59)
!65 = !DILocation(line: 14, column: 9, scope: !25)
!66 = !DILocation(line: 14, column: 36, scope: !59)
!67 = !DILocation(line: 15, column: 19, scope: !68)
!68 = distinct !DILexicalBlock(scope: !25, file: !9, line: 15, column: 9)
!69 = !DILocation(line: 15, column: 24, scope: !68)
!70 = !DILocation(line: 15, column: 40, scope: !68)
!71 = !DILocation(line: 16, column: 18, scope: !72)
!72 = distinct !DILexicalBlock(scope: !25, file: !9, line: 16, column: 9)
!73 = !DILocation(line: 16, column: 30, scope: !72)
!74 = !DILocation(line: 16, column: 39, scope: !72)
!75 = !DILocation(line: 16, column: 9, scope: !25)
!76 = !DILocation(line: 16, column: 48, scope: !72)
!77 = !DILocation(line: 17, column: 25, scope: !78)
!78 = distinct !DILexicalBlock(scope: !25, file: !9, line: 17, column: 9)
!79 = !DILocation(line: 17, column: 45, scope: !78)
!80 = !DILocation(line: 27, column: 18, scope: !25)
!81 = !DILocation(line: 28, column: 26, scope: !25)
!82 = !DILocation(line: 0, scope: !42)
!83 = !DILocation(line: 20, column: 48, scope: !25)
!84 = !DILocation(line: 31, column: 5, scope: !42)
!85 = !DILocation(line: 46, column: 19, scope: !25)
!86 = !DILocation(line: 47, column: 5, scope: !25)
!87 = !DILocation(line: 0, scope: !44)
!88 = !DILocation(line: 34, column: 46, scope: !44)
!89 = !DILocation(line: 35, column: 50, scope: !50)
!90 = !DILocation(line: 35, column: 13, scope: !44)
!91 = !DILocation(line: 0, scope: !49)
!92 = !DILocation(line: 37, column: 42, scope: !49)
!93 = !DILocation(line: 37, column: 40, scope: !49)
!94 = !DILocation(line: 38, column: 26, scope: !49)
!95 = !DILocation(line: 39, column: 42, scope: !49)
!96 = !DILocation(line: 39, column: 31, scope: !49)
!97 = !{!98, !98, i64 0}
!98 = !{!"float", !62, i64 0}
!99 = !DILocation(line: 40, column: 9, scope: !49)
!100 = !DILocation(line: 42, column: 31, scope: !101)
!101 = distinct !DILexicalBlock(scope: !102, file: !9, line: 40, column: 56)
!102 = distinct !DILexicalBlock(scope: !50, file: !9, line: 40, column: 20)
!103 = !DILocation(line: 43, column: 9, scope: !101)
!104 = !DILocation(line: 0, scope: !50)
!105 = !DILocation(line: 31, column: 40, scope: !45)
!106 = !DILocation(line: 31, column: 23, scope: !45)
!107 = distinct !{!107, !84, !108, !109}
!108 = !DILocation(line: 44, column: 5, scope: !42)
!109 = !{!"llvm.loop.mustprogress"}
!110 = !DISubprogram(name: "emit_pcm", scope: !111, file: !111, line: 11, type: !112, flags: DIFlagPrototyped, spFlags: DISPFlagOptimized)
!111 = !DIFile(filename: "device_abi.h", directory: "./artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/mixed-7102/221000/attempt-0")
!112 = !DISubroutineType(types: !113)
!113 = !{null, !114, !17, !17}
!114 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !5, size: 32)
!115 = distinct !DISubprogram(name: "nc_finish_sequence", scope: !9, file: !9, line: 50, type: !116, scopeLine: 50, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !118)
!116 = !DISubroutineType(types: !117)
!117 = !{!17, !17}
!118 = !{!119}
!119 = !DILocalVariable(name: "end_ms", arg: 1, scope: !115, file: !9, line: 50, type: !17)
!120 = !DILocation(line: 0, scope: !115)
!121 = !DILocation(line: 51, column: 9, scope: !122)
!122 = distinct !DILexicalBlock(scope: !115, file: !9, line: 51, column: 9)
!123 = !DILocation(line: 51, column: 9, scope: !115)
!124 = !DILocation(line: 51, column: 19, scope: !122)
!125 = !DILocation(line: 52, column: 9, scope: !126)
!126 = distinct !DILexicalBlock(scope: !115, file: !9, line: 52, column: 9)
!127 = !DILocation(line: 52, column: 23, scope: !126)
!128 = !DILocation(line: 52, column: 9, scope: !115)
!129 = !DILocation(line: 52, column: 34, scope: !126)
!130 = !DILocation(line: 53, column: 14, scope: !115)
!131 = !DILocation(line: 54, column: 5, scope: !115)
!132 = !DILocation(line: 54, column: 26, scope: !115)
!133 = !DISubprogram(name: "emit_text", scope: !111, file: !111, line: 13, type: !134, flags: DIFlagPrototyped, spFlags: DISPFlagOptimized)
!134 = !DISubroutineType(types: !135)
!135 = !{null, !136, !17}
!136 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !11, size: 32)
!137 = distinct !DISubprogram(name: "run", scope: !9, file: !9, line: 60, type: !138, scopeLine: 60, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !140)
!138 = !DISubroutineType(types: !139)
!139 = !{null}
!140 = !{!141, !145, !146, !147, !148, !150}
!141 = !DILocalVariable(name: "buffer", scope: !137, file: !9, line: 61, type: !142)
!142 = !DICompositeType(tag: DW_TAG_array_type, baseType: !11, size: 32776, elements: !143)
!143 = !{!144}
!144 = !DISubrange(count: 4097)
!145 = !DILocalVariable(name: "len", scope: !137, file: !9, line: 62, type: !17)
!146 = !DILocalVariable(name: "prev_encoded_bit", scope: !137, file: !9, line: 64, type: !17)
!147 = !DILocalVariable(name: "cursor", scope: !137, file: !9, line: 65, type: !17)
!148 = !DILocalVariable(name: "i", scope: !149, file: !9, line: 67, type: !17)
!149 = distinct !DILexicalBlock(scope: !137, file: !9, line: 67, column: 5)
!150 = !DILocalVariable(name: "c", scope: !151, file: !9, line: 68, type: !11)
!151 = distinct !DILexicalBlock(scope: !152, file: !9, line: 67, column: 35)
!152 = distinct !DILexicalBlock(scope: !149, file: !9, line: 67, column: 5)
!153 = distinct !DIAssignID()
!154 = !DILocation(line: 0, scope: !137)
!155 = !DILocation(line: 61, column: 5, scope: !137)
!156 = !DILocation(line: 62, column: 15, scope: !137)
!157 = !DILocation(line: 0, scope: !149)
!158 = !DILocation(line: 67, column: 23, scope: !152)
!159 = !DILocation(line: 67, column: 5, scope: !149)
!160 = !DILocation(line: 0, scope: !115, inlinedAt: !161)
!161 = distinct !DILocation(line: 117, column: 5, scope: !137)
!162 = !DILocation(line: 51, column: 9, scope: !122, inlinedAt: !161)
!163 = !DILocation(line: 51, column: 9, scope: !115, inlinedAt: !161)
!164 = !DILocation(line: 51, column: 19, scope: !122, inlinedAt: !161)
!165 = !DILocation(line: 52, column: 9, scope: !126, inlinedAt: !161)
!166 = !DILocation(line: 52, column: 23, scope: !126, inlinedAt: !161)
!167 = !DILocation(line: 52, column: 9, scope: !115, inlinedAt: !161)
!168 = !DILocation(line: 52, column: 34, scope: !126, inlinedAt: !161)
!169 = !DILocation(line: 53, column: 14, scope: !115, inlinedAt: !161)
!170 = !DILocation(line: 54, column: 5, scope: !115, inlinedAt: !161)
!171 = !DILocation(line: 118, column: 1, scope: !137)
!172 = !DILocation(line: 68, column: 18, scope: !151)
!173 = !{!62, !62, i64 0}
!174 = !DILocation(line: 0, scope: !151)
!175 = !DILocation(line: 70, column: 13, scope: !151)
!176 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !177)
!177 = distinct !DILocation(line: 72, column: 22, scope: !178)
!178 = distinct !DILexicalBlock(scope: !179, file: !9, line: 70, column: 23)
!179 = distinct !DILexicalBlock(scope: !151, file: !9, line: 70, column: 13)
!180 = !DILocation(line: 0, scope: !25, inlinedAt: !177)
!181 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !177)
!182 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !177)
!183 = !DILocation(line: 14, column: 21, scope: !59, inlinedAt: !177)
!184 = !DILocation(line: 14, column: 18, scope: !59, inlinedAt: !177)
!185 = !DILocation(line: 14, column: 9, scope: !25, inlinedAt: !177)
!186 = !DILocation(line: 14, column: 36, scope: !59, inlinedAt: !177)
!187 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !177)
!188 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !177)
!189 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !177)
!190 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !177)
!191 = !DILocation(line: 27, column: 18, scope: !25, inlinedAt: !177)
!192 = !DILocation(line: 28, column: 26, scope: !25, inlinedAt: !177)
!193 = !DILocation(line: 0, scope: !42, inlinedAt: !177)
!194 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !177)
!195 = !DILocation(line: 0, scope: !44, inlinedAt: !177)
!196 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !177)
!197 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !177)
!198 = !DILocation(line: 0, scope: !49, inlinedAt: !177)
!199 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !177)
!200 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !177)
!201 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !177)
!202 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !177)
!203 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !177)
!204 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !177)
!205 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !177)
!206 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !177)
!207 = !DILocation(line: 0, scope: !50, inlinedAt: !177)
!208 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !177)
!209 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !177)
!210 = distinct !{!210, !194, !211, !109}
!211 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !177)
!212 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !177)
!213 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !177)
!214 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !215)
!215 = distinct !DILocation(line: 74, column: 22, scope: !178)
!216 = !DILocation(line: 0, scope: !25, inlinedAt: !215)
!217 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !215)
!218 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !215)
!219 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !215)
!220 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !215)
!221 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !215)
!222 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !215)
!223 = !DILocation(line: 0, scope: !42, inlinedAt: !215)
!224 = !DILocation(line: 0, scope: !44, inlinedAt: !215)
!225 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !215)
!226 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !215)
!227 = !DILocation(line: 0, scope: !49, inlinedAt: !215)
!228 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !215)
!229 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !215)
!230 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !215)
!231 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !215)
!232 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !215)
!233 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !215)
!234 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !215)
!235 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !215)
!236 = !DILocation(line: 0, scope: !50, inlinedAt: !215)
!237 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !215)
!238 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !215)
!239 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !215)
!240 = distinct !{!240, !239, !241, !109}
!241 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !215)
!242 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !215)
!243 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !215)
!244 = !DILocation(line: 76, column: 37, scope: !178)
!245 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !246)
!246 = distinct !DILocation(line: 76, column: 22, scope: !178)
!247 = !DILocation(line: 0, scope: !25, inlinedAt: !246)
!248 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !246)
!249 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !246)
!250 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !246)
!251 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !246)
!252 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !246)
!253 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !246)
!254 = !DILocation(line: 27, column: 18, scope: !25, inlinedAt: !246)
!255 = !DILocation(line: 28, column: 26, scope: !25, inlinedAt: !246)
!256 = !DILocation(line: 0, scope: !42, inlinedAt: !246)
!257 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !246)
!258 = !DILocation(line: 0, scope: !44, inlinedAt: !246)
!259 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !246)
!260 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !246)
!261 = !DILocation(line: 0, scope: !49, inlinedAt: !246)
!262 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !246)
!263 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !246)
!264 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !246)
!265 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !246)
!266 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !246)
!267 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !246)
!268 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !246)
!269 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !246)
!270 = !DILocation(line: 0, scope: !50, inlinedAt: !246)
!271 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !246)
!272 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !246)
!273 = distinct !{!273, !257, !274, !109}
!274 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !246)
!275 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !246)
!276 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !246)
!277 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !278)
!278 = distinct !DILocation(line: 78, column: 22, scope: !178)
!279 = !DILocation(line: 0, scope: !25, inlinedAt: !278)
!280 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !278)
!281 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !278)
!282 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !278)
!283 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !278)
!284 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !278)
!285 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !278)
!286 = !DILocation(line: 0, scope: !42, inlinedAt: !278)
!287 = !DILocation(line: 0, scope: !44, inlinedAt: !278)
!288 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !278)
!289 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !278)
!290 = !DILocation(line: 0, scope: !49, inlinedAt: !278)
!291 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !278)
!292 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !278)
!293 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !278)
!294 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !278)
!295 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !278)
!296 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !278)
!297 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !278)
!298 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !278)
!299 = !DILocation(line: 0, scope: !50, inlinedAt: !278)
!300 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !278)
!301 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !278)
!302 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !278)
!303 = distinct !{!303, !302, !304, !109}
!304 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !278)
!305 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !278)
!306 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !278)
!307 = !DILocation(line: 80, column: 9, scope: !178)
!308 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !309)
!309 = distinct !DILocation(line: 82, column: 22, scope: !310)
!310 = distinct !DILexicalBlock(scope: !311, file: !9, line: 80, column: 30)
!311 = distinct !DILexicalBlock(scope: !179, file: !9, line: 80, column: 20)
!312 = !DILocation(line: 0, scope: !25, inlinedAt: !309)
!313 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !309)
!314 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !309)
!315 = !DILocation(line: 14, column: 21, scope: !59, inlinedAt: !309)
!316 = !DILocation(line: 14, column: 18, scope: !59, inlinedAt: !309)
!317 = !DILocation(line: 14, column: 9, scope: !25, inlinedAt: !309)
!318 = !DILocation(line: 14, column: 36, scope: !59, inlinedAt: !309)
!319 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !309)
!320 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !309)
!321 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !309)
!322 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !309)
!323 = !DILocation(line: 27, column: 18, scope: !25, inlinedAt: !309)
!324 = !DILocation(line: 28, column: 26, scope: !25, inlinedAt: !309)
!325 = !DILocation(line: 0, scope: !42, inlinedAt: !309)
!326 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !309)
!327 = !DILocation(line: 0, scope: !44, inlinedAt: !309)
!328 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !309)
!329 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !309)
!330 = !DILocation(line: 0, scope: !49, inlinedAt: !309)
!331 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !309)
!332 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !309)
!333 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !309)
!334 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !309)
!335 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !309)
!336 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !309)
!337 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !309)
!338 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !309)
!339 = !DILocation(line: 0, scope: !50, inlinedAt: !309)
!340 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !309)
!341 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !309)
!342 = distinct !{!342, !326, !343, !109}
!343 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !309)
!344 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !309)
!345 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !309)
!346 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !347)
!347 = distinct !DILocation(line: 84, column: 22, scope: !310)
!348 = !DILocation(line: 0, scope: !25, inlinedAt: !347)
!349 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !347)
!350 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !347)
!351 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !347)
!352 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !347)
!353 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !347)
!354 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !347)
!355 = !DILocation(line: 0, scope: !42, inlinedAt: !347)
!356 = !DILocation(line: 0, scope: !44, inlinedAt: !347)
!357 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !347)
!358 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !347)
!359 = !DILocation(line: 0, scope: !49, inlinedAt: !347)
!360 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !347)
!361 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !347)
!362 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !347)
!363 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !347)
!364 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !347)
!365 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !347)
!366 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !347)
!367 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !347)
!368 = !DILocation(line: 0, scope: !50, inlinedAt: !347)
!369 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !347)
!370 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !347)
!371 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !347)
!372 = distinct !{!372, !371, !373, !109}
!373 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !347)
!374 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !347)
!375 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !347)
!376 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !377)
!377 = distinct !DILocation(line: 86, column: 22, scope: !310)
!378 = !DILocation(line: 0, scope: !25, inlinedAt: !377)
!379 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !377)
!380 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !377)
!381 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !377)
!382 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !377)
!383 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !377)
!384 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !377)
!385 = !DILocation(line: 27, column: 18, scope: !25, inlinedAt: !377)
!386 = !DILocation(line: 28, column: 26, scope: !25, inlinedAt: !377)
!387 = !DILocation(line: 0, scope: !42, inlinedAt: !377)
!388 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !377)
!389 = !DILocation(line: 0, scope: !44, inlinedAt: !377)
!390 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !377)
!391 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !377)
!392 = !DILocation(line: 0, scope: !49, inlinedAt: !377)
!393 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !377)
!394 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !377)
!395 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !377)
!396 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !377)
!397 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !377)
!398 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !377)
!399 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !377)
!400 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !377)
!401 = !DILocation(line: 0, scope: !50, inlinedAt: !377)
!402 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !377)
!403 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !377)
!404 = distinct !{!404, !388, !405, !109}
!405 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !377)
!406 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !377)
!407 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !377)
!408 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !409)
!409 = distinct !DILocation(line: 88, column: 22, scope: !310)
!410 = !DILocation(line: 0, scope: !25, inlinedAt: !409)
!411 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !409)
!412 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !409)
!413 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !409)
!414 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !409)
!415 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !409)
!416 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !409)
!417 = !DILocation(line: 0, scope: !42, inlinedAt: !409)
!418 = !DILocation(line: 0, scope: !44, inlinedAt: !409)
!419 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !409)
!420 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !409)
!421 = !DILocation(line: 0, scope: !49, inlinedAt: !409)
!422 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !409)
!423 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !409)
!424 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !409)
!425 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !409)
!426 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !409)
!427 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !409)
!428 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !409)
!429 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !409)
!430 = !DILocation(line: 0, scope: !50, inlinedAt: !409)
!431 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !409)
!432 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !409)
!433 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !409)
!434 = distinct !{!434, !433, !435, !109}
!435 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !409)
!436 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !409)
!437 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !409)
!438 = !DILocation(line: 90, column: 9, scope: !310)
!439 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !440)
!440 = distinct !DILocation(line: 92, column: 22, scope: !441)
!441 = distinct !DILexicalBlock(scope: !442, file: !9, line: 90, column: 30)
!442 = distinct !DILexicalBlock(scope: !311, file: !9, line: 90, column: 20)
!443 = !DILocation(line: 0, scope: !25, inlinedAt: !440)
!444 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !440)
!445 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !440)
!446 = !DILocation(line: 14, column: 21, scope: !59, inlinedAt: !440)
!447 = !DILocation(line: 14, column: 18, scope: !59, inlinedAt: !440)
!448 = !DILocation(line: 14, column: 9, scope: !25, inlinedAt: !440)
!449 = !DILocation(line: 14, column: 36, scope: !59, inlinedAt: !440)
!450 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !440)
!451 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !440)
!452 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !440)
!453 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !440)
!454 = !DILocation(line: 27, column: 18, scope: !25, inlinedAt: !440)
!455 = !DILocation(line: 28, column: 26, scope: !25, inlinedAt: !440)
!456 = !DILocation(line: 0, scope: !42, inlinedAt: !440)
!457 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !440)
!458 = !DILocation(line: 0, scope: !44, inlinedAt: !440)
!459 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !440)
!460 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !440)
!461 = !DILocation(line: 0, scope: !49, inlinedAt: !440)
!462 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !440)
!463 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !440)
!464 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !440)
!465 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !440)
!466 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !440)
!467 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !440)
!468 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !440)
!469 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !440)
!470 = !DILocation(line: 0, scope: !50, inlinedAt: !440)
!471 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !440)
!472 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !440)
!473 = distinct !{!473, !457, !474, !109}
!474 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !440)
!475 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !440)
!476 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !440)
!477 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !478)
!478 = distinct !DILocation(line: 94, column: 22, scope: !441)
!479 = !DILocation(line: 0, scope: !25, inlinedAt: !478)
!480 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !478)
!481 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !478)
!482 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !478)
!483 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !478)
!484 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !478)
!485 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !478)
!486 = !DILocation(line: 0, scope: !42, inlinedAt: !478)
!487 = !DILocation(line: 0, scope: !44, inlinedAt: !478)
!488 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !478)
!489 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !478)
!490 = !DILocation(line: 0, scope: !49, inlinedAt: !478)
!491 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !478)
!492 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !478)
!493 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !478)
!494 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !478)
!495 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !478)
!496 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !478)
!497 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !478)
!498 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !478)
!499 = !DILocation(line: 0, scope: !50, inlinedAt: !478)
!500 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !478)
!501 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !478)
!502 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !478)
!503 = distinct !{!503, !502, !504, !109}
!504 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !478)
!505 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !478)
!506 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !478)
!507 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !508)
!508 = distinct !DILocation(line: 96, column: 22, scope: !441)
!509 = !DILocation(line: 0, scope: !25, inlinedAt: !508)
!510 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !508)
!511 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !508)
!512 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !508)
!513 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !508)
!514 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !508)
!515 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !508)
!516 = !DILocation(line: 0, scope: !42, inlinedAt: !508)
!517 = !DILocation(line: 0, scope: !44, inlinedAt: !508)
!518 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !508)
!519 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !508)
!520 = !DILocation(line: 0, scope: !49, inlinedAt: !508)
!521 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !508)
!522 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !508)
!523 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !508)
!524 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !508)
!525 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !508)
!526 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !508)
!527 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !508)
!528 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !508)
!529 = !DILocation(line: 0, scope: !50, inlinedAt: !508)
!530 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !508)
!531 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !508)
!532 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !508)
!533 = distinct !{!533, !532, !534, !109}
!534 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !508)
!535 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !508)
!536 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !508)
!537 = !DILocation(line: 98, column: 37, scope: !441)
!538 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !539)
!539 = distinct !DILocation(line: 98, column: 22, scope: !441)
!540 = !DILocation(line: 0, scope: !25, inlinedAt: !539)
!541 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !539)
!542 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !539)
!543 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !539)
!544 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !539)
!545 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !539)
!546 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !539)
!547 = !DILocation(line: 27, column: 18, scope: !25, inlinedAt: !539)
!548 = !DILocation(line: 28, column: 26, scope: !25, inlinedAt: !539)
!549 = !DILocation(line: 0, scope: !42, inlinedAt: !539)
!550 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !539)
!551 = !DILocation(line: 0, scope: !44, inlinedAt: !539)
!552 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !539)
!553 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !539)
!554 = !DILocation(line: 0, scope: !49, inlinedAt: !539)
!555 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !539)
!556 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !539)
!557 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !539)
!558 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !539)
!559 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !539)
!560 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !539)
!561 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !539)
!562 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !539)
!563 = !DILocation(line: 0, scope: !50, inlinedAt: !539)
!564 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !539)
!565 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !539)
!566 = distinct !{!566, !550, !567, !109}
!567 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !539)
!568 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !539)
!569 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !539)
!570 = !DILocation(line: 100, column: 9, scope: !441)
!571 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !572)
!572 = distinct !DILocation(line: 102, column: 22, scope: !573)
!573 = distinct !DILexicalBlock(scope: !574, file: !9, line: 100, column: 30)
!574 = distinct !DILexicalBlock(scope: !442, file: !9, line: 100, column: 20)
!575 = !DILocation(line: 0, scope: !25, inlinedAt: !572)
!576 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !572)
!577 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !572)
!578 = !DILocation(line: 14, column: 21, scope: !59, inlinedAt: !572)
!579 = !DILocation(line: 14, column: 18, scope: !59, inlinedAt: !572)
!580 = !DILocation(line: 14, column: 9, scope: !25, inlinedAt: !572)
!581 = !DILocation(line: 14, column: 36, scope: !59, inlinedAt: !572)
!582 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !572)
!583 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !572)
!584 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !572)
!585 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !572)
!586 = !DILocation(line: 27, column: 18, scope: !25, inlinedAt: !572)
!587 = !DILocation(line: 28, column: 26, scope: !25, inlinedAt: !572)
!588 = !DILocation(line: 0, scope: !42, inlinedAt: !572)
!589 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !572)
!590 = !DILocation(line: 0, scope: !44, inlinedAt: !572)
!591 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !572)
!592 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !572)
!593 = !DILocation(line: 0, scope: !49, inlinedAt: !572)
!594 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !572)
!595 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !572)
!596 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !572)
!597 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !572)
!598 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !572)
!599 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !572)
!600 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !572)
!601 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !572)
!602 = !DILocation(line: 0, scope: !50, inlinedAt: !572)
!603 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !572)
!604 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !572)
!605 = distinct !{!605, !589, !606, !109}
!606 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !572)
!607 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !572)
!608 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !572)
!609 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !610)
!610 = distinct !DILocation(line: 104, column: 22, scope: !573)
!611 = !DILocation(line: 0, scope: !25, inlinedAt: !610)
!612 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !610)
!613 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !610)
!614 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !610)
!615 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !610)
!616 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !610)
!617 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !610)
!618 = !DILocation(line: 27, column: 18, scope: !25, inlinedAt: !610)
!619 = !DILocation(line: 28, column: 26, scope: !25, inlinedAt: !610)
!620 = !DILocation(line: 0, scope: !42, inlinedAt: !610)
!621 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !610)
!622 = !DILocation(line: 0, scope: !44, inlinedAt: !610)
!623 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !610)
!624 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !610)
!625 = !DILocation(line: 0, scope: !49, inlinedAt: !610)
!626 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !610)
!627 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !610)
!628 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !610)
!629 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !610)
!630 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !610)
!631 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !610)
!632 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !610)
!633 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !610)
!634 = !DILocation(line: 0, scope: !50, inlinedAt: !610)
!635 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !610)
!636 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !610)
!637 = distinct !{!637, !621, !638, !109}
!638 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !610)
!639 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !610)
!640 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !610)
!641 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !642)
!642 = distinct !DILocation(line: 106, column: 22, scope: !573)
!643 = !DILocation(line: 0, scope: !25, inlinedAt: !642)
!644 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !642)
!645 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !642)
!646 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !642)
!647 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !642)
!648 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !642)
!649 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !642)
!650 = !DILocation(line: 0, scope: !42, inlinedAt: !642)
!651 = !DILocation(line: 0, scope: !44, inlinedAt: !642)
!652 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !642)
!653 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !642)
!654 = !DILocation(line: 0, scope: !49, inlinedAt: !642)
!655 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !642)
!656 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !642)
!657 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !642)
!658 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !642)
!659 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !642)
!660 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !642)
!661 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !642)
!662 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !642)
!663 = !DILocation(line: 0, scope: !50, inlinedAt: !642)
!664 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !642)
!665 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !642)
!666 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !642)
!667 = distinct !{!667, !666, !668, !109}
!668 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !642)
!669 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !642)
!670 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !642)
!671 = !DILocation(line: 13, column: 9, scope: !55, inlinedAt: !672)
!672 = distinct !DILocation(line: 108, column: 22, scope: !573)
!673 = !DILocation(line: 0, scope: !25, inlinedAt: !672)
!674 = !DILocation(line: 13, column: 9, scope: !25, inlinedAt: !672)
!675 = !DILocation(line: 13, column: 19, scope: !55, inlinedAt: !672)
!676 = !DILocation(line: 16, column: 30, scope: !72, inlinedAt: !672)
!677 = !DILocation(line: 16, column: 39, scope: !72, inlinedAt: !672)
!678 = !DILocation(line: 16, column: 9, scope: !25, inlinedAt: !672)
!679 = !DILocation(line: 16, column: 48, scope: !72, inlinedAt: !672)
!680 = !DILocation(line: 0, scope: !42, inlinedAt: !672)
!681 = !DILocation(line: 0, scope: !44, inlinedAt: !672)
!682 = !DILocation(line: 35, column: 50, scope: !50, inlinedAt: !672)
!683 = !DILocation(line: 35, column: 13, scope: !44, inlinedAt: !672)
!684 = !DILocation(line: 0, scope: !49, inlinedAt: !672)
!685 = !DILocation(line: 37, column: 42, scope: !49, inlinedAt: !672)
!686 = !DILocation(line: 37, column: 40, scope: !49, inlinedAt: !672)
!687 = !DILocation(line: 38, column: 26, scope: !49, inlinedAt: !672)
!688 = !DILocation(line: 39, column: 42, scope: !49, inlinedAt: !672)
!689 = !DILocation(line: 39, column: 31, scope: !49, inlinedAt: !672)
!690 = !DILocation(line: 40, column: 9, scope: !49, inlinedAt: !672)
!691 = !DILocation(line: 42, column: 31, scope: !101, inlinedAt: !672)
!692 = !DILocation(line: 43, column: 9, scope: !101, inlinedAt: !672)
!693 = !DILocation(line: 0, scope: !50, inlinedAt: !672)
!694 = !DILocation(line: 31, column: 40, scope: !45, inlinedAt: !672)
!695 = !DILocation(line: 31, column: 23, scope: !45, inlinedAt: !672)
!696 = !DILocation(line: 31, column: 5, scope: !42, inlinedAt: !672)
!697 = distinct !{!697, !696, !698, !109}
!698 = !DILocation(line: 44, column: 5, scope: !42, inlinedAt: !672)
!699 = !DILocation(line: 46, column: 19, scope: !25, inlinedAt: !672)
!700 = !DILocation(line: 47, column: 5, scope: !25, inlinedAt: !672)
!701 = !DILocation(line: 67, column: 31, scope: !152)
!702 = distinct !{!702, !159, !703, !109}
!703 = !DILocation(line: 114, column: 5, scope: !149)
!704 = !DISubprogram(name: "input_read", scope: !111, file: !111, line: 10, type: !705, flags: DIFlagPrototyped, spFlags: DISPFlagOptimized)
!705 = !DISubroutineType(types: !706)
!706 = !{!17, !136, !17}
