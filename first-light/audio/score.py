"""FIRST LIGHT: the score. An original composition for an analogue-style synthesizer and a sampled orchestra, written straight onto the picture's clock.

Every cue starts on a cut, and its bars are stretched so that downbeats land on what happens on screen: sunrise at 84.4 s, ignition at 110.2,
the star snapping into focus at 195.4, the gold mirror at 399.6, the collision of two dead stars at 545.7.
One theme runs through the film. Its first four notes (1-4-3-5) are the bells over the observatory; it is stated at the title, sung quietly when Hubble is
let go, blurred when the mirror turns out to be wrong, unfolds a bar at a time across the deep field, reaches its height at the gold mirror, and is heard whole at the end.
Some of the notes are data: see deepfield(), stretch(), wasp() and forge()."""
import sys, math, itertools, numpy as np
from collections import defaultdict
from dsp import *
rs = np.random.RandomState(1990); jit = lambda a=.012: float(rs.randn()*a)
ORDER = {"": (0, 4, 7), "m": (0, 3, 7), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "add9": (0, 4, 7, 2), "madd9": (0, 3, 7, 2), "maj9": (0, 4, 7, 11, 2), "m9": (0, 3, 7, 10, 2), "sus4": (0, 5, 7), "sus2": (0, 2, 7), "5": (0, 7),
         "7sus4": (0, 5, 7, 10), "9sus4": (0, 5, 7, 10, 2), "7": (0, 4, 7, 10), "maj7#11": (0, 4, 7, 11, 6), "6/9": (0, 4, 7, 9, 2), "m7b5": (0, 3, 6, 10), "mb6": (0, 3, 7, 8), "m11": (0, 3, 10, 5)}
def chord(sym):
    """'F#m7/C#' -> (bass pitch class, chord pitch classes with the root first)."""
    b = None
    if "/" in sym and sym[-1] != "9": sym, b = sym.split("/")
    i = 2 if len(sym) > 1 and sym[1] in "#b" else 1; r = midi(sym[:i]+"4") % 12; return (midi(b+"4") % 12 if b else r), [(r+k) % 12 for k in ORDER[sym[i:]]]
def voicing(pcs, lo, hi, n, prev=None, top=None):
    """The n-note voicing between lo and hi that moves least from the one before, covers the chord, and avoids muddy low seconds and parallel fifths."""
    lo, hi = midi(lo), midi(hi); c = [p for p in range(lo, hi+1) if p % 12 in pcs]; best, bc = None, 1e9; mid = (lo+hi)/2; must = pcs[:min(n, len(pcs))] if len(pcs) > 3 else pcs
    for v in itertools.combinations(c, n):
        g = [b-a for a, b in zip(v, v[1:])]; k = 7*len(set(must)-{x % 12 for x in v})+sum(max(0, x-9)*1.5 for x in g)+sum((3 if a > 60 else 9) for a, x in zip(v, g) if x < 3)
        if prev and len(prev) == n: k += sum(abs(a-b) for a, b in zip(v, prev)); k += sum(5 for (a, b), (d, e) in zip(itertools.combinations(prev, 2), itertools.combinations(v, 2)) if (b-a) % 12 in (0, 7) and (e-d) % 12 == (b-a) % 12 and a != d)
        else: k += abs(sum(v)/n-mid)*n*.6
        if top is not None: k += 4*abs(v[-1]-midi(top))
        if k < bc: best, bc = v, k
    return list(best)
def mel(s, tr=0):
    """'D4:2 G4:1 | -:1' -> [(midi or None, beats)]."""
    return [(None if a == "-" else midi(a)+tr, float(b)) for a, b in (x.split(":") for x in s.replace("|", " ").split())]
# ================================================================ instruments
SYN = defaultdict(list); BELLS = defaultdict(list); PARTS = {}; CUR = {}; PREV = {}; RATE = 20
DEF = dict(vl1=(21, 49, 1.), vl2=(26, 49, .95), va=(31, 49, 1.), vc=(41, 49, 1.05), cb=(51, 49, 1.1), vf=(21, 48, 1.), cf=(41, 48, 1.05), trem=(21, 44, .8), solo=(17, 40, .9), cello=(17, 42, 1.), horn=(17, 60, 1.), tpt=(17, 56, .7), tbn=(17, 57, .9), tuba=(17, 58, .9),
           flute=(17, 73, .9), oboe=(17, 68, .7), cor=(17, 69, .8), clar=(17, 71, .9), aah=(17, 52, 1.), ooh=(17, 53, 1.), pizz=(0, 45, 1.), harp=(0, 46, 1.), cel=(0, 8, .9), piano=(8, 0, .9), timp=(0, 47, 1.2), glock=(0, 9, .5), kit=(128, 48, 1.), tub=(0, 14, .6))
def part(k):
    if k not in PARTS: b, p, g = DEF[k]; PARTS[k] = Part(k, b, p, g, expr=b in (17, 21, 26, 31, 41, 51)); CUR[k] = np.zeros(int(DUR*RATE)+2)
    return PARTS[k]
def level(k, pts):
    """Loudness curve of a sustained part: (time, 0..1) points, eased; overlapping curves take the louder."""
    part(k); t = np.arange(len(CUR[k]))/RATE; a, b = pts[0][0], pts[-1][0]; m = (t >= a) & (t <= b); x = t[m]; T = np.array([p[0] for p in pts]); V = np.array([p[1] for p in pts]); i = np.clip(np.searchsorted(T, x, "right")-1, 0, len(T)-2); q = np.clip((x-T[i])/np.maximum(T[i+1]-T[i], 1e-6), 0, 1); q = q*q*(3-2*q); CUR[k][m] = np.maximum(CUR[k][m], V[i]+(V[i+1]-V[i])*q)
def hold(k, t0, t1, notes, l0, l1=None, l2=None, vel=84):
    """Sustained notes with a swell l0 -> l1 (middle) -> l2."""
    l1 = l0 if l1 is None else l1; l2 = l1 if l2 is None else l2; p = part(k)
    for n in notes: p.note(t0+abs(jit(.02)), t1-t0+.18, n, vel+rs.randint(-5, 6))
    level(k, [(t0-.05, l0), ((t0+t1)/2, l1), (t1+.12, l2)])
def line(k, t0, spb, s, lev=.6, tr=0, legato=.06, vel=88, arc=.22, pitch=None):
    """A melody on a sustained instrument: louder as it climbs, each long note breathing in and out."""
    N = mel(s, tr) if isinstance(s, str) else s; P = [n for n, _ in N if n is not None]; a, b = min(P), max(P); p = part(k); t = t0
    for n, d in N:
        T = d*spb
        if n is not None:
            q = jit(.014); L = lev*(1-arc+arc*(n-a)/max(b-a, 1)); p.note(t+q, T+legato, n, vel+rs.randint(-6, 7)); level(k, [(t+q-.02, L*.84), (t+T*(.42 if T > .8 else .3), L*1.06), (t+T, L*(.74 if T > 1.6 else .9)), (t+T+legato, L*.6)])
        t += T
    return t
def hits(k, seq, ch=0):
    """Struck or plucked notes: (time, note, velocity[, length])."""
    p = part(k)
    for q in seq: p.note(q[0]+jit(.007), q[3] if len(q) > 3 else 2.5, q[1], float(np.clip(q[2]*(1+jit(.05)), 6, 124)), ch)
def strings(t0, t1, sym, l0, l1=None, l2=None, hi="E5", low=True, top=None, bassoct=0):
    """Full string section on one chord, every voice led from the chord before."""
    b, pcs = chord(sym); v = voicing(pcs, "C3", hi, 5, PREV.get("str"), top); PREV["str"] = v
    hold("vl1", t0, t1, v[4:], l0, l1, l2); hold("vl2", t0, t1, v[3:4]+v[2:3], l0*.92, None if l1 is None else l1*.92, None if l2 is None else l2*.92); hold("va", t0, t1, v[1:2]+v[:1], l0*.92, None if l1 is None else l1*.92, None if l2 is None else l2*.92)
    if low: c = 36+b+12*bassoct; c -= 12 if c > 47 else 0; hold("vc", t0, t1, [c if c >= 36 else c+12, (c if c >= 36 else c+12)+(7 if (b+7) % 12 in pcs else 0 if False else 12)][:2], l0*.9, None if l1 is None else l1*.9, None if l2 is None else l2*.9); hold("cb", t0, t1, [c-12 if c-12 >= 28 else c], l0*.9, None if l1 is None else l1*.9, None if l2 is None else l2*.9)
def choir(t0, t1, sym, l0, l1=None, l2=None, lo="B3", hi="F#5", k="aah", n=4, top=None):
    v = voicing(chord(sym)[1], lo, hi, n, PREV.get(k), top); PREV[k] = v; hold(k, t0, t1, v, l0, l1, l2)
