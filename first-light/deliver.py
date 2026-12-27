"""Put a finished render together: picture + stereo and 5.1 sound + subtitles + chapters, and a light H.264 copy (stereo) that plays anywhere.
  deliver.py <wide|imax|dome> [pieces] [master] [parts] [light] [web] | deliver.py sound
      pieces: the light copy of every 10-second piece as soon as it is rendered; parts: the master in several files, none above 400 MB; web: a leaner copy for web/split.py
      reads $FL_OUT/<fmt>_silent.mkv and $FL_OUT/audio/, writes $FL_OUT/final/"""
import sys, os, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE+"/engine")
import fl
OUT = os.environ.get("FL_OUT", fl.SCR+"/out"); FIN = OUT+"/final"; AU = OUT+"/audio"
NAME = {"wide": "first-light_16x9_2160p24", "imax": "first-light_imax_143_24", "dome": "first-light_fulldome_4k30"}; LIGHT = {"wide": ("first-light_16x9_1080p24", "1920:1080", 19), "imax": ("first-light_imax_143_2k24", "2048:1432", 21.5), "dome": ("first-light_fulldome_2k30", "2048:2048", 23.5)}; TWIN = {"dome": 26.7}      # its web copy is made from the master too, in the same go: moving stars cost it so many bits that a copy of a copy would show
CHAPTERS = [(0, "Looking into the past"), (49.6, "Above the air"), (99.6, "Discovery"), (159.2, "The flaw"), (179, "The repair"), (205.6, "What Hubble saw"), (276.8, "The deep field"), (316, "Stretched light"), (340.6, "Webb leaves Earth"), (364.8, "The unfolding"), (419.8, "Webb's first light"), (464.2, "Cosmic Cliffs"), (488.6, "Other worlds"), (508.6, "The most distant galaxy"), (524.6, "Today"), (541, "Where gold comes from"), (566.2, "Credits")]
def run(*a): print(" ".join(a)[:300], flush=True); subprocess.run(a, check=True)
def meta(a=0, b=600):
    p = OUT+"/chapters.txt"; c = CHAPTERS+[(600, "")]; c = [(max(x, a)-a, min(y, b)-a, t) for (x, t), (y, _) in zip(c, c[1:]) if y > a+1 and x < b]
    open(p, "w").write(";FFMETADATA1\ntitle=First Light: the story of Hubble and Webb\ndate=2026\ncomment=Picture and data credits are at the end of the film and in the show notes.\n"+"".join(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(x*1000)}\nEND={int(y*1000)}\ntitle={t}\n" for x, y, t in c)); return p
def subtitles_off(path):
    """Clear the 'enabled' bit of the subtitle track (ffmpeg always sets it), so players offer subtitles but do not show them unasked."""
    import struct
    def boxes(f, a, b):
        while a < b-8:
            f.seek(a); n, t = struct.unpack(">I4s", f.read(8)); h = 8
            if n == 1: n = struct.unpack(">Q", f.read(8))[0]; h = 16
            if n == 0: n = b-a
            yield t, a+h, a+n; a += n
    with open(path, "r+b") as f:
        for t, a, b in boxes(f, 0, os.path.getsize(path)):
            if t != b"moov": continue
            for t2, a2, b2 in boxes(f, a, b):
                if t2 != b"trak": continue
                head = kind = None
                for t3, a3, b3 in boxes(f, a2, b2):
                    if t3 == b"tkhd": head = a3
                    if t3 == b"mdia":
                        for t4, a4, _ in boxes(f, a3, b3):
                            if t4 == b"hdlr": f.seek(a4+8); kind = f.read(4)
                if kind == b"sbtl": f.seek(head+3); v = f.read(1)[0]; f.seek(head+3); f.write(bytes([v & ~1]))
def mux(video, out, vopts, a=0, b=600, surround=True):
    """Picture + sound (stereo, and 5.1 for the masters) + subtitles + chapters; [a, b] is the stretch of the film that `video` shows."""
    cut = lambda p: ["-ss", str(a), "-t", str(b-a), "-i", p] if (a, b) != (0, 600) else ["-i", p]; srt = OUT+"/first-light_en.srt"
    if (a, b) != (0, 600): srt = OUT+"/part.srt"; shift_subtitles(OUT+"/first-light_en.srt", srt, a, b)
    run("ffmpeg", "-v", "error", "-stats_period", "60", "-y", *video, "-i", srt, "-i", meta(a, b), *cut(AU+"/stereo.wav"), *(cut(AU+"/surround51.wav") if surround else []), "-map", "0:v", "-map", "3:a", *(["-map", "4:a"] if surround else []), "-map", "1:s", "-map_metadata", "2", "-map_chapters", "2", *vopts, "-c:a", "aac", "-b:a:0", "320k", "-metadata:s:a:0", "language=eng", "-metadata:s:a:0", "title=Stereo", "-disposition:a:0", "default", *(["-b:a:1", "640k", "-filter:a:1", "aformat=channel_layouts=5.1", "-metadata:s:a:1", "language=eng", "-metadata:s:a:1", "title=5.1 surround", "-disposition:a:1", "0"] if surround else []), "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-disposition:s:0", "0", "-t", str(b-a), "-movflags", "+faststart", out); subtitles_off(out)
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", out], capture_output=True, text=True).stdout); print(os.path.basename(out), f"{os.path.getsize(out)/1e6:.0f} MB, {float(j['format']['duration']):.2f} s", "|", "; ".join(f"{s['codec_name']} {s.get('width', '')}{'x' if 'width' in s else ''}{s.get('height', s.get('channels', ''))} {s.get('nb_frames', '')}" for s in j["streams"]), flush=True)
def shift_subtitles(src, out, a, b):
    s = lambda t: (lambda h, m, x: int(h)*3600+int(m)*60+float(x.replace(",", ".")))(*t.split(":")); w = lambda t: f"{int(t)//3600:02d}:{int(t)//60%60:02d}:{t%60:06.3f}".replace(".", ","); r = []
    for c in open(src, encoding="utf-8-sig").read().strip().split("\n\n"):
        l = c.splitlines(); x, y = map(s, l[1].split(" --> "))
        if y > a+.05 and x < b-.05: r.append(f"{len(r)+1}\n{w(max(x, a)-a)} --> {w(min(y, b)-a)}\n"+"\n".join(l[2:]))
    open(out, "w").write("\n\n".join(r)+"\n")
def parts(f, limit=405e6):
    """The full-size master in as few parts as fit below the limit. Each plays by itself; joined end to end they are the master again."""
    size = [os.path.getsize(f"{OUT}/{f}/s{k:03d}.mkv")+10*(320+640)*125+3e4 for k in range(60)]
    def split(cap):
        c, t = [0], 0.
        for k, x in enumerate(size):
            if t+x > cap: c.append(k); t = 0.
            t += x
        return c+[60]
    n = len(split(limit))-1; c = split(next(x for x in range(int(max(size)), int(limit)+10**6, 10**6) if len(split(x))-1 == n))      # the fewest parts, as equal as possible
    for i, (a, b) in enumerate(zip(c, c[1:])):
        if os.environ.get("FL_PART", str(i+1)) != str(i+1): continue            # just one of them, to replace it
        l = OUT+"/part.txt"; open(l, "w").write("".join(f"file '{OUT}/{f}/s{k:03d}.mkv'\n" for k in range(a, b))); mux(["-f", "concat", "-safe", "0", "-i", l], f"{FIN}/{NAME[f]}_part{i+1}of{n}.mp4", ["-c:v", "copy", "-tag:v", "hvc1"], 10*a, 10*b)
def pieces(f, wait=False):
    """The light copy, ten seconds at a time, next to a running render if need be ($FL_JOBS pieces at once). The quality settings keep each film below 400 MB."""
    import time; from concurrent.futures import ThreadPoolExecutor
    _, s, q = LIGHT[f]; q = float(os.environ.get("FL_CRF", q)); d = f"{OUT}/{f}_light"; os.makedirs(d, exist_ok=True); f in TWIN and os.makedirs(f"{OUT}/{f}_web", exist_ok=True)
    def one(k):
        i, o = f"{OUT}/{f}/s{k:03d}.mkv", f"{d}/s{k:03d}.mkv"
        while not os.path.exists(i): assert wait, ("not rendered yet", k); time.sleep(5)
        def h264(tag, q, rate, buf, g, x, o): return ["-map", tag, "-c:v", "libx264", "-threads", os.environ.get("FL_THREADS", "0"), "-preset", "medium", "-crf", str(q), "-profile:v", "high", "-maxrate", rate, "-bufsize", buf, "-g", g, "-x264-params", "aq-mode=3:aq-strength=0.9"+x, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-f", "matroska", o+".part"]
        size = f"scale={s}:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p"; o2 = f"{OUT}/{f}_web/s{k:03d}.mkv"; two = f in TWIN
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "1", "-i", i, "-filter_complex", f"[0:v]{size}"+(",split[a][b]" if two else "[a]"), *h264("[a]", q, "16M", "24M", "300" if two else "120", ":deblock=-1,-1", o), *(h264("[b]", TWIN[f], "12M", "18M", "300", "", o2) if two else [])], check=True)
        if two: os.replace(o2+".part", o2)
        os.replace(o+".part", o); print(time.strftime("%H:%M:%S"), f, k, f"{os.path.getsize(o)/1e6:.1f} MB"+(f", web {os.path.getsize(o2)/1e6:.1f} MB" if two else ""), flush=True)
    todo = [k for k in range(60) if not os.path.exists(f"{d}/s{k:03d}.mkv")]; todo.sort(key=lambda k: not os.path.exists(f"{OUT}/{f}/s{k:03d}.mkv"))
    with ThreadPoolExecutor(int(os.environ.get("FL_JOBS", 1))) as ex: list(ex.map(one, todo))
