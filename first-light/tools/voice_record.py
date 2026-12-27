"""Record narration takes; finished ones are skipped.  voice_record.py <threads> <seeds> <lines|all> <style@reference> ..."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import sys,time,os; sys.path[:0]=[ROOT+"/tools",ROOT+"/audio"]
import torch,numpy as np,soundfile as sf,voice_model; from script import LINES,spoken,RECORDED,PAUSED
ST={"dots":"(slow, calm and tender, unhurried, with quiet awe)","calm":"(slow, calm and tender, unhurried, with quiet awe)","none":"","slow":"(very slowly, softly, with long breaths and wonder)"}
PT={"slowf_a_12":"Look up, on a clear dark night, and you are looking into the past. Moonlight is a little over one second old. Sunlight, eight minutes. And this faint smudge of light, the Andromeda Galaxy, left home two and a half million years ago, before our species existed.","brit_f_12":"Look up, on a clear dark night, and you are looking into the past. The Andromeda Galaxy sent out this light two and a half million years ago, before our species existed."}; PT["slowf_b_12"]=PT["slowf_a_12"]; PT["brits"]=PT["brit_f_12"]
th=int(sys.argv[1]); seeds=[int(a) for a in sys.argv[2].split(",")]; ids=None if sys.argv[3]=="all" else sys.argv[3].split(",")
m=voice_model.load(th); sr=m.tts_model.sample_rate; print("loaded",flush=True)
for s in seeds:
    for cfg in sys.argv[4:]:
        cont=cfg.endswith("+cont"); c=cfg.replace("+cont",""); st,ref=(c.split("@")+["brit_f_12"])[:2]
        D={i:t for i,_,t in LINES}; D.update(RECORDED); D.update(PAUSED if cfg.startswith('dots') else {})
        for i in (ids or list(D)):
            t=" ".join(D[k] for k in i.split("+"))      # a1+a2: two lines spoken in one breath, cut apart later
            o=f"vo/take/{i}_{cfg}_{s}.wav"
            if os.path.exists(o): continue
            torch.manual_seed(s); np.random.seed(s); a=time.time(); k=dict(prompt_wav_path=f"vo/aud/{ref}.wav",prompt_text=PT[ref],reference_wav_path=f"vo/aud/{ref}.wav") if cont else dict(reference_wav_path=f"vo/aud/{ref}.wav")
            w=m.generate(text=ST[st]+spoken(t),cfg_value=2.0,inference_timesteps=10,**k); sf.write(o,w,sr); print(f"TAKE {i} {cfg} {s} dur {len(w)/sr:.1f} words/min {len(spoken(t).split())/(len(w)/sr)*60:.0f} took {time.time()-a:.0f}",flush=True)
print("DONE",flush=True)