# ---- synthesizer voices
WARM = dict(saw=1, uni=3, det=10, width=.8, drift=4, a=1.7, d=3, s=.85, r=2.6, hp=70, lp=520, res=.10, env=.9, fa=2.2, fd=4, fs=.6, fr=2.2, track=.45, bright=1.3)
GLASS = dict(saw=.25, sine=.55, pulse=.12, pwmd=.2, uni=2, det=5, width=.9, drift=3, a=2.4, d=3, s=.9, r=3.4, hp=240, lp=2400, res=.05, env=.4, fa=3, track=.3, bright=1.)
BRASS = dict(saw=1, pulse=.35, pw=.42, pwmd=.06, pwmr=.5, uni=2, det=7, width=.35, drift=3, a=.16, d=1.6, s=.78, r=1.5, hp=85, lp=430, res=.13, env=2.3, fa=.34, fd=1.9, fs=.55, fr=1.1, track=.5, bright=1.7, vib=9, vibr=4.7, vibd=.8)
PLUCK = dict(saw=.8, pulse=.5, pw=.3, uni=2, det=6, width=.5, drift=2, a=.004, d=.30, s=.0, r=.30, hp=150, lp=500, res=.22, env=2.4, fa=.003, fd=.16, fs=0, fr=.2, track=.5, bright=1.4)
BASS = dict(saw=.55, sine=.8, sub=.35, uni=2, det=5, width=.2, drift=2, a=1.6, d=3, s=.9, r=3, hp=24, lp=170, res=.08, env=.7, fa=2.5, track=.3, bright=1.)
def pad(t0, t1, sym, lev, lo="B2", hi="E5", n=5, patch=WARM, key="pad", top=None, **kw):
    v = voicing(chord(sym)[1], lo, hi, n, PREV.get(key), top); PREV[key] = v
    for i, p in enumerate(v): q = dict(patch); q.update(n=p, t=t0+abs(jit(.05)), dur=max(t1-t0, .1), vel=lev, gain=.105, pan=.75*(2*i/max(n-1, 1)-1)*(-1)**i*.6); q.update(kw); SYN[key].append(q)
def lead(t0, spb, s, lev=.75, tr=0, key="lead", glide=.10, patch=BRASS, octave=0, **kw):
    """The big slow synthesizer brass: notes slide into each other, brighten as they are leant on, and vibrate only once they have settled."""
    t, last = t0, None
    for n, d in (mel(s, tr) if isinstance(s, str) else s):
        T = d*spb
        if n is not None:
            q = dict(patch); q.update(n=n+12*octave, t=t+jit(.012), dur=max(T-.03, .05), vel=lev*(1+jit(.03)), gain=.15, swell=.55 if T > 1.2 else .15, swellp=.55)
            if last is not None and glide and abs(n-last) > 1: q.update(f0=hz(last+12*octave), glide=glide*(1+abs(n-last)/7))
            q.update(kw); SYN[key].append(q); last = n
        t += T
    return t
def bass(t0, t1, n, lev=.6, **kw): q = dict(BASS); q.update(n=n, t=t0, dur=t1-t0, vel=lev, gain=.20); q.update(kw); SYN["bass"].append(q)
def arp(t0, t1, seq, step, l0, l1, f0=450, f1=1400, key="arp", patch=PLUCK, acc=4, **kw):
    """Pulsing broken chords whose filter opens or closes on the way."""
    N = int(round((t1-t0)/step))
    for i in range(N): x = i/max(N-1, 1); q = dict(patch); q.update(n=seq[i % len(seq)], t=t0+i*step+jit(.003), dur=step*.8, vel=(l0+(l1-l0)*x)*(1.14 if i % acc == 0 else .92+.06*rs.rand()), gain=.13, lp=f0*(f1/f0)**x, pan=.55*math.sin(i*.9)); q.update(kw); SYN[key].append(q)
def bell(t, n, vel=.35, pan=0., key="bell", **kw): q = dict(t=t, n=n, vel=vel, pan=pan, dec=2.2, idx=1.2, ratio=3.5, hard=.05); q.update(kw); BELLS[key].append(q)
def sparkle(t0, t1, sym, count, lev, lo="E6", hi="E8", shape=lambda x: 1.):
    """Star dust: tiny bells scattered over the chord, high up and all round."""
    pcs = chord(sym)[1]; c = [p for p in range(midi(lo), midi(hi)+1) if p % 12 in pcs]
    for x in np.sort(rs.rand(count)): bell(t0+(t1-t0)*x, int(c[rs.randint(len(c))]), lev*(.35+.65*rs.rand()**2)*shape(x), rs.uniform(-1, 1), key="dust", dec=1.1+1.2*rs.rand(), idx=.7, hard=.02)
ROOTS = lambda sym, o=1: 12*(o+1)+chord(sym)[0]
def harp(t0, bar, syms, per=8, lev=46, lo="D3", hi="D6", pat=(0, 2, 4, 6, 7, 5, 3, 1), k="harp"):
    for b, sy in enumerate(syms):
        pcs = chord(sy)[1]; c = [p for p in range(midi(lo), midi(hi)+1) if p % 12 in pcs]; c = c[:max(pat)+1] if len(c) > max(pat) else c; hits(k, [(t0+b*bar+i*bar/per, c[pat[i % len(pat)] % len(c)], lev*(1.12 if i == 0 else .9)) for i in range(per)])
def roll(t0, t1, n, v0, v1):
    t = t0
    while t < t1: x = (t-t0)/(t1-t0); hits("timp", [(t, n, v0+(v1-v0)*x*x, 1.2)]); t += .078*(1+jit(.08))
# ================================================================ the theme, and its harmony in D
A = "D4:2 G4:1 F#4:1 | A4:3 E5:1 | D5:2 B4:2 | A4:4 | F#4:2 B4:1 A4:1 | D5:3 F#5:1 | E5:2 D5:1 B4:1 | D5:4"
A_DESC = "A5:3 F#5:1 | C#6:3 B5:1 | B5:2 D6:2 | D6:2 C#6:2 | D6:3 C#6:1 | B5:2 A5:2 | G5:2 E5:2 | F#5:4"
A_CEL = "D3:2 E3:1 F#3:1 | A3:2 C#4:1 B3:1 | B3:2 G3:2 | E3:2 A3:2 | B3:2 F#3:2 | G3:3 A3:1 | G3:2 E3:2 | D3:4"
B = "F#5:2 E5:1 D5:1 | C#5:3 A4:1 | B4:2 D5:1 G5:1 | F#5:2 E5:2 | D5:2 E5:1 F#5:1 | G5:3 F#5:1 | E5:2 A5:2 | F#5:4"
A_CH = [("Dsus2",), ("F#m7",), ("G",), ("Asus4", "A"), ("Bm",), ("Gmaj7",), ("Em9", "A7sus4"), ("D",)]
B_CH = [("Bm",), ("F#m7",), ("G",), ("D/F#", "A/E"), ("Bm",), ("Em7",), ("Asus4", "A"), ("D",)]
def bars(s, a, b): return " | ".join(x.strip() for x in s.split("|")[a:b])
def tran(sym, k):
    if not k: return sym
    N = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "G#", "A", "Bb", "B"]; f = lambda x: N[(midi(x+"4")+k) % 12]
    if "/" in sym: a, b = sym.split("/"); return tran(a, k)+"/"+f(b)
    i = 2 if len(sym) > 1 and sym[1] in "#b" else 1; return f(sym[:i])+sym[i:]
def changes(CH, a, b, t0, bar, k=0):
    """[(start, end, chord)] for bars a..b."""
    o = []
    for i, c in enumerate(CH[a:b]):
        for j, s in enumerate(c): o.append((t0+bar*(i+j/len(c)), t0+bar*(i+(j+1)/len(c)), tran(s, k)))
    return o