def web(f):
    """A leaner copy of the light copy for the browser: a web page may hold 256 MB in all."""
    from concurrent.futures import ThreadPoolExecutor
    q = os.environ.get("FL_CRF", {"wide": "22.8", "imax": "24", "dome": "26"}[f]); d = f"{OUT}/{f}_web"; os.makedirs(d, exist_ok=True)
    def one(k):
        o = f"{d}/s{k:03d}.mkv"
        if not os.path.exists(o): subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "1", "-i", f"{OUT}/{f}_light/s{k:03d}.mkv", "-c:v", "libx264", "-threads", os.environ.get("FL_THREADS", "0"), "-preset", "medium", "-crf", q, "-profile:v", "high", "-maxrate", "12M", "-bufsize", "18M", "-g", "300", "-x264-params", "aq-mode=3:aq-strength=0.9", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-f", "matroska", o+".part"], check=True); os.replace(o+".part", o)
    with ThreadPoolExecutor(int(os.environ.get("FL_JOBS", 1))) as ex: list(ex.map(one, range(60)))
    open(f"{d}/list.txt", "w").write("".join(f"file '{d}/s{k:03d}.mkv'\n" for k in range(60))); run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{d}/list.txt", "-i", AU+"/stereo.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", "600", f"{OUT}/{f}_web.mp4"); print(f"{os.path.getsize(f'{OUT}/{f}_web.mp4')/2**20:.0f} MiB")
