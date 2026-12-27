"""Transcribe recordings with word times (faster-whisper).  transcribe.py small.en <threads> files..."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import sys,json,subprocess,numpy as np
from faster_whisper import WhisperModel
m=WhisperModel(sys.argv[1],device="cpu",compute_type="int8",cpu_threads=int(sys.argv[2]))
def load(f):
    r=subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
    return np.frombuffer(r,np.float32)
for f in sys.argv[3:]:
    segs,info=m.transcribe(load(f),language="en",word_timestamps=True,vad_filter=False,beam_size=5,condition_on_previous_text=False)
    out=[]
    for s in segs:
        out.append(dict(start=s.start,end=s.end,text=s.text,words=[(w.word,round(w.start,2),round(w.end,2),round(w.probability,2)) for w in (s.words or [])]))
    json.dump(out,open(f.rsplit(".",1)[0]+".asr.json","w"),indent=0)
    print("##",f,info.language); 
    for o in out: print(f"[{o['start']:.2f}-{o['end']:.2f}] {o['text'].strip()}")
    sys.stdout.flush()