# ================================================================ the cues
def night():                                                                   # 0-50: the observatory, the Moon, Andromeda
    bass(.2, 50.6, "D2", .50, a=5, r=4, lp=130); bass(5.8, 31, "A2", .34, a=5, r=4, lp=150); bass(.2, 21, "D1", .40, a=6, r=3, lp=90)
    for t, n, v in ((3.1, "D5", .30), (4.6, "G5", .30), (5.4, "F#5", .30), (6.3, "A5", .42), (12.0, "E6", .20), (13.0, "D6", .2), (19.9, "B5", .2), (20.7, "A5", .22)): bell(t, n, v, rs.uniform(-.5, .5), dec=3.0)
    for a, b, s, l in ((5.6, 12.2, "Dadd9", .46), (12.0, 17.0, "Gmaj7/D", .46), (16.8, 21.6, "Asus2/D", .44), (21.4, 26.6, "Bm7", .46), (26.4, 31.6, "Gmaj9", .60), (31.4, 35.1, "Em9", .46), (34.9, 38.6, "Cmaj7#11", .48), (38.4, 42.1, "D/F#", .52), (41.9, 44.5, "Bm7", .62), (44.4, 46.9, "Gmaj9", .70), (46.8, 48.2, "Em9", .66), (48.1, 50.6, "A7sus4", .58)): pad(a, b, s, l)
    for a, b, s, l in ((6.2, 12.2, "Dadd9", .22), (12.0, 17.0, "Gmaj7", .24), (16.8, 21.6, "Asus2", .22), (26.0, 28.0, "Gmaj9", .3)): pad(a, b, s, l, "D5", "E6", 3, GLASS, "glass", a=2.6)
    hold("vl1", 6.2, 12.4, ["A5"], .05, .26, .20); hold("vl1", 12.2, 17.2, ["B5"], .20, .28, .2); hold("vl1", 17, 21.6, ["A5"], .2, .24, .08); hold("vc", 12.0, 17.2, ["G2", "D3"], .08, .28, .22); hold("vc", 17, 21.6, ["A2", "E3"], .2, .26, .1)
    strings(21.4, 26.5, "Bm7", .10, .22, .34, hi="F#5"); strings(26.4, 31.8, "Gmaj9", .42, .44, .08, hi="A5"); lead(27.0, .92, "D4:1 G4:.6 F#4:.6 A4:2.7", .50, lp=360)
    v = [midi(x) for x in ("E3", "B3", "F#4", "G4", "B4", "D5", "B4", "G4")]; s = .155
    for a, b, q, x0, x1 in ((31.4, 34.9, "E3 B3 F#4 G4 B4 D5 B4 G4", .10, .22), (34.9, 38.4, "C3 G3 E4 F#4 B4 E5 B4 F#4", .22, .32), (38.4, 41.9, "F#3 A3 D4 E4 A4 D5 A4 E4", .32, .42), (41.9, 44.38, "B2 F#3 D4 F#4 A4 D5 A4 F#4", .42, .50), (44.38, 46.86, "G2 D3 B3 F#4 A4 D5 A4 F#4", .50, .55), (46.86, 48.1, "E3 B3 F#4 G4 B4 D5 B4 G4", .55, .46), (48.1, 50.5, "A2 E3 D4 G4 B4 D5 B4 G4", .42, .06)): arp(a, b, [midi(x) for x in q.split()], s, x0, x1, 420+1500*(x0-.1), 420+1500*(x1-.1))
    line("vf", 41.9, .62, bars(A, 4, 7), .56); line("cello", 41.9, .62, bars(A, 4, 7), .46, tr=-12); lead(41.9, .62, bars(A, 4, 7), .46, lp=330)
    for a, b, s in changes(A_CH, 4, 7, 41.9, 2.48): strings(a, b, s, .30, .40, .36, hi="B4")
    line("vf", 49.34, .62, "F#5:2", .40); sparkle(26.3, 31, "Gmaj9", 26, .16, shape=lambda x: math.exp(-3*x)); sparkle(33, 50, "Em7", 60, .10)
def ocean_of_air():                                                            # 50.4-84.4: Earth at night; Lyman Spitzer, Nancy Grace Roman
    T, b = 50.4, 4.25; CH = ["F#m7", "Dmaj9", "A/C#", "Bm7", "Gmaj7", "D/F#", "Em9", "A9sus4"]; harp(T, b, CH, lev=40)
    for i, c in enumerate(CH): a = T+i*b; pad(a, a+b+.2, c, .40 if i < 7 else .52); hold("va", a, a+b, voicing(chord(c)[1], "A3", "E4", 2, PREV.get("va")), .20, .30, .22); hold("vc", a, a+b, [ROOTS(c, 2)+(12 if ROOTS(c, 2) < 42 else 0)], .22, .32, .24); bass(a, a+b, ROOTS(c), .34, a=1.)
    line("clar", T+b*.5, b/4, "-:.5 C#5:1.5 E5:1.5 | F#5:3 E5:1 | C#5:3 -:1 | D5:2 A4:2 | B4:3 -:1 | -:4", .22); line("horn", 77.4, b/4, "E4:1 F#4:.6 G4:.4 | A4:2 B4:1 C#5:1", .50); hold("vl1", 75.9, 80.1, ["F#5"], .05, .25, .3); hold("vl1", 80.1, 84.5, ["G5", "E5"], .3, .42, .66); hold("vl2", 80.1, 84.5, ["B4", "D5"], .2, .4, .6)
    roll(81.6, 84.4, "A2", 14, 84); hold("aah", 81.0, 84.5, ["E4", "G4", "B4", "D5"], .05, .22, .5); sparkle(71, 79, "D", 34, .10)
def tutti(t0, spb, a, b, k=0, lev=.8, desc=True, drums=True, ch=True, brass=True, CH=None, M=None, hi="B5", harpy=True, bells=0, lead_lp=430):
    """The theme with everything: synthesizer brass and horns on the tune, high violins above it, a cello line moving against it, choir, timpani."""
    CH = CH or A_CH; M = M or A; bar = 4*spb; C = changes(CH, a, b, t0, bar, k); m = bars(M, a, b); lead(t0, spb, m, .78*lev+.12, k, lp=lead_lp); lead(t0, spb, m, .60*lev+.05, k, octave=1, key="lead2", lp=lead_lp*1.5, gain=.07, pan=.3)
    top = max(n or 0 for n, _ in mel(m, k)); line("horn", t0, spb, m, .82*lev, k-(12 if top > 78 else 0)); line("vf", t0, spb, m, .74*lev, k+12 if top < 77 else k)
    if brass: line("tpt", t0, spb, m, .52*lev, k); [hold("tbn", x, y, voicing(chord(s)[1], "D3", "C4", 2, PREV.get("tbn")), .42*lev, .56*lev, .5*lev) for x, y, s in C]; [hold("tuba", x, y, [ROOTS(s, 1)+(12 if ROOTS(s, 1) < 28 else 0)], .44*lev, .56*lev, .5*lev) for x, y, s in C]
    if desc and M is A: line("vl1", t0, spb, bars(A_DESC, a, b), .62*lev, k); line("cf", t0, spb, bars(A_CEL, a, b), .62*lev, k)
    for x, y, s in C:
        strings(x, y, s, .56*lev, .68*lev, .62*lev, hi="E5"); pad(x, y+.25, s, .46+.24*lev, a=.7); bass(x, y, ROOTS(s), .30+.38*lev, a=.25, r=1.2)
        if ch: choir(x, y, s, .50*lev, .66*lev, .6*lev, top=None)
        if drums: hits("timp", [(x, ROOTS(s, 2), 96*lev+8)])
    if harpy: harp(t0, bar, [tran(c[0], k) for c in CH[a:b]], per=16, lev=64*lev, lo="D3", hi="D7", pat=(0, 1, 2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 4, 3, 2, 1))
def title():                                                                   # 84.4-99.6: sunrise, and the name of the film
    hit(84.4, .80); cym(82.0, 84.4, .8); tutti(84.4, .95, 0, 4, 0, .84); sparkle(84.6, 99, "D", 70, .22, shape=lambda x: 1-.6*x); roll(97.2, 99.2, "A2", 40, 16)
def launch():                                                                  # 99.6-129: count down, ignition at 110.2, and up out of the air
    T = 100.2; seq = [midi(x) for x in ("A2", "A2", "E3", "A2", "D3", "A2", "E3", "A2")]
    hits("cf", []) if False else None
    for i in range(40): t = T+i*.25; x = i/39; part("cf").note(t, .20, seq[i % 8], 50+46*x); level("cf", [(t-.02, .20+.42*x), (t+.06, .26+.46*x), (t+.22, .12+.3*x)])
    arp(T, 110.2, [midi(x) for x in ("A3", "E4", "A4", "E4", "D4", "A4", "D5", "A4")], .125, .10, .42, 320, 1500); hold("trem", 101, 110.3, ["A4", "E5"], .04, .22, .62); pad(100, 105.2, "A5", .36); pad(105, 110.3, "A7sus4", .50, swell=.6, swellp=.9); bass(100, 110.2, "A1", .5, a=3); hold("cb", 100.2, 110.2, ["A1"], .15, .35, .6)
    hits("timp", [(T+4.8+i*.5, "A2", 22+58*(i/10)**1.4, 1.) for i in range(11)]); hold("horn", 107.6, 110.3, ["E4", "A3"], .05, .3, .75); hold("tbn", 107.6, 110.3, ["A2", "E3"], .05, .3, .75); roll(108.6, 110.2, "A2", 30, 96); cym(107.9, 110.2, .9); hit(110.2, 1.)
    CH = [("D5", 2), ("D/F#", 2), ("G", 2), ("Asus4", 2)]; t = 110.2
    for j, (c, d) in enumerate(CH):
        pad(t, t+d+.2, c, .62, a=.3); bass(t, t+d, ROOTS(c), .66, a=.05, r=.5); strings(t, t+d, c, .60, .68, .74, hi="A5"); hold("horn", t, t+d, voicing(chord(c)[1], "D3", "D4", 2, PREV.get("hn")), .55, .7, .7); hits("timp", [(t, ROOTS(c, 2), 98), (t+1.5, "A2", 60), (t+1.75, "A2", 72)])
        r = ROOTS(c, 2); q = [r, r, r+7, r, r+12, r, r+7, r+12]
        for i in range(int(d/.25)): part("cf").note(t+i*.25, .2, q[i % 8], 96); level("cf", [(t+i*.25-.02, .6), (t+i*.25+.07, .72), (t+i*.25+.22, .45)])
        v = voicing(chord(c)[1], "D4", "A5", 4, PREV.get("la")); PREV["la"] = v; arp(t, t+d, [v[k] for k in (0, 1, 2, 3, 2, 1, 2, 3)], .125, .5, .55, 1300, 1700); t += d
    # above the weather: the pulse falls away
    lead(117.7, .56, "A4:1 D5:2 G5:1 F#5:1 A5:4", .74, lp=460); line("tpt", 117.7, .56, "A4:1 D5:2 G5:1 F#5:1 A5:4", .55); line("horn", 117.7, .56, "A4:1 D5:2 G5:1 F#5:1 A5:4", .6, tr=-12); cym(116.4, 118.2, .7); hit(118.2, .7)
    for a, b, s, l in ((118.2, 121.0, "Bm11", .66), (120.9, 123.7, "Gmaj9", .54), (123.6, 126.4, "D/F#", .52), (126.3, 129.2, "A/C#", .56)): pad(a, b, s, l, a=.6); strings(a, b, s, .52*l/.6, .5*l/.6, .42*l/.6, hi="A5"); choir(a, b, s, .40*l/.6, .46*l/.6, .4*l/.6, hi="A5"); bass(a, b, ROOTS(s), .5*l/.6, a=.4)
    arp(118.2, 126, [midi(x) for x in ("B3", "F#4", "A4", "D5", "F#5", "D5", "A4", "F#4")], .14, .42, .04, 1500, 500); line("vf", 124.8, .72, "D5:1 E5:1 F#5:1 A5:1 | C#6:2 B5:.0 A5:1", .46); sparkle(118.4, 129, "D", 40, .16)
