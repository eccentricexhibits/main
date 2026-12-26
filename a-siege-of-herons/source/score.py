"""Notation layer: a tiny text language for melodies, chords and drum grids on a shared beat line.

Melody tokens:   E4:2      pitch, length in units (default unit = a sixteenth)
                 E4+A4+D5  chord          r:3   rest
  suffixes       !  accent    ,  ghost    '  staccato    _  slurred from the previous note    -  full length    ~  wide vibrato
                 {bend/0/0/.2/1}  pitch path (seconds/semitones)   {from/-2}  slide in from two semitones below
"""
import bisect, re
from collections import defaultdict

_N = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def P(s):
    if not isinstance(s, str): return s
    m = re.fullmatch(r'([A-G])([#b]*)(-?\d)', s)
    if not m: raise ValueError('bad pitch ' + s)
    return 12 * (int(m[3]) + 1) + _N[m[1]] + m[2].count('#') - m[2].count('b')


def num(s):
    if '/' in s:
        a, b = s.split('/'); return float(a) / float(b)
    return float(s)


class Ev:
    __slots__ = ('b', 'd', 'p', 'v', 'x')

    def __init__(self, b, d, p, v, **x): self.b, self.d, self.p, self.v, self.x = b, d, p, v, x


_TOK = re.compile(r"^(r|[A-G][#b]*-?\d(?:\+[A-G][#b]*-?\d)*)(?::([\d.]+(?:/[\d.]+)?))?([!,'_~-]*)((?:\{[^}]*\})*)$")
VIB = {'~': (0.34, 5.7, 0.16)}


def parse(text):
    """-> list of (pitches or None, units, flags, opts)"""
    out = []
    for tok in text.replace('|', ' ').split():
        m = _TOK.match(tok)
        if not m: raise ValueError('bad token ' + tok)
        ps = None if m[1] == 'r' else [P(x) for x in m[1].split('+')]
        opts = {}
        for o in re.findall(r'\{([^}]*)\}', m[4] or ''):
            k, *a = o.split('/')
            if k == 'bend': f = [float(z) for z in a]; opts['bend'] = list(zip(f[0::2], f[1::2]))
            elif k in ('vib', 'swell'): opts[k] = tuple(float(z) for z in a)
            elif not a: opts[k] = True
            else: opts[k] = float(a[0])
        out.append((ps, num(m[2]) if m[2] else 1.0, m[3], opts))
    return out


GRID = {'x': 92, 'X': 118, 'o': 72, '-': 36, 'g': 26, 'm': 54}
for _i in range(1, 10): GRID[str(_i)] = 13 * _i + 6


class Score:
    def __init__(self):
        self._tb = None; self.tr = defaultdict(list); self.tempo = [(0.0, 120.0)]; self.marks = []; self.ctl = defaultdict(list); self.end = 0.0

    def set_tempo(self, b, bpm):
        self._tb = None
        self.tempo = [t for t in self.tempo if abs(t[0] - b) > 1e-9] + [(b, bpm)]; self.tempo.sort()

    def ramp(self, b0, b1, bpm0, bpm1, step=0.5):
        n = max(1, int(round((b1 - b0) / step)))
        for i in range(n): self.set_tempo(b0 + (b1 - b0) * i / n, bpm0 + (bpm1 - bpm0) * (i + 0.5) / n)
        self.set_tempo(b1, bpm1)

    def time(self, b):
        if self._tb is None:
            t = 0.0; self._tb = ([], [], [])
            for i, (tb, bpm) in enumerate(self.tempo):
                if i: t += (tb - self.tempo[i - 1][0]) * 60.0 / self.tempo[i - 1][1]
                self._tb[0].append(tb); self._tb[1].append(t); self._tb[2].append(60.0 / bpm)
        i = max(0, bisect.bisect_right(self._tb[0], b) - 1)
        return self._tb[1][i] + (b - self._tb[0][i]) * self._tb[2][i]


