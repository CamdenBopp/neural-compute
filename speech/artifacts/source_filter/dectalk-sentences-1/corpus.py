from pathlib import Path
import random, json, subprocess, tempfile, shutil, re
from scipy.io.wavfile import read

out=Path(__file__).resolve().parent
vocab=(out.parent/'dectalk-250-1/vocabulary.txt').read_text().split()
def tokens(s): return re.findall("[a-z]+",s.lower())
def main():
    rng=random.Random(1801)
    # Vary the people, actions and objects. All words have a pretrained embedding.
    subjects=["Kay","she","he","you","we","they","Dad"]
    actions=["see that big red boat","hear that dog near me","walk with that shy cat",
             "cook that fish with me","read that book with Kay","sit near that tall tree",
             "get that green coat","pack that blue bag".replace("bag","book"),"open that gate".replace("open","see"),
             "keep that red cup","play that drum with me","hear that ship near that bay",
             "pick that rose with me","see those three sheep".replace("sheep","fish"),"make that meal with me",
             "see that light near that gate","walk near that farm","hear that song with me"]
    rows=[]; seen=set()
    while len(rows)<72:
        a,b=rng.sample(actions,2)
        x,y=rng.sample(subjects,2)
        # Capitalization is restored for proper names within the sentence.
        forms=[f"Though {x} can {a}, {y} will soon {b}.",
               f"{x} can {a}, then {y} can {b}.",
               f"{x} will {a} though {y} can still {b}.".replace("can still","can"),
               f"{x} can {a} with care, though {y} will {b}.".replace(" with care","")]
        s=rng.choice(forms); s=s[0].upper()+s[1:]
        if s.lower() in seen: continue
        seen.add(s.lower())
        assert set(tokens(s))<=set(vocab)
        rows.append(dict(text=s,split="train" if len(rows)<64 else "test"))
    # Reserve longer, multi-clause utterances in both splits; use disjoint source clauses by split.
    for split,count in (("train",32),("test",8)):
        pool=[r["text"] for r in rows if r["split"]==split and r["text"].count(";")==0]
        for _ in range(count):
            while True:
                a,b=rng.sample(pool,2)
                b=b[0].lower()+b[1:] if not b.startswith(("Kay","Dad")) else b
                sentence=a[:-1]+"; "+b
                if sentence.lower() not in seen:break
            seen.add(sentence.lower())
            rows.append(dict(text=sentence,split=split))
    (out/"manifest.json").write_text(json.dumps(rows,indent=2))
    dist=Path.home()/"dectalk-c/dist"
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        short=Path(tmp)/"w.wav"
        for i,r in enumerate(rows):
            path=out/"teacher"/f"{i:03}.wav"
            path.parent.mkdir(exist_ok=True)
            if path.exists(): continue
            short.unlink(missing_ok=True)
            subprocess.run([dist/"say","-r","150","-e","1","-fo",short,"-a",r["text"]],
                           cwd=dist,check=True,timeout=30)
            sr,x=read(short)
            assert len(x)>sr*2 and x.ndim==1
            shutil.copyfile(short,path)
    print("recorded",len(rows),flush=True)
if __name__=="__main__":main()