def release():                                                                 # 129-160: Hubble, let go: the theme, quietly, in G
    b = 4.8; T = 129.0; CH = ["Gsus2", "Bm7/F#", "Cmaj7", "Dsus4", "Em9", "Cmaj7"]; m = bars(A, 0, 6)
    line("flute", T, 1.2, m, .40, tr=5); line("solo", T, 1.2, bars(A, 0, 4), .34, tr=5)
    for i, c in enumerate(CH): a = T+i*b; pad(a, a+b+.2, c, .48 if i < 2 else .42); strings(a, a+b, c, .30, .36, .30, hi="G5"); bass(a, a+b, ROOTS(c), .42, a=.8); harp(a, b/2, [c, c], per=6, lev=44, lo="G3", hi="D6", pat=(0, 2, 4, 5, 4, 2))
    pad(157.8, 160.6, "D7sus4", .40); strings(157.8, 160.4, "D7sus4", .26, .30, .10, hi="G5"); bass(157.8, 160.4, "D2", .4); line("flute", 157.8, .6, "A5:2 G5:1 E5:1", .30); sparkle(129.4, 158, "G", 90, .11)
def flaw():                                                                    # 160-180: the same four notes, out of focus
    for a, b, s, l in ((160.0, 164.8, "Gmadd9", .46), (164.6, 168.6, "Ebmaj7", .42), (168.4, 172.6, "Cm9", .40), (172.4, 176.4, "G#maj7", .40), (176.2, 180.3, "D7sus4", .46)): pad(a, b, s, l, det=17, lp=400); hold("vc", a, b, [ROOTS(s, 2)], .28, .36, .24); hold("va", a, b, voicing(chord(s)[1], "G3", "D4", 2, PREV.get("va2")), .2, .26, .2); bass(a, b, ROOTS(s), .40, a=1.2)
    for o, d in ((0, 0), (.09, .32), (.19, -.38), (.31, .22)):
        for t, n in ((164.9, "G4"), (165.9, "C5"), (166.5, "Bb4"), (167.1, "D5")): bell(t+o, midi(n)+12+d, .17, rs.uniform(-.8, .8), dec=3., idx=.5, air=.8, hard=0)
    line("cello", 160.4, .9, "D3:1 G3:.0 C4:.7 Bb3:.7 D4:3", .34) if False else None
    line("cello", 176.4, .92, "A3:1 C4:1 D4:2", .36)
    for i in range(26): t = 168.2+i*.44+jit(.05); c = [midi(x) for x in ("G5", "C6", "Eb6", "D6", "Bb5", "F6", "G6")]; bell(t, c[(i*3) % 7]+(0 if i % 2 else .12), .10+.04*rs.rand(), rs.uniform(-.9, .9), dec=.9, idx=.6)      # rays that never meet
def repair():                                                                  # 180-193.4: five days of work outside
    b = 2.24; T = 180.0; CH = ["Gm", "Gm/F", "Ebmaj7", "F", "Gm/Bb", "A7sus4"]
    for i, c in enumerate(CH):
        a = T+i*b; x = i/5; r = ROOTS(c, 2); v = voicing(chord(c)[1], "G3", "D5", 4, PREV.get("rep")); PREV["rep"] = v; q = [v[0], v[2], v[1], v[3], v[1], v[2], v[3], v[2]]
        hits("pizz", [(a+k*.28, n, 46+30*x, .3) for k, n in enumerate(q)]); arp(a, a+b, [n for n in q], .28, .30+.16*x, .34+.18*x, 480+500*x, 520+620*x); hits("pizz", [(a, r, 66+20*x, .5), (a+b/2, r+7 if (r+7) % 12 in chord(c)[1] else r, 56+20*x, .5)])
        pad(a, a+b+.1, c, .34+.14*x, a=.5); strings(a, a+b, c, .18+.22*x, .22+.24*x, .24+.26*x, hi="D5", low=False); bass(a, a+b, ROOTS(c), .40+.12*x, a=.06, r=.4); hold("vc", a, a+b, [r if r > 35 else r+12], .28+.24*x, .32+.3*x, .32+.3*x); hits("timp", [(a, r, 26+30*x)])
    line("horn", T+2*b, b/4, "G4:2 D5:1 C5:1 | C5:2 A4:2 | Bb4:2 D5:2 | E5:2 D5:1 E5:1", .40); cym(190.6, 193.3, .45)
def focus():                                                                   # 193.4-205.6: the star snaps into focus; galaxy M100
    for t, n, v in ((193.5, "D5", .26), (194.15, "G5", .28), (194.75, "F#5", .30), (195.4, "A5", .60)): bell(t, midi(n)+12, v, 0, dec=3.6, idx=1.0, hard=.03)
    bell(195.4, "A4", .4, 0, dec=4); bell(195.4, "D7", .16, .2, dec=3); hold("vl1", 195.2, 198.6, ["A5", "D6"], .06, .34, .44); pad(195.4, 198.6, "Dadd9", .50, a=1.0); bass(195.4, 198.4, "D2", .44, a=.8); choir(195.8, 198.6, "D", .1, .3, .4, k="ooh")
    s = .9; C = changes(A_CH, 0, 2, 198.4, 3.6); hit(198.4, .40); lead(198.4, s, bars(A, 0, 2), .60, lp=400); line("horn", 198.4, s, bars(A, 0, 2), .60); line("vf", 198.4, s, bars(A, 0, 2), .58, tr=12); line("cf", 198.4, s, bars(A_CEL, 0, 2), .44)
    for a, b, c in C: strings(a, b, c, .44, .52, .56, hi="F#5"); pad(a, b+.2, c, .56, a=.6); choir(a, b, c, .34, .44, .46); bass(a, b, ROOTS(c), .5, a=.3)
    harp(198.4, 3.6, ["Dsus2", "F#m7"], per=12, lev=50, pat=(0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3)); hits("timp", [(198.4, "D2", 66), (202.0, "F#2", 58)]); sparkle(195.4, 205.6, "D", 60, .18)
def giants():                                                                  # 205.6-226.2: Jupiter and the comet; Saturn, in three
    C = [(205.6, 209.2, "Bbadd9"), (209.2, 212.8, "Gm9"), (212.8, 216.4, "Ebmaj7")]; cym(203.8, 205.6, .4); hit(205.6, .55); line("horn", 205.6, .9, "D5:2 Bb4:2 | A4:3 F4:1 | G4:2 Bb4:1 D5:1", .50); line("tbn", 205.6, .9, "Bb3:2 F3:2 | D3:4 | G3:2 Eb3:2", .46); lead(205.6, .9, "D5:2 Bb4:2 | A4:3 F4:1 | G4:2 Bb4:1 D5:1", .46, lp=330)
    for a, b, c in C: strings(a, b, c, .46, .42, .40, hi="F5"); pad(a, b+.2, c, .52, a=.6); bass(a, b, ROOTS(c), .56, a=.3); hold("tuba", a, b, [ROOTS(c, 1)+(12 if ROOTS(c, 1) < 28 else 0)], .4, .46, .4)
    for t, v in ((209.5, .34), (210.15, .22), (211.0, .40), (211.55, .20), (212.6, .30), (213.9, .24)): boom(t, v, 52)      # fragment after fragment
    b = 2.45; T = 216.4; CH = ["Fadd9", "Dm7", "Bbmaj7", "A7sus4"]; M = "C6:1 A5:1 F5:1 | D6:2 C6:1 | D6:1 Bb5:1 F5:1 | E5:2 D5:1"
    line("flute", T, b/3, M, .34); hits("cel", [(T+i*b/6, n, 44) for i, n in enumerate(sum([[v[0], v[2], v[4], v[5], v[4], v[2]] for v in ([p for p in range(65, 92) if p % 12 in chord(c)[1]] for c in CH)], []))])
    for i, c in enumerate(CH): a = T+i*b; pad(a, a+b+.2, c, .44, a=.6); strings(a, a+b, c, .28, .34, .30, hi="A5"); bass(a, a+b, ROOTS(c), .44, a=.2); harp(a, b, [c], per=6, lev=48, lo="F3", hi="C6", pat=(0, 2, 4, 5, 4, 2))
