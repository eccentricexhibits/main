"""English subtitles from the finished narration: every caption is timed by the spoken words (transcribed again from the final clips), so it appears as it is said."""
import sys, os, json, re, difflib
from script import LINES, spoken
from dsp import WORK
from sound import ARCHIVE
NORM = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
# the historical recordings: (film second from, to, who, what)
HISTORY = [("sts31_launch.wav", 15.2, 19.4, "LAUNCH CONTROL", "T-minus 10, go for main engine start. We are go for main engine start."), ("sts31_launch.wav", 19.5, 24.9, "", "T-minus 6, 5, 4, 3, 2, 1"), ("sts31_launch.wav", 25.0, 31.6, "", "and liftoff of the Space Shuttle Discovery with the Hubble Space Telescope, our window on the universe."),
           ("sts31_release.wav", 11.9, 16.3, "MISSION CONTROL", "...we have a go for release.\nHOUSTON: Discovery, go for Hubble release."), ("sts31_release.wav", 17.2, 20.8, "DISCOVERY", "Okay, we have a go for release, and we're going to be a minute late."), ("firstlight.wav", 98.6, 104.5, "", "[astronomers cheering, December 1993]"),
           ("webb_launch.wav", 54.8, 58.9, "ARIANE COMMENTARY", "Décollage, liftoff, from a tropical rainforest to the edge of time itself."), ("webb_launch.wav", 59.3, 62.9, "", "James Webb begins a voyage back to the birth of the universe."), ("webb_launch.wav", 246.3, 250.9, "ARIANE COMMENTARY", "This will be humanity's last view of the James Webb Space Telescope"), ("webb_launch.wav", 250.9, 255.3, "", "as it moves to its workplace, about a million miles away from Earth.")]
def times(txt, words):
    """A start and end for every word of the script, from the transcript's word times."""
    W = txt.split(); A = []                      # spoken form can hold several words for one written word ('1946')
    for i, w in enumerate(W): A += [(NORM(x), i) for x in spoken(w).replace("-", " ").split() if NORM(x)]
    B = [(NORM(x), a, b) for w, a, b, *_ in words for x in w.replace("-", " ").split() if NORM(x)]; T = [None]*len(W)
    for o, p, q, r, s in difflib.SequenceMatcher(None, [a[0] for a in A], [b[0] for b in B], autojunk=False).get_opcodes():
        if q > p and s > r:
            for k in range(p, q): j = r+min(int((k-p)*(s-r)/(q-p)), s-r-1); i = A[k][1]; T[i] = (B[j][1], B[j][2]) if T[i] is None else (T[i][0], B[j][2])
    known = [i for i, t in enumerate(T) if t]
    for i, t in enumerate(T):
        if t is None: lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None); a = T[lo][1] if lo is not None else words[0][1]; b = T[hi][0] if hi is not None else words[-1][2]; T[i] = (a, max(a, b))
    return W, T
def chunks(W, T, most=84, longest=6.8):
    o, i = [], 0
    while i < len(W):
        n, best, j = 0, None, i
        while j < len(W):
            n += len(W[j])+1
            if n > most+1 or (T[j][1]-T[i][0] > longest and j > i+3): break
            if W[j][-1] in ".?!": best = j; 
            elif W[j][-1] in ",:;" and n > 34 and not (best is not None and W[best][-1] in ".?!"): best = j
            j += 1
            if best is not None and W[best][-1] in ".?!" and n > 38: break
        e = len(W)-1 if j >= len(W) and (best is None or best == len(W)-1 or len(" ".join(W[i:])) <= most and W[best][-1] not in ".?!") else (best if best is not None else j-1); o.append((i, e)); i = e+1
    for k in range(len(o)-1):                    # never leave a word or two alone in a caption: share the words out again, breaking before a small word
        (a, b), (c, d) = o[k], o[k+1]
        if d-c < 2 and W[b][-1] not in ".?!": m = min(range(a+3, d-1), key=lambda j: abs(len(" ".join(W[a:j]))-len(" ".join(W[a:d+1]))*.55)-(9 if W[j].lower() in ("on", "of", "in", "to", "and", "with", "for", "from", "by") else 0)); o[k], o[k+1] = (a, m-1), (m, d)
    return [(T[i][0], T[e][1], " ".join(W[i:e+1])) for i, e in o]
def two(s, w=42):
    if len(s) <= w or "\n" in s: return s
    k = min((abs(len(s)/2-m.start())+(0 if s[m.start()-1] in ",.:;" else 4), m.start()) for m in re.finditer(" ", s))[1]; return s[:k]+"\n"+s[k+1:]
def stamp(t): ms = int(round(t*1000)); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"
def build():
    cues = json.load(open(WORK+"/cues.json")); C = []
    now = {i: t for i, _, t in LINES}
    for i, a, b, txt in cues:
        txt = now.get(i, txt)
        w = [x for s in json.load(open(f"{WORK}/nar/{i}.asr.json")) for x in s["words"]]; W, T = times(txt, w); C += [[a+x, a+y+.25, s] for x, y, s in chunks(W, T)]
    for f, a, b, who, s in HISTORY:
        for g, p, q, t, *_ in ARCHIVE:
            if g == f and p-.6 <= a < q: C.append([t+a-p, t+b-p+.2, (who+": " if who else "")+s]); break
    C.sort(); 
    for x, y in zip(C, C[1:]): x[1] = max(x[1], min(x[0]+1.4, y[0]-.05)); x[1] = min(x[1], y[0]-.05)
    return C
def main():
    C = build(); p = sys.argv[1]; open(p, "w", encoding="utf-8").write("\n".join(f"{i+1}\n{stamp(a)} --> {stamp(b)}\n{two(s)}\n" for i, (a, b, s) in enumerate(C))); r = max(len(s)/max(b-a, .1) for a, b, s in C); print(len(C), "captions; fastest", round(r, 1), "characters a second; shortest", round(min(b-a for a, b, _ in C), 2), "s"); [print(f"{a:7.2f}-{b:7.2f} {s}") for a, b, s in C] if "-v" in sys.argv else None
if __name__ == "__main__": main()