def sound():
    """The mixes as 24-bit files, stereo as WAV and 5.1 as FLAC, with their speaker order written into the header."""
    for a, b, l in (("stereo", "first-light_stereo", "stereo"), ("surround51", "first-light_5.1", "5.1"), ("music_effects_stereo", "first-light_no-narration_stereo", "stereo"), ("music_effects_51", "first-light_no-narration_5.1", "5.1")): run("ffmpeg", "-v", "error", "-y", "-channel_layout", l, "-i", f"{AU}/{a}.wav", "-t", "600", *(["-c:a", "pcm_s24le"] if l == "stereo" else ["-c:a", "flac", "-sample_fmt", "s32", "-bits_per_raw_sample", "24"]), "-map_metadata", "-1", f"{FIN}/{b}.{'wav' if l == 'stereo' else 'flac'}")
def main():
    if sys.argv[1] == "sound": os.makedirs(FIN, exist_ok=True); return sound()
    f = sys.argv[1]; what = sys.argv[2:] or ["master", "light"]; os.makedirs(FIN, exist_ok=True); v = f"{OUT}/{f}_silent.mkv"
    if "master" in what: mux(["-i", v], f"{FIN}/{NAME[f]}.mp4", ["-c:v", "copy", "-tag:v", "hvc1"])
    if "parts" in what: parts(f)
    if "web" in what: web(f)
    if "pieces" in what or "light" in what: pieces(f, wait="pieces" in what)
    if "light" in what:
        d = f"{OUT}/{f}_light"; open(f"{d}/list.txt", "w").write("".join(f"file '{d}/s{k:03d}.mkv'\n" for k in range(60))); run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{d}/list.txt", "-c", "copy", f"{OUT}/{f}_light.mkv"); mux(["-i", f"{OUT}/{f}_light.mkv"], f"{FIN}/{LIGHT[f][0]}.mp4", ["-c:v", "copy"], surround=False); os.remove(f"{OUT}/{f}_light.mkv")
if __name__ == "__main__": main()