def pillars():                                                                 # 226.2-255.6: a cathedral. Choir under the words, then the second half of the theme
    s = .919; b = 4*s; T = 226.2; cym(224.4, 226.2, .35)
    for i, c in enumerate(("Bm", "Gmaj7", "D", "Asus4")): a = T+i*b; choir(a, a+b, c, .30, .40, .34, k="ooh", lo="B3", hi="F#5"); pad(a, a+b+.2, c, .50, a=.8); strings(a, a+b, c, .24, .30, .28, hi="D5"); bass(a, a+b, ROOTS(c), .5, a=.4); hits("tub", [(a, ROOTS(c, 4), 26)])
    harp(T, b, ["Bm", "Gmaj7", "D", "Asus4"], per=12, lev=36, pat=(0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1)); roll(238.8, 240.9, "A2", 14, 74); cym(238.6, 240.9, .7); hit(240.9, .62)
    tutti(240.876, s, 0, 4, 0, .74, desc=False, brass=False, CH=B_CH, M=B); choir(240.876, 240.876+b*4, "D", .0, .0, .0) if False else None; line("aah", 240.876, s, bars(B, 0, 4), .60); sparkle(240.9, 255.6, "D", 90, .22)
def cosmos():                                                                  # 255.6-278: the age of the universe; then the edge of a black hole
    line("vl1", 255.6, 1.2, "D6:3 -:1", .42); pad(255.5, 260.5, "Gmaj7#11", .54); strings(255.5, 260.4, "Gmaj7#11", .36, .30, .26, hi="A5"); bass(255.5, 260.4, "G1", .5); pad(260.2, 265.4, "Em9", .46); strings(260.2, 265.3, "Em9", .26, .26, .16, hi="A5"); bass(260.2, 265.3, "E1", .46); sparkle(255.6, 266, "Em7", 60, .16); harp(255.6, 4.7, ["Gmaj7#11", "Em9"], per=12, lev=34, pat=(0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1))
    bass(264.6, 278.0, "F#1", .72, a=2.5, lp=210, swell=.5); bass(264.6, 278.0, "C#2", .5, a=3.5, lp=190); choir(265.4, 272.0, "F#mb6", .10, .34, .40, lo="F#3", hi="D5", k="ooh"); choir(271.8, 278.0, "F#mb6", .40, .36, .04, lo="C#3", hi="A4", k="ooh"); hold("cb", 265, 278, ["F#1"], .1, .5, .1); hold("vc", 265, 278, ["C#2", "F#2"], .1, .42, .06)
    for t, n, m, d in ((266.2, "D5", "C#5", 4.), (269.2, "A4", "F#4", 4.2), (272.0, "C#5", "A4", 4.4)): SYN["lead"].append(dict(BRASS, n=n, f1=m, t=t, dur=d, vel=.44, gain=.12, lp=340, a=.9, swell=.7))       # tones bent downwards, as light is
    line("cello", 266.4, 1.1, "F#3:3 G#3:.5 A3:.5 | C#4:3 B3:1 | A3:2 F#3:2.4", .42)
    for t, v in ((265.6, .5), (269.0, .42), (272.4, .46), (275.6, .3)): boom(t, v, 44)
def galaxies():
    """The brightest 230 of the deep field's galaxies as notes: when each appears is when it appears on screen, left to right is where it lies in the picture,
    loudness is its brightness, and pitch falls with its measured redshift, as the pitch of its light has fallen."""
    import os; sys.path[:0] = [HERE+"/../film", HERE+"/../engine"]; import act3; G = act3.gals(); mag, z, x, y = (np.asarray(G[k]) for k in ("mag", "z", "x", "y")); n = len(z); r = np.random.RandomState(12); t0 = 276.8+12.0+4.6*np.clip((mag-22)/8.5, 0, 1)+r.rand(n)*1.6+.55; o = np.argsort(mag)[:230]; return [(float(t0[i]), float(z[i]), float(np.clip(x[i]*1.05, -1, 1)), float(mag[i])) for i in o]
def deepfield():                                                               # 278-316: nothing; nothing; then ten thousand galaxies. The theme, one bar at a time, in E
    pad(278.2, 286.6, "E5", .20, "E6", "E7", 2, GLASS, "glass", a=3., r=2.); [bell(279.4+2.*i, "B6", .10*(1-.1*i), (-1)**i*.5, key="dust", dec=1.4, idx=.4) for i in range(4)]
    scale = [n for n in range(midi("E4"), midi("E8")) if n % 12 in (4, 6, 8, 11, 1)]                       # E major pentatonic: always in tune with the harmony
    for t, z, x, m in galaxies(): q = 1-math.log((1+z))/math.log(8.); n = scale[int(np.clip(q*(len(scale)-1)+jit(.6), 0, len(scale)-1))]; bell(t, n, float(np.clip(.44*10**(-.075*(m-19)), .05, .5)), x, key="gal", dec=1.6, idx=.9)
    b = 5.; T = 291.0; CH = ["Esus2", "G#m7", "A", "Bsus4", "C#m7"]; L = [.30, .46, .62, .56, .60]
    for i, (c, l) in enumerate(zip(CH, L)): a = T+i*b; pad(a, a+b+.3, c, l*.55+.22, a=1.8 if i else 3.5); strings(a, a+b, c, l*.45, l*.62, l*.66, hi="G#5"); bass(a, a+b, ROOTS(c), l*.6+.1, a=1.5); choir(a, a+b, c, l*.36, l*.5, l*.52, k="ooh", hi="G#5") if i else None
    line("horn", T, 1.25, bars(A, 0, 5), .46, tr=2); [hits("piano", [(279.2+i*1.9, n, v)]) for i, (n, v) in enumerate((("E5", 30), ("B5", 26), ("F#5", 28), ("E6", 22)))]; line("vf", T+b, 1.25, bars(A, 1, 5), .42, tr=14); lead(T+2*b, 1.25, bars(A, 2, 5), .44, 2, lp=330); harp(T+b, b, CH[1:], per=16, lev=42, pat=(0, 1, 2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 4, 3, 2, 1)); sparkle(296, 316, "E", 130, .15)
def stretch():                                                                 # 316-340.6: one falling note. It drops by exactly the ratio by which the light on screen is stretched
    for a, b, s, l in ((316.0, 321.4, "Amaj7", .50), (321.2, 326.6, "G#m7", .42), (326.4, 331.8, "F#m9", .40), (331.6, 340.0, "E5", .42)): pad(a, b, s, l, a=1.2, lp=520-60*("AGFE".index(s[0]))); hold("vc", a, b, [ROOTS(s, 2)+(12 if ROOTS(s, 2) < 36 else 0)], .3, .32, .24); bass(a, b, ROOTS(s), .44, a=1.); hold("va", a, b, voicing(chord(s)[1], "E3", "C#4", 2, PREV.get("va3")), .26, .26, .16)
    line("horn", 316.0, 1.25, "E5:3 C#5:1", .34); line("cello", 321.2, 1.3, "G#3:2 B3:2 | F#3:3 E3:1 | E3:4", .34)
    prog = ((316.0, "Amaj7"), (321.2, "G#m7"), (326.4, "F#m9"), (331.6, "E")); t = 317.0; i = 0; sm = lambda a, b, x: (lambda q: q*q*(3-2*q))(min(max((x-a)/(b-a), 0), 1))
    while t < 339.0:       # each pulse comes later than the last, and lower, by one and the same ratio
        u = t-316.; hd = min(sm(-1., 9.5, u)*1.12, 1.); sh = 1.05*sm(8.5, 21., u); R = math.exp((1.02*hd+.02)*(1+.35*sh)+sh*.62)/1.0202; f = hz("E6")/R; pcs = chord([c for a, c in prog if a <= t][-1])[1]; x = 69+12*math.log2(f/440)
        n = min((p for p in range(38, 92) if p % 12 in pcs), key=lambda p: abs(p-(x+(0, 5, -4, 8)[i % 4]))); SYN["arp"].append(dict(PLUCK, n=n, t=t, dur=.12*R, vel=.56*sm(0, 2.5, u)*(1-.5*sm(19, 23, u)), gain=.15, lp=1500/R**.5, d=.25*R**.6, r=.3*R**.6, pan=.6*math.sin(i*1.7))); hits("harp", [(t, n, 40*(1-.4*sm(18, 23, u)))]); t += .15*R; i += 1
