"""Build the web page of the film: template.html + the show notes, the subtitles, stills and whatever films have been cut up with split.py.
  page.py stills | stills_imax | stills_dome | build        reads $FL_OUT, writes $FL_SITE (default work/web/site/); links.json beside that folder may name the pages of the other versions"""
import sys, os, re, json, html, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE+"/..", HERE+"/../engine"]
import deliver
OUT = deliver.OUT; SITE = os.path.normpath(os.environ.get("FL_SITE", os.path.join(OUT, "..", "web", "site")))
STILLS = [14, 62, 117, 163, 186, 240, 302, 326, 350, 383, 434, 480, 505, 512.6, 533, 547.4, 590]             # one for every chapter
SAME = 482.                                                                                               # one moment on three screens
VOICES = {"24 April 1990": 100., "25 April 1990": 131., "December 1993": 193., "25 December 2021": 343.8}
SHAPE = {"wide": (16, 9), "imax": (4096, 2864), "dome": (1, 1)}
ABOUT = {  # title, introduction, search text, poster
    "wide": ("First Light", "A ten-minute film about the Hubble and James Webb space telescopes, made for planetariums, IMAX and 16:9 screens", "A ten-minute film about the Hubble and James Webb space telescopes, to watch in the browser. Play it, jump between chapters, turn on subtitles and read where every picture and fact comes from. A dark cinema page with stills from the film. Also: space documentary, 16:9 version.", "Sunrise over the night side of the Earth, seen from orbit, with the film's title"),
    "imax": ("First Light, IMAX version", "The IMAX version of the ten-minute film about the Hubble and James Webb space telescopes, framed for a screen 1.43 times as wide as it is high", "The IMAX version of First Light, a ten-minute film about the Hubble and James Webb space telescopes, to watch in the browser. Play it, jump between chapters, turn on subtitles and read where every picture and fact comes from. Also: large-format space documentary, 1.43 to 1.", "Sunrise over the night side of the Earth, seen from orbit, with the film's title"),
    "dome": ("First Light, planetarium version", "The planetarium version of the ten-minute film about the Hubble and James Webb space telescopes. Drag the picture to look around the dome", "The planetarium version of First Light, a ten-minute film about the Hubble and James Webb space telescopes. Watch it as if you sat under the dome: drag the picture to look around. Chapters, subtitles, and where every picture and fact comes from. Also: fulldome, 180 degrees, 360 viewer.", "The film's title over the night side of the Earth at sunrise, seen from a seat under the dome")}
