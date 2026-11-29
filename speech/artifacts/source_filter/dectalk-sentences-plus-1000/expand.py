import hashlib,json,random,re,shutil,subprocess,tempfile,wave
from pathlib import Path
root=Path(__file__).resolve().parent
parent=root.parent/"dectalk-sentences-1"
def tok(s):return tuple(re.findall('[a-z]+',s.lower()))
def main():
    old=json.loads((parent/'manifest.json').read_text())
    reserved={tok(part) for row in old for part in row['text'].split(';')}
    vocab=set((root.parent/'dectalk-250-1/vocabulary.txt').read_text().split())
    rng=random.Random(1802)
    acts=['see that big red boat','hear that dog near me','walk with that shy cat','cook that fish with me','read that book with Kay','sit near that tall tree','get that green coat','keep that red cup','play that drum with me','hear that ship near that bay','pick that rose with me','see those three fish','make that meal with me','see that light near that gate','walk near that farm','hear that song with me','choose that blue shirt','move that chair near me','keep that map with me','put that cup near that bowl','pack that pink coat','read that name with me','kick that rock near that gate','see that fox near that tree'.replace('fox','goat'),'pick that thin red thread','get that cake from Kay'.replace('from Kay','with Kay'),'walk west with that dog','hear that bell near that shed'.replace('bell','drum'),'see that kite near that tree'.replace('kite','bird').replace('bird','cat')]
    subjects=['Kay','he','she','you','we','they','Dad']
    def clause():
        a,b=rng.sample(acts,2);x,y=rng.sample(subjects,2)
        return rng.choice([f"though {x} can {a}, {y} will soon {b}",f"{x} can {a}, then {y} can {b}",f"{x} will {a} though {y} can {b}"])
    texts=[];seen=set()
    while len(texts)<1000:
        pieces=[clause() for _ in range(1+int(len(texts)%2==0))]
        if any(tok(p) in reserved for p in pieces):continue
        s='; '.join(pieces)+'.';s=s[0].upper()+s[1:]
        if tok(s) in seen:continue
        assert set(tok(s))<=vocab
        seen.add(tok(s));texts.append(s)
    manifest=root/'manifest.json'
    if manifest.exists():assert texts==json.loads(manifest.read_text())
    else:manifest.write_text(json.dumps(texts,indent=2))
    dist=Path.home()/'dectalk-c/dist'
    dest=root/'teacher';dest.mkdir(exist_ok=True)
    hashes=set()
    with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
        short=Path(tmp)/'w.wav'
        for i,text in enumerate(texts):
            path=dest/f'{i:04}.wav'
            if not path.exists():
                short.unlink(missing_ok=True)
                subprocess.run([dist/'say','-r','150','-e','1','-fo',short,'-a',text],cwd=dist,check=True,timeout=30)
                shutil.copyfile(short,path)
            with wave.open(str(path)) as f:
                assert f.getframerate()==11025 and f.getnframes()>22050
                hashes.add(hashlib.sha256(f.readframes(f.getnframes())).digest())
    assert len(hashes)==1000
    print('1000 distinct recordings verified',flush=True)
if __name__=='__main__':main()