def ariane():                                                                  # 340.6-353.4: Christmas Day, 2021
    for i, (n, d) in enumerate(mel("A5:1 D6:.5 C6:.5 E6:1.4 -:.6")): hits("cel", [(341.2+[0, .7, 1.05, 1.4][i], n, 52)]) if n else None
    pad(341.0, 345.8, "Am9", .42, a=1.2); strings(341.6, 345.7, "Am9", .16, .30, .62, hi="B4"); bass(341, 345.6, "A1", .46, a=1.5, swell=.5, swellp=.95); arp(342.4, 345.6, [midi(x) for x in ("A3", "E4", "A4", "B4", "C5", "B4", "A4", "E4")], .1333, .1, .5, 380, 1700); roll(343.6, 345.6, "A2", 18, 100); cym(343.4, 345.6, .9); hold("horn", 343.6, 345.7, ["A3", "E4"], .06, .3, .75); hit(345.63, .95)
    b = 1.94; T = 345.63; CH = ["F", "C/E", "G/D", "C", "D/F#"][:4]
    for i, c in enumerate(CH):
        a = T+i*b; pad(a, a+b+.2, c, .64, a=.25); strings(a, a+b, c, .62, .66, .64 if i < 3 else .3, hi="A5"); bass(a, a+b, ROOTS(c), .62, a=.05, r=.5); choir(a, a+b, c, .44, .54, .5 if i < 3 else .2, hi="G5"); hits("timp", [(a, ROOTS(c, 2), 94)]); hold("tbn", a, a+b, voicing(chord(c)[1], "D3", "C4", 2, PREV.get("tb2")), .4, .5, .46); r = ROOTS(c, 2)
        for k in range(8): part("cf").note(a+k*b/8, b/8*.8, [r, r+12, r+7, r+12][k % 4], 92); level("cf", [(a+k*b/8-.02, .56), (a+k*b/8+.06, .66), (a+k*b/8+b/9, .4)])
        v = voicing(chord(c)[1], "C4", "G5", 4, PREV.get("la")); PREV["la"] = v; arp(a, a+b, [v[k] for k in (0, 1, 2, 3, 2, 1, 2, 3)], b/16, .5, .45, 1500, 1200)
    m = "C5:2 F5:1 E5:1 | G5:3 E5:1 | D5:2 B4:2 | C5:3"; lead(T, b/4, m, .78, lp=450); line("horn", T, b/4, m, .76); line("tpt", T, b/4, m, .56); line("vf", T, b/4, m, .6, tr=12)
def farewell():                                                                # 353.4-366: humanity's last view of Webb. The theme in E minor, alone
    b = 3.15; T = 353.4; CH = ["Em9", "Cmaj7", "Am9", "B7sus4"]; line("cor", T, b/4, "E4:2 A4:1 G4:1 | B4:3 F#5:1 | E5:2 C5:2 | B4:4", .46); harp(T, b, CH, per=8, lev=42, lo="E3")
    for i, c in enumerate(CH): a = T+i*b; pad(a, a+b+.2, c, .42, a=1.); strings(a, a+b, c, .24, .30, .26, hi="E5"); bass(a, a+b, ROOTS(c), .42, a=.8)
def unfold():                                                                  # 366-399.6: six notes to the bar, for a mirror of hexagons. Everything climbs to the gold
    b = 2.8; T = 366.0; CH = ["Em", "D/F#", "G", "Am7", "Em/B", "Cmaj7", "D", "Em", "C#m7b5", "D6/9", "B7sus4", "B7"]; e = b/12
    for i, c in enumerate(CH):
        a = T+i*b; x = i/11; v = voicing(chord(c)[1], "B3", "B5" if i > 6 else "E5", 4, PREV.get("unf")); PREV["unf"] = v; r = ROOTS(c, 2); q = [r+12 if r < 48 else r, v[0], v[1], v[3], v[2], v[1]]; q2 = [v[3], v[1], v[2], v[0], v[2], v[1]]
        arp(a, a+b, q, e, .28+.30*x, .30+.32*x, 420+900*x, 460+1050*x, acc=6); hits("pizz", [(a+k*e, n-0, 40+40*x, .25) for k, n in enumerate(q+q2)]); pad(a, a+b+.15, c, .34+.30*x, a=.7); bass(a, a+b, ROOTS(c)+(12 if ROOTS(c) < 26 and False else 0), .40+.24*x, a=.08, r=.4)
        strings(a, a+b, c, .14+.48*x, .18+.52*x, .20+.56*x, hi="E5" if i < 8 else "B5"); hits("timp", [(a, r, 20+66*x)]+([(a+b/2, r, 16+50*x)] if i > 4 else []))
        if i > 5:
            for k in range(12): part("cf").note(a+k*e, e*.8, [r, r+12, r+7, r+12, r+7, r+12][k % 6] if (r+7) % 12 in chord(c)[1] else [r, r+12][k % 2], 80+24*x); level("cf", [(a+k*e-.02, .2+.5*x), (a+k*e+.06, .26+.52*x), (a+k*e+.2, .14+.4*x)])
        if i > 7: choir(a, a+b, c, .12+.4*(x-.6), .2+.8*(x-.6), .24+1.0*(x-.6), hi="B5")
    line("horn", T+4*b, b/4, "B4:3 E5:1 | D5:2 C5:2 | D5:3 A4:1 | B4:2 E4:1 F#4:1 | G4:3 E4:1 | F#4:2 A4:2 | -:4", .48); line("tpt", T+7*b, b/4, "B4:2 E5:1 F#5:1 | G5:3 E5:1 | F#5:2 A5:2 | -:4", .34); line("oboe", T+b, b/4, "F#4:2 A4:1 D5:1 | B4:4 | C5:2 A4:2", .30); hold("tbn", 391.2, 399.7, ["B2", "F#3"], .1, .4, .8); hold("horn", 394.0, 396.9, ["F#4", "B4"], .4, .5, .6); hold("horn", 396.8, 399.7, ["D#4", "A4", "B4"], .55, .7, .9); hold("tpt", 397.4, 399.7, ["F#4", "B4"], .1, .4, .7); lead(394.0, b/4, "B4:2 C#5:1 E5:1 | D#5:2 F#5:1 A5:1", .60, lp=420); roll(396.6, 399.6, "B2", 26, 116); cym(395.6, 399.6, 1.); cym(398.2, 399.6, .8)
def gold():                                                                    # 399.6-421.2: the mirror. The theme in full, in E, with eighteen bells, one for each segment
    T, s = 399.6, .9; hit(T, 1.); hit(T+7.2, .5); tutti(T, s, 0, 4, 2, 1., hi="E6", lead_lp=470); seq = [n for n in range(midi("E5"), midi("E8")) if n % 12 in (4, 6, 8, 11, 1)][:16]+[midi("E8"), midi("G#7")]; [bell(T+.12+i*.2, n, .40-.008*i, -.9+1.8*i/17, dec=2.6) for i, n in enumerate(seq)]
    sparkle(T, T+20, "E", 170, .28, shape=lambda x: 1-.7*x); T2 = T+16*s
    for a, b, c in changes(A_CH, 4, 6, T2, 4*s, 2): pad(a, b+.2, c, .56, a=.7); strings(a, b, c, .50, .44, .30, hi="E5"); bass(a, b, ROOTS(c), .5, a=.4); choir(a, b, c, .40, .36, .22)
    line("horn", T2, s, bars(A, 4, 6), .52, tr=2); line("vf", T2, s, bars(A, 4, 6), .44, tr=14); harp(T2, 4*s, ["C#m", "Amaj7"], per=12, lev=46, pat=(0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3)); roll(T2-1.6, T2-.1, "B2", 60, 20)
def smacs():                                                                   # 421.2-441: gravity bends light; the melody bends too
    b = 4.95; T = 421.2; CH = ["F#m9", "Dmaj7#11", "Em9", "F#7sus4"]
    for i, c in enumerate(CH): a = T+i*b; pad(a, a+b+.3, c, .46, a=1.5); pad(a, a+b, c, .24, "D5", "F#6", 3, GLASS, "glass"); strings(a, a+b, c, .22, .28, .22, hi="F#5"); bass(a, a+b, ROOTS(c), .44, a=1.)
    for t, n, m, d in ((422.2, "E5", "C#5", 3.4), (426.6, "A5", "F#5", 3.8), (431.4, "F#5", "B4", 3.8), (435.4, "B5", "E5", 2.8), (437.4, "C#6", "F#5", 3.2)): SYN["lead"].append(dict(GLASS, n=n, f1=m, t=t, dur=d, vel=.46 if t < 435 else .56, gain=.13, a=.8, r=2.2, vib=8, swell=.5))
    line("vl1", 435.2, .72, "B5:2 A5:1 E5:1 F#5:4", .40); sparkle(421, 441, "D", 120, .17); harp(T, b, CH, per=12, lev=34, pat=(0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1))
