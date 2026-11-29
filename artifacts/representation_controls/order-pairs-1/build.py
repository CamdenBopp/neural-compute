import ctypes
from pathlib import Path
import numpy as np
from representation_controls.corpus import command,decoded,text_bytes,save,sha

out=Path(__file__).resolve().parent
families=[(a,m) for a in range(1,7) for m in (7,15,31,63)]
permutation=np.random.default_rng(148811).permutation(len(families)).tolist()
plan=[dict(increment=a,mask=m,split="train" if i in permutation[:14] else "valid" if i in permutation[14:18] else "test")
      for i,(a,m) in enumerate(families)]
assert not (out/"plan.json").exists()
save(out/"plan.json",dict(families=plan,support=[0,64,128,192],builder_sha256=sha(__file__)))
rows=[]
for i,f in enumerate(plan):
    a,m=f["increment"],f["mask"]
    source=[f"add w0, w0, #{a}",f"and w0, w0, #{m}"]
    pair=[]
    for variant in ("add_then_and","and_then_add"):
        d=out/f"{i:02d}"/variant
        d.mkdir(parents=True)
        ops=source if variant=="add_then_and" else source[::-1]
        path=d/"program.s"
        path.write_text(".text\n.p2align 2\n.globl _compute\n_compute:\n"+"\n".join(ops)+"\nret\n")
        obj=d/"program.o"
        lib=d/"program.dylib"
        command(["xcrun","clang","-arch","arm64","-c",str(path),"-o",str(obj)],d,0)
        command(["xcrun","clang","-arch","arm64","-dynamiclib",str(obj),"-o",str(lib)],d,1)
        code=text_bytes(obj.read_bytes())
        ins=decoded(command(["xcrun","llvm-objdump","-d",str(obj)],d,2),code)
        assert len(code)==12 and len(ins)==3
        handle=ctypes.CDLL(str(lib))
        func=handle.compute
        func.argtypes=[ctypes.c_uint32]
        func.restype=ctypes.c_uint32
        assert ctypes.string_at(ctypes.cast(func,ctypes.c_void_p).value,12)==code
        outputs=[func(x) for x in range(256)]
        expected=[(x+a)&m if variant=="add_then_and" else (x&m)+a for x in range(256)]
        assert outputs==expected
        pair.append(dict(variant=variant,bytes=code.hex(),instructions=ins,outputs=outputs))
    first,second=pair
    assert first["bytes"]!=second["bytes"]
    assert sorted(first["bytes"][k:k+8] for k in (0,8,16))==sorted(second["bytes"][k:k+8] for k in (0,8,16))
    assert all(first["outputs"][x]==second["outputs"][x] for x in (0,64,128,192))
    different=[x for x in range(256) if first["outputs"][x]!=second["outputs"][x]]
    assert different
    rows.append(dict(family=i,split=f["split"],variants=pair,disagreement_queries=different))
save(out/"corpus.json",rows)
