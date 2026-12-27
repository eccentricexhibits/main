"""Cut grouped takes into single lines at the quietest point between them, score each version, choose the best. voice_score.py [threads]  -> vo/pick.json"""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import sys, json, re, glob, os, difflib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,ROOT+"/audio")
import numpy as np, soundfile as sf, torch, librosa
from script import LINES, spoken
torch.set_num_threads(int(sys.argv[1]) if len(sys.argv)>1 else 2); from distillmos import ConvTransformerSQAModel; M=ConvTransformerSQAModel(); M.eval()
T={i:spoken(t) for i,_,t in LINES}; T["n4"]=""; T["n4a"]="And then, the mirror."; T["n4b"]="Eighteen segments of beryllium, coated in gold."; NUM={"344":"three hundred and forty four","18":"eighteen","280":"two hundred and eighty","700":"seven hundred","13.8":"thirteen point eight","1946":"nineteen forty six","1993":"nineteen ninety three","2021":"twenty twenty one","2026":"twenty twenty six","13":"thirteen","6,500":"six and a half thousand","5":"five","7":"seven","1":"one","50th":"fiftieth"}
def N(s): return [x for w in s.lower().replace("-"," ").replace("\u2019","'").split() for x in re.sub(r"[^a-z0-9 ]","",NUM.get(w.strip(".,!?"),w)).split()]
CACHE=json.load(open("vo/pick_cache.json")) if os.path.exists("vo/pick_cache.json") else {}; R={}
for f in sorted(g for c in ("calm","dots","slow","alt1","alt2") for g in glob.glob(f"vo/take/*_{c}@brits_*.wav")):
    b=f.split("/")[-1][:-4]; ids=b.split("_")[0].split("+"); j=f[:-4]+".asr.json"
    if any(i not in T for i in ids) or not os.path.exists(j): continue
    L=[k for i in ids for k in (["n4a","n4b"] if i=="n4" else [i])]; W=[w for s in json.load(open(j)) for w in s["words"]]; B=[(x,w[1],w[2]) for w in W for x in N(w[0])]; A=[(x,k) for k in L for x in N(T[k])]; hit={k:[] for k in L}; bad={k:0 for k in L}
    for o,p,q,r,s in difflib.SequenceMatcher(None,[a[0] for a in A],[c[0] for c in B],autojunk=False).get_opcodes():
        for n in range(p,q):
            k=A[n][1]
            if o=="equal": hit[k].append(r+n-p)
            else: bad[k]+=1
    if any(not hit[k] for k in L): print("!!",b,"line missing"); continue
    x,sr=sf.read(f); x=x if x.ndim==1 else x.mean(1); e=np.convolve(x**2,np.ones(int(.05*sr))/int(.05*sr),"same"); cut=[0.]
    for k,m in zip(L,L[1:]): a,c=B[hit[k][-1]][2]-.12,B[hit[m][0]][1]+.12; a,c=min(a,c-.05),max(c,a+.05); s0=int(max(a,0)*sr); g=e[s0:int(c*sr)]; cut.append((s0+int(g.argmin()))/sr)
    cut.append(len(x)/sr)
    for k,a,c in zip(L,cut,cut[1:]):
        key=f"{b}|{k}|{a:.2f}|{c:.2f}"; y=x[int(a*sr):int(c*sr)]; ab=np.convolve(y**2,np.ones(960)/960,"same"); on=np.flatnonzero(ab>ab.max()*10**-4.4); d=(on[-1]-on[0])/sr
        if key not in CACHE:
            z=librosa.resample(y.astype(np.float32),orig_sr=sr,target_sr=16000)
            with torch.no_grad(): CACHE[key]=float(M(torch.tensor(z)[None]))
        R.setdefault(k,[]).append(dict(file=b+".wav",a=round(a,3),b=round(c,3),mos=round(CACHE[key],2),dur=round(d,2),wpm=round(len(T[k].split())/d*60),bad=bad[k]))
json.dump(CACHE,open("vo/pick_cache.json","w")); best={}
for k in [i for i,_,_ in LINES]:
    if k not in R: print(k,"NONE"); continue
    for r in R[k]: r["score"]=round(r["mos"]-.25*r["bad"]-.012*max(0,r["wpm"]-150)-.012*max(0,112-r["wpm"]),2)
    R[k].sort(key=lambda r:-r["score"]); b=R[k][0]; best[k]=[b["file"],b["a"],b["b"]]; print(f"{k:4s}"," | ".join(f"{r['score']:.2f} ({r['mos']:.2f}, {r['dur']:.1f}s, {r['wpm']}wpm{', bad '+str(r['bad']) if r['bad'] else ''}) {r['file'].replace('@brits','').replace('.wav','')}" for r in R[k][:5]))
json.dump(R,open("vo/pick.json","w"),indent=0); json.dump(best,open("vo/best.json","w"),indent=0)