def pillars2():                                                                # 441-465.4: the same place in new light: the same music, with the stars let in
    s = 24.4/24; b = 4*s; T = 441.0
    for i, c in enumerate(("Bm", "Gmaj7")): a = T+i*b; choir(a, a+b, c, .30, .38, .34, k="ooh"); pad(a, a+b+.2, c, .48, a=.8); strings(a, a+b, c, .24, .30, .36, hi="D5"); bass(a, a+b, ROOTS(c), .48, a=.5)
    harp(T, b, ["Bm", "Gmaj7"], per=12, lev=38, pat=(0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1)); cym(447.0, 449.1, .55); roll(447.4, 449.1, "F#2", 12, 60); hit(T+2*b, .45); tutti(T+2*b, s, 0, 4, 0, .66, desc=False, brass=False, CH=B_CH, M=B); line("aah", T+2*b, s, bars(B, 0, 4), .56); sparkle(445, 465.4, "D", 260, .26, shape=lambda x: min(1, x*4)); [bell(T+2*b+i*s/2, n, .20, (-1)**i*.7) for i, n in enumerate([midi(x) for x in ("F#6", "B6", "D7", "B6", "E6", "A6", "C#7", "A6", "D6", "G6", "B6", "D7", "F#6", "A6", "D7", "E7")*2][:32])]
def cliffs():                                                                  # 465.4-489.6: mountains
    b = 24.2/6; T = 465.4; C = [("D",), ("A/C#",), ("Bm7",), ("G",), ("Em7",), ("Asus4", "A")]; cym(463.4, 465.4, .7); hit(465.4, .66); lead(465.4, b/4, "A4:3 F#4:1", .54, lp=380); line("horn", 465.4, b/4, "A4:3 F#4:1 | E4:4 | D4:2 E4:1 F#4:1", .50)
    for i, (x, y, c) in enumerate(changes(C, 0, 6, T, b)): l = [.58, .42, .42, .62, .70, .76, .80][i]; strings(x, y, c, l*.8, l*.86, l*.9, hi="F#5"); pad(x, y+.2, c, .40+.28*l, a=.8); bass(x, y, ROOTS(c), .34+.34*l, a=.4); choir(x, y, c, l*.5, l*.62, l*.62) if i != 1 and i != 2 else None; hits("timp", [(x, ROOTS(c, 2), 40+60*l)]) if i > 2 or i == 0 else None
    m = "D5:2 E5:1 F#5:1 | G5:3 F#5:1 | E5:2 A5:2"; line("vf", T+3*b, b/4, m, .72); line("horn", T+3*b, b/4, m, .70, tr=-12); lead(T+3*b, b/4, m, .70, lp=440); line("cf", T+3*b, b/4, "G3:2 B3:2 | E3:2 G3:2 | A3:2 C#4:2", .56); roll(475.8, 477.5, "G2", 16, 74); harp(T, b, [c[0] for c in C], per=16, lev=46, pat=(0, 1, 2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 4, 3, 2, 1)); sparkle(465.4, 489, "D", 110, .16)
def wasp():                                                                    # 489.6-509.6: the air of another world. From 496.8 a tone follows the real spectrum as it is drawn
    T, b = 489.6, 5.; CH = ["Em9", "Cmaj7#11", "Am9", "Bsus4"]
    for i, c in enumerate(CH): a = T+i*b; pad(a, a+b+.3, c, .44, a=1.4); hold("va", a, a+b, voicing(chord(c)[1], "G3", "E4", 2, PREV.get("va4")), .2, .26, .2); hold("vc", a, a+b, [ROOTS(c, 2)+(12 if ROOTS(c, 2) < 36 else 0)], .26, .3, .24); bass(a, a+b, ROOTS(c), .48, a=1.)
    arp(T, 509.0, [midi(x) for x in ("E4", "B4", "F#5", "B4", "G4", "B4")], .3125, .24, .24, 700, 760, acc=6); hits("timp", [(T+1.25*i, "E2", 24 if i % 4 else 34) for i in range(16)]); line("flute", 501.6, 1., "B5:2 A5:1 F#5:1 E5:3", .30)
    for i, n in enumerate(("E6", "G6", "B6", "D7", "F#7")): bell(499.15+i*.16, n, .30, -.4+.2*i, dec=2.6)
def drift():                                                                   # 509.6-525: the most distant galaxy known. Almost nothing left
    for a, b, s in ((509.4, 515.0, "Cmaj7#11"), (514.8, 520.4, "G"), (520.2, 525.4, "A7sus4")): pad(a, b, s, .36, a=2.); pad(a, b, s, .28, "B4", "E6", 3, GLASS, "glass", a=2.2); bass(a, b, ROOTS(s), .36, a=1.5); hold("vl1", a, b, [voicing(chord(s)[1], "F#5", "D6", 1)[0]], .10, .24, .14)
    hits("piano", [(511.4, "E5", 34), (513.0, "B4", 30), (516.4, "D5", 34), (518.0, "G5", 32), (521.6, "E5", 34), (523.0, "D5", 30), (524.0, "B4", 30)])
def still():                                                                   # 525.2-541.2: Hubble, Webb, Roman: the theme on one horn
    C = changes(A_CH, 0, 4, 525.2, 4.); line("horn", 525.2, 1., bars(A, 0, 4), .46); harp(525.2, 4., ["Dsus2", "F#m7", "G", "Asus4"], per=8, lev=42)
    for a, b, c in C: pad(a, b+.2, c, .44, a=.9); strings(a, b, c, .26, .32, .28, hi="D5"); bass(a, b, ROOTS(c), .42, a=.8)
    line("solo", 533.2, 1., "B5:2 D6:2 | D6:2 C#6:2", .26); sparkle(533, 541, "A", 30, .12)
def forge():                                                                   # 541.2-548.4: two dead stars; the gold they made
    pad(541.0, 545.7, "Dmb6", .46, a=1.5, swell=.8, swellp=.95); bass(541, 545.7, "D1", .6, a=1.5, swell=.6, swellp=.95); hold("trem", 542, 545.7, ["A4", "D5", "Bb4"], .05, .24, .6); roll(543.8, 545.7, "D2", 14, 100); cym(543.6, 545.7, .8); hit(545.7, 1.)
    pad(546.0, 551.4, "Bbmaj9", .58, a=.9); strings(546.2, 551.2, "Bbmaj9", .16, .46, .40, hi="A5"); bass(545.9, 551.2, "Bb1", .5, a=.6); choir(546.0, 551.2, "Bbmaj9", .14, .44, .36, hi="A5"); c = [n for n in range(midi("Bb4"), midi("Bb7")) if n % 12 in (10, 2, 5, 9, 0)]
    for i in range(70): x = (i/70)**1.5; bell(545.95+5.*x, c[int(np.clip(len(c)-1-len(c)*x*.8+jit(2.4), 0, len(c)-1))], .36*(1-.72*x), rs.uniform(-1, 1), dec=1.8)       # gold, falling
def ashes():                                                                   # 551-559.6
    for a, b, s, l in ((551.0, 554.0, "F/A", .42), (553.8, 556.8, "Gm9", .36), (556.6, 559.8, "A7sus4", .34)): pad(a, b, s, l+.10, a=.9); strings(a, b, s, l*.8, l*.9, l*.8, hi="A5"); bass(a, b, ROOTS(s), l+.06, a=.8); harp(a, 2.8, [s], per=8, lev=38)
    line("horn", 551.2, .7, "C5:2 A4:2 | Bb4:2 D5:2 | D5:4", .38)
def last():                                                                    # 559.6-566.8: the observatory again
    bass(559.4, 568, "D2", .42, a=1., r=2.); bass(559.4, 568, "D1", .3, a=1., r=2, lp=90); pad(559.6, 566.9, "Dadd9", .40, a=1.6); pad(560, 566.6, "Dadd9", .22, "D5", "E6", 3, GLASS, "glass"); hold("vl1", 559.8, 566.6, ["A5"], .06, .24, .16)
    for t, n, v in ((563.9, "D5", .30), (565.0, "G5", .30), (565.6, "F#5", .30), (566.3, "A5", .42)): bell(t, n, v, rs.uniform(-.4, .4), dec=3.)
def credits():                                                                 # 566.8-600: the theme, whole
    T, s = 566.8, .95; b = 4*s; C = changes(A_CH, 0, 8, T, b); m = bars(A, 0, 8); line("cello", T, s, bars(A, 0, 4), .54, tr=-12); line("horn", T+4*b, s, bars(A, 4, 8), .56); line("vf", T+4*b, s, bars(A, 4, 8), .56, tr=12); lead(T+4*b, s, bars(A, 4, 8), .52, lp=370); line("vl1", T+2*b, s, bars(A_DESC, 2, 8), .40); line("cf", T+4*b, s, bars(A_CEL, 4, 8), .42)
    for i, (x, y, c) in enumerate(C): l = min(.36+.045*i, .62); y2 = y+(5.4 if i == len(C)-1 else 0); strings(x, y2, c, l*.72, l*.8, l*.78 if y2 == y else .02, hi="D5"); pad(x, y2, c, .38+.2*l, a=.8); bass(x, y2, ROOTS(c), .36+.2*l, a=.5); choir(x, y2, c, l*.5, l*.6, l*.58 if y2 == y else .02) if i > 4 else None
    harp(T, b, [c[0] for c in A_CH], per=8, lev=44); hits("timp", [(T+4*b, "B2", 54), (T+5*b, "G2", 50), (T+6*b, "E2", 50), (T+7*b, "D2", 64)]); cym(T+3.4*b, T+4*b, .4); hit(T+7*b, .35); sparkle(T+4*b, 599, "D", 80, .15, shape=lambda x: 1-.7*x)
    for t, n in ((594.6, "D6"), (595.6, "G6"), (596.2, "F#6"), (596.9, "A6")): bell(t, n, .26, rs.uniform(-.5, .5), dec=3.)