class Sec:
    """A stretch of music with its own origin; beats are local quarter notes."""

    def __init__(self, sc, name, start, bpm, swing=None, bar=4.0, scale=1.0):
        self.sc, self.name, self.o, self.bpm, self.swing, self.bar, self.scale = sc, name, start, bpm, swing, bar, scale
        if bpm: sc.set_tempo(start, bpm)
        if name: sc.marks.append((start, name))

    def w(self, b, straight=False):
        """apply swing, shift to the global beat line"""
        if self.swing and not straight:
            i = int(b // 1); f = b - i; s = self.swing
            f = f / 0.5 * s if f < 0.5 else s + (f - 0.5) / 0.5 * (1 - s)
            b = i + f
        return self.o + b * self.scale

    def add(self, track, b, d, p, v, st=False, **x):
        a, e = self.w(b, st), self.w(b + d, st)
        self.sc.tr[track].append(Ev(a, max(0.01, e - a), P(p), v, **x)); self.sc.end = max(self.sc.end, e)

    def m(self, tracks, b, text, u=0.25, v=90, tr=0, gate=0.92, st=False, **x):
        """write a melodic line to one or more tracks; returns the beat after the last token"""
        if isinstance(tracks, str): tracks = [tracks]
        for ps, n, fl, op in parse(text):
            d = n * u
            if ps is not None:
                vv = v + 18 * fl.count('!') - 30 * fl.count(','); g = 0.42 if "'" in fl else (1.0 if '-' in fl else gate)
                o = dict(x); o.update(op)
                if '_' in fl: o['leg'] = True
                if '~' in fl: o['vib'] = VIB['~']
                for t in tracks:
                    tt, off, vm = (t if isinstance(t, tuple) else (t, 0, 1.0)) if not (isinstance(t, tuple) and len(t) == 2) else (t[0], t[1], 1.0)
                    for p in ps: self.add(tt, b, d * g, p + tr + off, min(127, max(4, vv * vm)), st, **o)
            b += d
        return b

    def ch(self, tracks, b, d, ps, v=80, st=False, **x):
        if isinstance(tracks, str): tracks = [tracks]
        if isinstance(ps, str): ps = [P(q) for q in ps.split()]
        for t in tracks:
            for p in ps: self.add(t, b, d, p, v, st, **x)

    def drum(self, b, grid, u=0.25, v=1.0, st=False, rep=1):
        """grid: one line per drum: 'k |x...|x...|'"""
        L = 0
        for ln in grid.strip().splitlines():
            ln = ln.strip()
            if not ln: continue
            k, row = ln.split(None, 1); row = row.replace('|', '').replace(' ', ''); L = max(L, len(row))
            for r in range(rep):
                for i, c in enumerate(row):
                    if c == '.': continue
                    if c == 'f':                                      # flam
                        self.hit(b + (r * len(row) + i) * u - 0.055, k, 52 * v, st); self.hit(b + (r * len(row) + i) * u, k, 112 * v, st); continue
                    if c == 'z':                                      # two thirty-seconds
                        for q in (0, 0.5): self.hit(b + (r * len(row) + i + q) * u, k, (70 + 16 * q) * v, st)
                        continue
                    if c == 'b':                                      # ride bell inside a ride row
                        self.hit(b + (r * len(row) + i) * u, 'b', 88 * v, st); continue
                    self.hit(b + (r * len(row) + i) * u, k, GRID[c] * v, st)
        return b + L * u * rep

    def hit(self, b, k, v=95, st=False):
        self.sc.tr['drums'].append(Ev(self.w(b, st), 0.1, 0, max(4, min(127, v)), k=k))

    def hits(self, b, text, u=0.25, v=95, st=False):
        """drum phrase: 'k s tt:2 r ...' one token per step"""
        for tok in text.split():
            m = re.match(r"^([A-Za-z+]+)(?::([\d./]+))?([!,]*)$", tok); n = num(m[2]) if m[2] else 1.0
            if m[1] != 'rest':
                for k in m[1].split('+'): self.hit(b, k, v + 20 * m[3].count('!') - 38 * m[3].count(','), st)
            b += n * u
        return b

    def ctl(self, name, *pts):
        """automation points (beat, value)"""
        for b, val in pts: self.sc.ctl[name].append((self.o + b * self.scale, val))