def sec(s): m, q = s.split(":"); return int(m)*60+int(q)
def mmss(t): t = round(t); return f"{t//60}:{t%60:02d}"
def seat(t, W, H, out, yaw=0., pitch=.66, zoom=.88, q=88):
    """The planetarium version as it looks from a seat (the same view the page opens with)."""
    import numpy as np, cv2
    k = int(t//10); r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t-10*k:.3f}", "-i", f"{OUT}/dome/s{k:03d}.mkv", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout; n = int((len(r)/3)**.5); im = np.frombuffer(r, np.uint8).reshape(n, n, 3)
    while n > 1.6*W/zoom: im = cv2.resize(im, (n//2, n//2), interpolation=cv2.INTER_AREA); n //= 2
    m = min(H, W*.8); x, y = np.meshgrid((2*np.arange(W)+1-W)/m*zoom, (H-1-2*np.arange(H))/m*zoom); l = np.sqrt(x*x+y*y+1); x, y, z = x/l, y/l, 1/l; c, s = np.cos(pitch), np.sin(pitch); y, z = y*c+z*s, z*c-y*s; c, s = np.cos(yaw), np.sin(yaw); x, z = x*c+z*s, z*c-x*s
    e = np.arcsin(np.clip(y, -1, 1)); h = np.hypot(x, z)+1e-9; ra = .4985*(np.pi/2-np.maximum(e, 0))/(np.pi/2)*n; v = cv2.remap(im, (n/2+ra*x/h-.5).astype("f4"), (n/2+ra*z/h-.5).astype("f4"), cv2.INTER_CUBIC); v[e < 0] = v[e < 0]//12; cv2.imwrite(out, v, [1, q, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
def grab(fmt, t, w, out, q=3):
    k = int(t//10); a, b = SHAPE[fmt]; subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t-10*k:.3f}", "-i", f"{OUT}/{fmt}/s{k:03d}.mkv", "-frames:v", "1", "-vf", f"scale={w}:{round(w*b/a/2)*2}:flags=lanczos,format=yuvj420p", "-q:v", str(q), "-map_metadata", "-1", out], check=True)
def stills(f="wide"):
    """Poster, chapter pictures and the comparison of the three screens. The page of the planetarium version (stills_dome) shows views from a seat."""
    os.makedirs(SITE+"/img", exist_ok=True); have = lambda g, t: os.path.exists(f"{OUT}/{g}/s{int(t//10):03d}.mkv")
    if f == "dome": seat(87.6, 1920, 1200, SITE+"/img/poster.jpg")
    else: grab(f, 87., 1920, SITE+"/img/poster.jpg")
    for i, t in enumerate(STILLS):
        if f == "dome" and have(f, t): seat(t, 480, 270, f"{SITE}/img/c{i:02d}.jpg", q=84)
        elif have("wide", t): grab("wide", t, 480, f"{SITE}/img/c{i:02d}.jpg", 4)
    for g, w in (("wide", 1000), ("imax", 860), ("dome", 760)):
        if have(g, SAME): grab(g, SAME, w, f"{SITE}/img/same_{g}.jpg")
def stills_imax(): stills("imax")
def stills_dome(): stills("dome")
def md(s):
    s = html.escape(s, quote=False); s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s); s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s); return re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
def section(notes, title): m = re.search(r"^## "+re.escape(title)+r"\n(.*?)(?=^## |\Z)", notes, re.S | re.M); assert m, title; return m[1]
def rows(text): r = [[c.strip() for c in re.split(r"(?<!\\)\|", l.strip().strip("|"))] for l in text.splitlines() if l.startswith("|")]; return r[2:]
def points(text): return [l[2:].strip() for l in text.splitlines() if l.startswith("- ")]
def cues(srt):
    s = lambda t: (lambda h, m, x: int(h)*3600+int(m)*60+float(x.replace(",", ".")))(*t.split(":")); r = []
    for b in re.split(r"\n\s*\n", open(srt, encoding="utf-8-sig").read().strip()): l = b.splitlines(); a, z = l[1].split(" --> "); r.append([round(s(a), 3), round(s(z), 3), "\n".join(l[2:])])
    return r
def build():
    notes = open(HERE+"/../SHOW-NOTES.md").read(); page = open(HERE+"/template.html").read(); at = lambda t, what: f'<button class="at" data-t="{t:g}" aria-label="Play from {mmss(t)}: {html.escape(what)}">{mmss(t)}</button>'; films = {}
    for f in ("wide", "imax", "dome"):
        p = f"{SITE}/{f}/index.json"
        if os.path.exists(p): films[f] = dict(json.load(open(p)), folder=f+"/")
    ch = deliver.CHAPTERS; assert len(ch) == len(STILLS); put = {}; put["TITLE"], put["LINE"], put["SEARCH"], put["POSTER"] = (html.escape(x) for x in ABOUT[next(iter(films))])
    put["CHAPTERS"] = "".join(f'<button data-t="{t:g}"><img src="img/c{i:02d}.jpg" alt="" width="480" height="270" loading="lazy"><span>{html.escape(n)}<small>{mmss(t)}</small></span></button>' for i, (t, n) in enumerate(ch))
    put["MUSIC"] = "".join(f"<li>{at(sec(m[2]), m[1])}<span><b>{html.escape(m[1])}</b><br>{md(m[3])}</span></li>" for m in (re.match(r"\*\*(.+?) \((\d+:\d\d)\)\.\*\* (.*)", p) for p in points(section(notes, "The music"))))
    v = []
    for p in points(section(notes, "The voices from the archive")): m = re.match(r"\*\*(.+?)\.\*\* (.*)", p); t = next(x for k, x in VOICES.items() if m[1].startswith(k)); v.append(f"<li>{at(t, m[1])}<span><b>{html.escape(m[1])}</b><br>{md(m[2])}</span></li>")
    put["VOICES"] = "".join(v)
    put["REAL"] = "".join(f"<tr><td>{at(sec(r[0]), r[1])}</td>"+"".join(f"<td>{md(c)}</td>" for c in r[1:4])+"</tr>" for r in rows(section(notes, "What is real, and what is artwork")))
    put["FACTS"] = "".join(f"<li><span>{md(a)}</span><span>{md(b)}</span></li>" for a, b in rows(section(notes, "Facts and where they come from")))
    c = section(notes, "Credits and licences"); put["CREDITS"] = "".join(f"<li>{md(p)}</li>" for p in points(c)); put["CREDITLINE"] = md([l for l in c.splitlines() if l.startswith("NASA, ESA and the other")][0])
    same = {f: f"{SITE}/img/same_{f}.jpg" for f in SHAPE}; text = dict(wide=("16:9", "For televisions, cinemas and the web. 3840 × 2160."), imax=("IMAX", "A taller window, 1.43 to 1. The nebula rises to fill it. 4096 × 2864."), dome=("Planetarium", "The whole sky over the audience, as a round picture. The front of the theatre is at the bottom. 4096 × 4096."))
    if all(os.path.exists(p) for p in same.values()): put["SCREENS"] = '<section><div class="wrap"><h2>One moment, three screens</h2><p>The film was rendered three times, not cropped. Each version places its cameras, subjects and captions for its own screen.</p><div class="three">'+"".join(f'<figure><img src="img/same_{f}.jpg" alt="The Cosmic Cliffs as framed for {a}" loading="lazy"><figcaption><b>{a}</b>{b}</figcaption></figure>' for f, (a, b) in text.items())+"</div></div></section>"
    else: put["SCREENS"] = ""
    for k, x in put.items(): assert "%"+k+"%" in page, k; page = page.replace("%"+k+"%", x)
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"); links = SITE+"/../links.json"; links = json.load(open(links)) if os.path.exists(links) else {}; page = page.replace("%FIRST%", next(iter(films))).replace("/*FILMS*/{}", js(films)).replace("/*LINKS*/{}", js({k: v for k, v in links.items() if k not in films})).replace("/*CUES*/[]", js(cues(OUT+"/first-light_en.srt"))).replace("/*STARTS*/[]", js([t for t, _ in ch])); assert not re.search(r"%[A-Z]+%", page)
    open(SITE+"/index.html", "w").write(page); print("page", len(page)//1024, "KB; films:", {f: f"{sum(x['size'])/1e6:.0f} MB in {len(x['size'])} pieces" for f, x in films.items()})
if __name__ == "__main__":
    for k in sys.argv[1:]: globals()[k]()
