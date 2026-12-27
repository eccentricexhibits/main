"""Put a finished render together: picture + stereo and 5.1 sound + subtitles + chapters, and a light H.264 copy that plays anywhere.
  deliver.py <wide|imax|dome> [pieces] [master] [light] | deliver.py sound        pieces: makes the light copy of every 10-second piece as soon as it is rendered
      reads $FL_OUT/<fmt>_silent.mkv and $FL_OUT/audio/, writes $FL_OUT/final/"""
import sys, os, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE+"/engine")
import fl
OUT = os.environ.get("FL_OUT", fl.SCR+"/out"); FIN = OUT+"/final"; AU = OUT+"/audio"
NAME = {"wide": "first-light_16x9_2160p24", "imax": "first-light_imax_143_24", "dome": "first-light_fulldome_4k30"}; LIGHT = {"wide": ("first-light_16x9_1080p24", "1920:1080", 17), "imax": ("first-light_imax_143_2k24", "2048:1432", 18), "dome": ("first-light_fulldome_2k30", "2048:2048", 18)}
CHAPTERS = [(0, "Looking into the past"), (49.6, "Above the air"), (99.6, "Discovery"), (159.2, "The flaw"), (179, "The repair"), (205.6, "What Hubble saw"), (276.8, "The deep field"), (316, "Stretched light"), (340.6, "Webb leaves Earth"), (364.8, "The unfolding"), (419.8, "Webb's first light"), (464.2, "Cosmic Cliffs"), (488.6, "Other worlds"), (508.6, "The most distant galaxy"), (524.6, "Today"), (541, "Where gold comes from"), (566.2, "Credits")]
def run(*a): print(" ".join(a)[:300], flush=True); subprocess.run(a, check=True)
def meta():
    p = OUT+"/chapters.txt"; c = CHAPTERS+[(600, "")]; open(p, "w").write(";FFMETADATA1\ntitle=First Light: the story of Hubble and Webb\ndate=2026\ncomment=Picture and data credits are at the end of the film and in the show notes.\n"+"".join(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(a*1000)}\nEND={int(b*1000)}\ntitle={t}\n" for (a, t), (b, _) in zip(c, c[1:]))); return p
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
def mux(video, out, vopts):
    run("ffmpeg", "-v", "error", "-stats_period", "60", "-y", "-i", video, "-i", AU+"/stereo.wav", "-i", AU+"/surround51.wav", "-i", OUT+"/first-light_en.srt", "-i", meta(), "-map", "0:v", "-map", "1:a", "-map", "2:a", "-map", "3:s", "-map_metadata", "4", "-map_chapters", "4", *vopts, "-c:a", "aac", "-b:a:0", "320k", "-b:a:1", "640k", "-filter:a:1", "aformat=channel_layouts=5.1", "-c:s", "mov_text", "-metadata:s:a:0", "language=eng", "-metadata:s:a:0", "title=Stereo", "-metadata:s:a:1", "language=eng", "-metadata:s:a:1", "title=5.1 surround", "-metadata:s:s:0", "language=eng", "-disposition:a:0", "default", "-disposition:a:1", "0", "-disposition:s:0", "0", "-t", "600", "-movflags", "+faststart", out); subtitles_off(out)
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", out], capture_output=True, text=True).stdout); print(os.path.basename(out), f"{os.path.getsize(out)/1e6:.0f} MB, {float(j['format']['duration']):.2f} s", "|", "; ".join(f"{s['codec_name']} {s.get('width', '')}{'x' if 'width' in s else ''}{s.get('height', s.get('channels', ''))} {s.get('nb_frames', '')}" for s in j["streams"]), flush=True)
def pieces(f, wait=False):
    """The light copy, ten seconds at a time, next to a running render if need be."""
    import time
    _, s, q = LIGHT[f]; d = f"{OUT}/{f}_light"; os.makedirs(d, exist_ok=True); todo = [k for k in range(60) if not os.path.exists(f"{d}/s{k:03d}.mkv")]
    while todo:
        have = [k for k in todo if os.path.exists(f"{OUT}/{f}/s{k:03d}.mkv")]
        if not have: assert wait, ("not rendered yet", todo); time.sleep(5); continue
        k = have[0]; o = f"{d}/s{k:03d}.mkv"; todo.remove(k); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{OUT}/{f}/s{k:03d}.mkv", "-vf", f"scale={s}:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p", "-c:v", "libx264", "-threads", os.environ.get("FL_THREADS", "0"), "-preset", "medium", "-crf", str(q), "-profile:v", "high", "-maxrate", "40M", "-bufsize", "40M", "-g", "48", "-x264-params", "aq-mode=3:aq-strength=0.9:deblock=-1,-1", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-f", "matroska", o+".part"], check=True); os.replace(o+".part", o); print(time.strftime("%H:%M:%S"), f, k, f"{os.path.getsize(o)/1e6:.1f} MB", flush=True)
def sound():
    """The mixes as WAV files with their speaker order written into the header."""
    for a, b, l in (("stereo", "first-light_stereo", "stereo"), ("surround51", "first-light_5.1", "5.1"), ("music_effects_stereo", "first-light_no-narration_stereo", "stereo"), ("music_effects_51", "first-light_no-narration_5.1", "5.1")): run("ffmpeg", "-v", "error", "-y", "-channel_layout", l, "-i", f"{AU}/{a}.wav", "-t", "600", "-c:a", "pcm_s24le", "-map_metadata", "-1", f"{FIN}/{b}.wav")
def main():
    if sys.argv[1] == "sound": os.makedirs(FIN, exist_ok=True); return sound()
    f = sys.argv[1]; what = sys.argv[2:] or ["master", "light"]; os.makedirs(FIN, exist_ok=True); v = f"{OUT}/{f}_silent.mkv"
    if "master" in what: mux(v, f"{FIN}/{NAME[f]}.mp4", ["-c:v", "copy", "-tag:v", "hvc1"])
    if "pieces" in what or "light" in what: pieces(f, wait="pieces" in what)
    if "light" in what:
        d = f"{OUT}/{f}_light"; open(f"{d}/list.txt", "w").write("".join(f"file '{d}/s{k:03d}.mkv'\n" for k in range(60))); run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{d}/list.txt", "-c", "copy", f"{OUT}/{f}_light.mkv"); mux(f"{OUT}/{f}_light.mkv", f"{FIN}/{LIGHT[f][0]}.mp4", ["-c:v", "copy"]); os.remove(f"{OUT}/{f}_light.mkv")
if __name__ == "__main__": main()