# ================================================================ made sounds: drums, cymbals, and the ones driven by data
EV = []
def hit(t, l): EV.append(("hit", t, l))
def boom(t, l, f=48): EV.append(("boom", t, l, f))
def cym(t0, t1, l): EV.append(("cym", t0, t1, l))
def put(o, t, x, gl=1., gr=None):
    i = int(t*SR); n = min(x.shape[-1], o.shape[1]-i)
    if n > 0: y = x if x.ndim == 2 else np.stack([x*gl, x*(gl if gr is None else gr)]); o[:, i:i+n] += y[:, :n].astype(np.float32)
def drums():
    from scipy.signal import butter, sosfiltfilt, sosfilt
    o = np.zeros((2, NS), np.float32); r = np.random.RandomState(5); bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
    def boom_(l, f, n=5.5): t = np.arange(int(n*SR))/SR; ph = 2*np.pi*np.cumsum(f*(1+1.3*np.exp(-t/.045)))/SR; return l*(np.sin(ph)*np.exp(-t/1.25)*.62+bp(r.randn(len(t)), 40, 190)*np.exp(-t/.42)*.9)*(1-np.exp(-t/.004))
    def gong(l, n=11.):
        t = np.arange(int(n*SR))/SR; y = np.zeros((2, len(t)))
        for k in range(110): f = 58*(1+k*.47)**1.18*(1+.03*r.randn()); a = 1/(1+k*.055); tau = 4.6/(1+f/900); on = .02+.55*min(f/3000, 1); e = np.exp(-t/tau)*(1-np.exp(-t/on)); y[k % 2] += a*e*np.sin(2*np.pi*f*t+r.rand()*6.28); y[1-k % 2] += .55*a*e*np.sin(2*np.pi*f*1.0012*t+r.rand()*6.28)
        return y*l*.034
    for e in EV:
        if e[0] == "hit": put(o, e[1], boom_(.60*e[2], 46)); put(o, e[1], gong(e[2]*.62)); t = np.arange(int(4.5*SR))/SR; y = np.stack([bp(r.randn(len(t)), 2600, 15000)*np.exp(-t/1.15) for _ in range(2)]); put(o, e[1], y*.055*e[2])
        elif e[0] == "boom": put(o, e[1], boom_(.55*e[2], e[3]))
        else:       # a cymbal swell: noise that brightens as it grows
            t0, t1, l = e[1:]; n = int((t1-t0+3.2)*SR); t = np.arange(n)/SR; T = t1-t0; up = np.clip(t/T, 0, 1); a = np.where(t < T, up**2.6, np.exp(-(t-T)/1.0)); y = np.stack([bp(r.randn(n), 900, 5000)*a*.45*(1-.3*up)+bp(r.randn(n), 4200, 15000)*a*up for _ in range(2)]); put(o, t0, y*.085*l)
    return o
def tones():
    """Three sounds drawn from the picture: the stretched light, the spectrum of WASP-39 b, and the last seconds of two neutron stars."""
    o = np.zeros((2, NS), np.float32); sm = lambda a, b, x: (lambda q: q*q*(3-2*q))(np.clip((x-a)/(b-a), 0, 1)); s5 = lambda a, b, x: (lambda q: q*q*q*(q*(q*6-15)+10))(np.clip((x-a)/(b-a), 0, 1)); r = np.random.RandomState(8)
    def voice(t0, f, a, harm=7, tilt=1.7, det=(-5, 0, 6)):
        for j, d in enumerate(det):
            ph = 2*np.pi*np.cumsum(f*2**((d+2.5*np.sin(2*np.pi*(.11+.05*j)*np.arange(len(f))/SR+j))/1200))/SR; y = sum(np.sin(k*ph)/k**tilt*np.clip((9000-k*f)/3000, 0, 1) for k in range(1, harm+1)); p = (j-1)*.6; put(o, t0, a*y*.33, math.cos((p+1)*math.pi/4), math.sin((p+1)*math.pi/4))
    # light, stretched: the same formula as the drawing (act3.stretch), wavelength relative to the violet end
    u = np.arange(int(24*SR))/SR; head = sm(-1., 9.5, u)*1.12; sh = 1.05*sm(8.5, 21., u); q = np.minimum(head, 1.); ratio = np.exp((1.02*q+.02)*(1+.35*sh)+sh*.62); f = hz("E6")/ratio*math.exp(.02); a = .085*sm(.2, 2.2, u)*(1-sm(20.5, 23.6, u))*(f/hz("E6"))**-.30; voice(316.4, f, a)
    # the spectrum: how much starlight each colour loses, as a pitch
    try:
        import os; w = np.load(SCR+"/tex/wasp.npz", allow_pickle=True); m = w["model"]; m = m[(m[:, 0] > 2.98) & (m[:, 0] < 5.40)]; u = np.arange(int(8*SR))/SR+7.6; rv = s5(8.2, 12.6, u); v = np.interp(2.98+rv*(5.40-2.98), m[:, 0], m[:, 1]); lo, hi = np.percentile(m[:, 1], [8, 99.8]); f = hz("E4")*2**(np.clip((v-lo)/(hi-lo), -.2, 1.05)*19/12); f = np.exp(np.convolve(np.log(np.pad(f, 1200, "edge")), np.hanning(2401)/np.hanning(2401).sum(), "valid")); a = .065*sm(8.1, 8.9, u)*(1-sm(12.6, 14.4, u)); voice(488.6+7.6, f, a, 5, 1.9)
    except Exception as e: print("spectrum tone skipped:", e)
    # the inspiral: gravitational-wave pitch climbs as (time left)^(-3/8)
    n = int(4.7*SR); t = np.arange(n)/SR; left = np.maximum(4.7-t, .0016); f = 34*(left/4.7)**(-3/8)*1.; f = np.minimum(f*1.25, 900); a = .15*sm(0, 1.6, t)*(.35+.65*(left/4.7)**-.12)*np.clip(left/.012, 0, 1); voice(541.0, f, a, 6, 1.5, (-3, 0, 3)); return o
CUES = [night, ocean_of_air, title, launch, release, flaw, repair, focus, giants, pillars, cosmos, deepfield, stretch, ariane, farewell, unfold, gold, smacs, pillars2, cliffs, wasp, drift, still, forge, ashes, last, credits]
def build(only=None):
    for c in CUES:
        if not only or c.__name__ in only: c()
    for k, p in PARTS.items():
        if p.expr:
            v = np.clip(CUR[k]*127, 0, 127).astype(int); last = -1
            for i, x in enumerate(v):
                if x != last: p.ev.append((i/RATE, 0, bytes([0xB0, p.cc, int(x)]))); last = x
        if k == "kit": pass
STEMS = dict(strings=("vl1", "vl2", "va", "vc", "cb", "vf", "cf", "trem"), solo=("solo", "cello", "flute", "oboe", "cor", "clar", "horn"), brass=("tpt", "tbn", "tuba"), choir=("aah", "ooh"), pluck=("pizz", "harp", "cel", "piano", "glock", "tub"), timp=("timp",))
def main():
    import time; t = time.time(); build(sys.argv[2].split(",") if len(sys.argv) > 2 else None); out = WORK+"/stems"; os.makedirs(out, exist_ok=True); rep = {}
    def save(k, x): np.save(f"{out}/{k}.npy", x.astype(np.float32)); rep[k] = (float(np.abs(x).max()), float(np.sqrt((x**2).mean())))
    for k, names in STEMS.items():
        x = np.zeros((2, NS), np.float32)
        for n in names:
            if n in PARTS: x += PARTS[n].render()
        save(k, x)
    for i, k in enumerate(("pad", "glass", "lead", "lead2", "arp", "bass")):
        x = render_notes(SYN[k], seed=i+1) if SYN[k] else np.zeros((2, NS), np.float32); save(k, ensemble(x) if k == "pad" else x)
    for k in ("bell", "dust", "gal"): save(k, render_bells(BELLS[k]) if BELLS[k] else np.zeros((2, NS), np.float32))
    save("drums", drums()); save("tones", tones()); print(f"{time.time()-t:.0f}s"); [print(f"{k:8s} peak {a:.3f} rms {b:.4f}") for k, (a, b) in rep.items()]
if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "render": main()
