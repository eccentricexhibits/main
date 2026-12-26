"""Turns lists of notes (times in seconds) into mono/stereo audio, one player per kind of instrument."""
import math, os, glob, subprocess, tempfile
import numpy as np
from . import kernels as K, fx
from .sf2 import SF2

SR, HOP = K.SR, K.HOP
BANKS = os.path.join(os.environ.get('SF2', '/usr/share/sounds/sf2'), '')
SOUNDS = os.environ.get('SOUNDS', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sounds'))      # filled by get_sounds.sh
_sf = {}


def sf(name):
    if name not in _sf: _sf[name] = SF2(BANKS + name + '.sf2')
    return _sf[name]


class N:
    """One note. t,d seconds; p midi pitch (may be fractional); v 0..127; anything else is articulation."""
    __slots__ = ('t', 'd', 'p', 'v', 'x')

    def __init__(self, t, d, p, v=90, **x):
        self.t, self.d, self.p, self.v, self.x = t, d, p, v, x

    def g(self, k, dflt=None): return self.x.get(k, dflt)


_CAL_FILE = os.path.join(os.path.dirname(__file__), 'calibration.json')
CAL = {}
if os.path.exists(_CAL_FILE):
    import json
    CAL = json.load(open(_CAL_FILE))


def cal(bank, prog, z):
    """Measured tuning error (semitones) of a sample zone, to be subtracted."""
    return CAL.get(f"{bank}|{prog[0]}:{prog[1]}|{z['key'][0]}", 0.0)


def hz(p): return 440.0 * 2 ** ((np.asarray(p, float) - 69) / 12)


def regions(notes, tail, gap=1.0):
    """Split a part into independent stretches separated by silence."""
    out = []; cur = []; end = -1e9
    for n in sorted(notes, key=lambda n: n.t):
        if cur and n.t > end + tail + gap: out.append(cur); cur = []
        cur.append(n); end = max(end, n.t + n.d) if len(cur) > 1 else n.t + n.d
    if cur: out.append(cur)
    return out


def pitch_points(n, vib_default=None):
    """Pitch offset curve (semitones) for a note as a function returning offsets at times (s) from its start."""
    pts = n.g('bend')                     # [(sec, semis), ...] relative to n.p
    vib = n.g('vib', vib_default)         # (depth semis, rate, delay)
    def f(tt):
        y = np.zeros_like(tt)
        if pts:
            y += np.interp(tt, [a for a, _ in pts], [b for _, b in pts])
        if vib and vib[0] > 0 and n.d > vib[2]:
            ramp = np.clip((tt - vib[2]) / max(0.12, 0.35 * (n.d - vib[2])), 0, 1)
            y += vib[0] * ramp * np.sin(2 * np.pi * vib[1] * (tt - vib[2]) * (1 + 0.03 * np.sin(2 * np.pi * 0.9 * tt)))
        return y
    return f


# ================================================================= sampled instruments
def sample_note(out, z, src, pos, dur, p, v, gain, env=None, pitch=None, lp=None, off=0, rel=0.12, attack=0.0, amp_mod=None, tune=0.0, ring=False):
    """Render one zone into mono buffer out. dur seconds until release; ring=True ignores note-off."""
    tot = (len(src) / z['rate'] * 1.6 if ring else dur + rel)
    m = max(2, int(tot * SR / HOP) + 2)
    tt = np.arange(m) * HOP / SR
    semis = (p - z['root']) * z['scale'] + z['tune'] / 100.0 + tune
    if pitch is not None: semis = semis + pitch(tt)
    rate = np.broadcast_to(2 ** (np.asarray(semis) / 12) * z['rate'] / SR, (m,)).astype(np.float64)
    a = np.full(m, gain, float)
    if attack > 0: a *= np.clip(tt / attack, 0, 1) ** 1.2
    if env is not None: a *= env(tt)
    if amp_mod is not None: a *= amp_mod(tt)
    if not ring: a *= np.where(tt < dur, 1.0, np.exp(-np.maximum(tt - dur, 0) * 5.0 / rel))
    a[-1] = 0.0
    if lp is None: lpc = np.ones(m)
    else: lpc = 1 - np.exp(-2 * np.pi * np.minimum(np.broadcast_to(lp(tt) if callable(lp) else lp, (m,)), 20000) / SR)
    K.play_sample(out, pos, src, rate, a, lpc.astype(np.float64), bool(z['loop']) and not ring, z['ls'] - z['start'], z['le'] - z['start'], float(off), K.SINC)


_src = {}


def zone_src(bank, z):
    k = (bank, z['start'], z['end'])
    if k not in _src: _src[k] = sf(bank).data(z).astype(np.float64)
    return _src[k]


def pick_zone(bank, prog, p, v, side=None, layer=None):
    zs = sf(bank).pick(prog[0], prog[1], int(round(min(max(p, 0), 127))), int(min(max(v, 1), 127)))
    if side is not None:
        s = [z for z in zs if z['stype'] == side]; zs = s or zs
    return zs[0] if zs else None


WINDS = {
    'soprano': ('MuseScore_General_Full', (0, 64), 1.00), 'alto': ('MuseScore_General_Full', (0, 65), 1.0),
    'tenor': ('MuseScore_General_Full', (0, 66), 1.0), 'bari': ('MuseScore_General_Full', (0, 67), 1.0),
    'trumpet': ('MuseScore_General_Full', (0, 56), 1.0), 'trombone': ('MuseScore_General_Full', (0, 57), 1.0),
    'clarinet': ('MuseScore_General_Full', (0, 71), 1.0), 'bassoon': ('MuseScore_General_Full', (0, 70), 1.0),
    'flute': ('MuseScore_General_Full', (0, 73), 1.0), 'horn': ('MuseScore_General_Full', (0, 60), 1.0),
}


def winds(notes, total, inst, seed=1, detune=0.0, time_jit=0.006, bright=1.0, vib=(0.16, 5.3, 0.28), sax=True):
    """Monophonic wind player with slurs, scoops, falls, growl and velocity-dependent brightness."""
    bank, prog, g0 = WINDS[inst]; rng = np.random.default_rng(seed)
    out = np.zeros(int(total * SR) + SR); ns = sorted(notes, key=lambda n: n.t)
    drift = 0.0
    for i, n in enumerate(ns):
        z = pick_zone(bank, prog, n.p, 100)
        if z is None: continue
        src = zone_src(bank, z); pv = ns[i - 1] if i else None; nx = ns[i + 1] if i + 1 < len(ns) else None
        slur = bool(n.g('leg')) and pv is not None and abs(pv.t + pv.d - n.t) < 0.06
        slur_out = nx is not None and bool(nx.g('leg')) and abs(n.t + n.d - nx.t) < 0.06
        drift = 0.6 * drift + rng.normal(0, 0.03)
        t0 = n.t + (0 if slur else rng.normal(0, time_jit)); vel = np.clip(n.v / 127.0, 0.05, 1)
        base = pitch_points(n, vib)
        scoop = n.g('scoop', 0.0 if slur else (0.25 if rng.random() < 0.35 and n.d > 0.15 else 0.06)); fall = n.g('fall', 0.0)
        frm = (pv.p - n.p) if slur else 0.0
        def pit(tt, base=base, scoop=scoop, frm=frm, fall=fall, d=n.d, dr=drift):
            y = base(tt) + detune + dr - scoop * np.exp(-tt / 0.035)
            if frm: y += np.clip(frm, -3, 3) * np.clip(1 - tt / 0.028, 0, 1) ** 1.5
            if fall: y -= fall * np.clip((tt - max(0.04, d - 0.16)) / 0.22, 0, 1) ** 1.6
            return y
        sw = n.g('swell')                                            # (start level, peak level) for long notes
        gr = n.g('growl', 0.0); r1, r2 = rng.uniform(62, 88), rng.uniform(0, 6)
        def ev(tt, d=n.d, sw=sw, gr=gr):
            e = 1.0 - 0.18 * np.clip(tt / 0.5, 0, 1)
            if sw: e = e * np.interp(tt / max(d, 1e-3), [0, 1], sw)
            if n.d > 0.4: e = e * (1 + 0.05 * np.clip((tt - 0.3) / 0.4, 0, 1) * np.sin(2 * np.pi * vib[1] * (tt - 0.3)))
            if gr: e = e * (1 - gr * 0.5 * (1 + np.sin(2 * np.pi * r1 * tt + r2 + 2.0 * np.sin(2 * np.pi * 9 * tt))))
            return e
        br = bright * (900 + 6500 * vel ** 1.6)
        lp = (lambda tt, br=br, sw=sw, d=n.d: br * np.interp(tt / max(d, 1e-3), [0, 1], sw) if sw else np.full(len(tt), br))
        gain = g0 * (0.10 + 0.90 * vel ** 1.7) * 10 ** (-z['atten'] / 200)
        off = int((0.085 if slur else 0.012) * z['rate']); off = min(off, max(0, (z['ls'] - z['start']) - 10))
        sample_note(out, z, src, int(t0 * SR), n.d * (0.985 if slur_out else 1), n.p, n.v, gain, env=ev, pitch=pit, lp=lp, off=off, tune=-cal(bank, prog, z),
                    rel=0.035 if slur_out else n.g('rel', 0.07), attack=0.020 if slur else 0.006)
    return out[:int(total * SR)]


_sal = None


def _salamander():
    global _sal
    if _sal is None:
        import soundfile as s
        names = {'C': 0, 'D#': 3, 'F#': 6, 'A': 9}; _sal = {}
        root = os.path.join(SOUNDS, 'salamander')
        for f in glob.glob(root + '/v*/package/audio/*.ogg'):
            b = os.path.basename(f)[:-4]; nm, vl = b.split('v'); note, octv = nm[:-1], int(nm[-1])
            _sal[(int(vl), 12 * (octv + 1) + names[note])] = f
    return _sal


_salcache = {}


def _sal_src(vl, root):
    import soundfile as s
    k = (vl, root)
    if k not in _salcache:
        x, r = s.read(_salamander()[k], dtype='float32', always_2d=True); _salcache[k] = (x.astype(np.float64), r)
    return _salcache[k]


def piano(notes, total, seed=2, bright=1.0):
    """Salamander grand, stereo."""
    rng = np.random.default_rng(seed); n = int(total * SR) + SR; L, R = np.zeros(n), np.zeros(n)
    idx = _salamander(); vls = sorted({k[0] for k in idx}); roots = sorted({k[1] for k in idx})
    tgt = {2: 22, 5: 48, 8: 72, 11: 94, 14: 114}
    for q in notes:
        v = float(np.clip(q.v + rng.normal(0, 2), 5, 127))
        vl = min(vls, key=lambda a: abs(tgt.get(a, a * 8) - v)); root = min(roots, key=lambda r: abs(r - q.p))
        x, rate = _sal_src(vl, root)
        z = dict(rate=rate, root=root, scale=1.0, tune=0.0, loop=False, ls=0, le=len(x), start=0)
        g = 10 ** ((v - tgt.get(vl, vl * 8)) / 127 * 14 / 20) * (0.35 + 0.65 * v / 127)
        t0 = int((q.t + rng.normal(0, 0.004)) * SR); d = max(q.d, 0.06); rel = 0.9 if q.g('ped') else 0.16
        for buf, ch in ((L, 0), (R, 1)):
            sample_note(buf, z, x[:, ch], t0, d, q.p, v, g, rel=rel, lp=18000 * bright)
    return np.stack([L, R], 1)[:int(total * SR)]


def upright(notes, total, seed=6):
    """Double bass from samples: slightly behind the beat, small slides between neighbouring notes."""
    rng = np.random.default_rng(seed); n = int(total * SR) + SR; out = np.zeros(n); prev = None
    for q in sorted(notes, key=lambda q: q.t):
        z = pick_zone('FluidR3_GM', (0, 32), q.p, 100)
        v = float(np.clip(q.v + rng.normal(0, 5), 20, 127)); frm = 0.0
        if prev is not None and 0 < abs(prev.p - q.p) <= 2 and q.t - (prev.t + prev.d) < 0.05 and rng.random() < 0.4: frm = (prev.p - q.p) * 0.6
        pit = (lambda tt, frm=frm: frm * np.clip(1 - tt / 0.05, 0, 1) - 0.06 * np.exp(-tt / 0.02))
        env = lambda tt: np.exp(-tt * 0.9)
        sample_note(out, z, zone_src('FluidR3_GM', z), int((q.t + 0.006 + rng.normal(0, 0.004)) * SR), q.d, q.p, v, 0.2 + 0.8 * (v / 127) ** 1.5, env=env, pitch=pit, rel=0.07, lp=900 + 4200 * (v / 127) ** 2)
        if rng.random() < 0.8: sample_note(out, z, zone_src('FluidR3_GM', z), int((q.t + 0.002) * SR), 0.018, q.p + 24, 60, 0.05, rel=0.02, lp=2500)
        prev = q
    return out[:int(total * SR)]


def mallet(notes, total, inst='marimba', seed=3, jit=0.004):
    bank = 'FluidR3_GM'; prog = {'marimba': (0, 12), 'xylo': (0, 13), 'glock': (0, 9), 'timpani': (0, 47), 'temple': (1, 115), 'wood': (0, 115)}[inst]
    if inst == 'temple': bank = 'MuseScore_General_Full'
    rng = np.random.default_rng(seed); n = int(total * SR) + SR; L, R = np.zeros(n), np.zeros(n)
    for q in notes:
        v = float(np.clip(q.v + rng.normal(0, 4), 8, 127)); pos = int((q.t + rng.normal(0, jit)) * SR)
        for side, buf in ((4, L), (2, R)):
            z = pick_zone(bank, prog, q.p, v, side)
            if z is None: continue
            env = (lambda tt: np.exp(-tt * 3.2)) if inst == 'glock' else None
            sample_note(buf, z, zone_src(bank, z), pos, q.d if inst == 'glock' else 1.0, q.p, v, (0.12 + 0.88 * (v / 127) ** 1.8), rel=1.6 if inst == 'glock' else 0.3,
                        lp=1800 + 15000 * (v / 127) ** 1.5, ring=inst != 'glock', env=env, tune=rng.normal(0, 0.015) - cal(bank, prog, z))
    return np.stack([L, R], 1)[:int(total * SR)]


def modal(notes, total, inst='vibes', seed=4, motor=5.2):
    """Vibraphone and tubular bells as sums of decaying partials."""
    rng = np.random.default_rng(seed); n = int(total * SR) + 2 * SR; out = np.zeros((n, 2))
    P = {'vibes': [(1, 1.0, 5.5), (3.98, 0.34, 1.6), (9.9, 0.16, 0.35), (16.8, 0.07, 0.14)],
         'bells': [(0.5, 0.10, 6), (1.0, 0.55, 5.5), (1.51, 0.75, 4.6), (2.0, 1.0, 4.2), (2.76, 0.62, 3.0), (3.42, 0.35, 2.2), (4.18, 0.3, 1.6), (5.4, 0.18, 1.0), (6.8, 0.10, 0.6)]}[inst]
    for q in notes:
        v = np.clip(q.v / 127 + rng.normal(0, 0.02), 0.05, 1); f0 = hz(q.p); t0 = int((q.t + rng.normal(0, 0.004)) * SR)
        ln = min(q.d + 0.5 if inst == 'vibes' and not q.g('ped') else 6.0, 6.0); m = int(ln * SR); tt = np.arange(m) / SR; y = np.zeros(m)
        for r, a, dec in P:
            f = f0 * r
            if f > 17000: continue
            dc = dec * (440 / max(f0, 110)) ** 0.35 if inst == 'vibes' else dec
            y += a * (v ** (0.6 + 0.25 * r) if r > 1 else v) * np.exp(-tt * 6.9 / dc) * np.sin(2 * np.pi * f * tt + rng.uniform(0, 0.4))
        y += 0.10 * v ** 2 * np.exp(-tt * 380) * rng.standard_normal(m)
        y *= np.minimum(1, tt / 0.0012)
        if inst == 'vibes' and not q.g('ped'): y *= np.where(tt < q.d, 1, np.exp(-(tt - q.d) * 14))
        y *= np.minimum(1, (ln - tt) / 0.05)
        if t0 < 0 or t0 >= n: continue
        e = min(n, t0 + m); w = np.arange(t0, e) / SR
        if inst == 'vibes':
            tr = np.sin(2 * np.pi * motor * w)
            out[t0:e, 0] += y[:e - t0] * (0.80 + 0.20 * tr); out[t0:e, 1] += y[:e - t0] * (0.80 - 0.16 * tr)
        else: out[t0:e] += y[:e - t0, None]
    return out[:int(total * SR)] * 0.4


# ---------------------------------------------------------------- drums
DR = dict(k=36, x=37, s=38, clap=39, S=40, f=41, h=42, F=43, p=44, t=45, o=46, T=47, O=48, c=49, cx=50, r=51, rx=52, b=53, tam=54, spl=55, cow=56,
          C=57, Cx=58, R=59, G=60, mar=61)
GROUP = {}
for _k in ('k',): GROUP[_k] = 'kick'
for _k in ('s', 'S', 'x', 'clap'): GROUP[_k] = 'snare'
for _k in ('f', 'F', 't', 'T', 'tt', 'ff'): GROUP[_k] = 'toms'
for _k in ('h', 'p', 'o', 'O'): GROUP[_k] = 'hats'
for _k in ('c', 'cx', 'r', 'rx', 'b', 'spl', 'C', 'Cx', 'R', 'G', 'gong'): GROUP[_k] = 'cym'
for _k in ('tam', 'cow', 'mar'): GROUP[_k] = 'perc'
CHOKE = {'h': ('h', 'p', 'o'), 'p': ('h', 'p', 'o'), 'o': ('h', 'p', 'o'), 'O': ('h', 'p', 'o'), 'c': ('cx',), 'C': ('Cx',), 'r': ('rx',), 'R': ('rx',)}      # what a hand or foot would stop
LEAN = {'kick': 0.000, 'snare': 0.005, 'toms': 0.003, 'hats': -0.002, 'cym': -0.002, 'perc': 0.002}      # seconds: a snare that sits back a hair


def drums(hits, total, kit='Red_Zeppelin_4_LV2', group='kick', seed=5):
    """hits: N with x['k'] = drum key; renders only the requested group. Returns stereo."""
    rng = np.random.default_rng(seed + sum(map(ord, group))); n = int(total * SR) + 2 * SR; L, R = np.zeros(n), np.zeros(n)
    hs = sorted(hits, key=lambda h: h.t)
    for i, h in enumerate(hs):
        k = h.x['k']
        if GROUP[k] != group: continue
        semi = 0.0; kk = k
        if k == 'tt': kk, semi = 't', 4.5           # small rack tom
        if k == 'ff': kk, semi = 'f', -3.5          # deep floor tom
        if k == 'gong': kk, semi = 'G', -17.0
        v = float(np.clip(h.v + rng.normal(0, 3.0), 4, 127))
        zs = sf(kit).pick(0, 0, DR[kk], int(v))
        if not zs: continue
        z = zs[0]; src = zone_src(kit, z)
        end = None
        if k in CHOKE:
            for h2 in hs[i + 1:i + 60]:
                if h2.x['k'] in CHOKE[k] and h2.t > h.t + 0.01:
                    end = h2.t - h.t; break
        vr = z['vel']; inlayer = (v - vr[0]) / max(1, vr[1] - vr[0])
        g = 10 ** ((-26 * (1 - v / 127)) / 20)
        pn = z['pan'] * 2; a = (np.clip(pn, -1, 1) + 1) * math.pi / 4
        pos = int((h.t + LEAN[group] + float(np.clip(rng.normal(0, 0.0035), -0.008, 0.008))) * SR); tune = semi + rng.normal(0, 0.05)
        kw = dict(tune=tune, lp=22000 if k != 'gong' else 5200, ring=end is None)
        mono_len = int(min(12.0, (len(src) / z['rate']) * 2 ** (-semi / 12) + 0.1) * SR); tmp = np.zeros(mono_len + SR // 4)
        sample_note(tmp, z, src, 0, end or 1.0, z['root'], v, g, rel=0.05, **kw)
        e = min(n, pos + len(tmp))
        if pos >= 0 and pos < n:
            L[pos:e] += tmp[:e - pos] * math.cos(a) * 1.414; R[pos:e] += tmp[:e - pos] * math.sin(a) * 1.414
    return np.stack([L, R], 1)[:int(total * SR)]


# ================================================================= strings: guitars and bass
def _curves(ns, m, t0, slide, default_vib, glide_t):
    """Control curves for one string: frequency, decay; plus pluck lists."""
    f = np.zeros(m); tt = np.arange(m) * HOP / SR + t0
    pl = []; prev = None
    for i, n in enumerate(ns):
        a = max(0, int((n.t - t0) * SR / HOP)); nx = ns[i + 1].t if i + 1 < len(ns) else n.t + n.d + 3.0
        b = min(m, max(a + 1, int((nx - t0) * SR / HOP)))
        loc = tt[a:b] - n.t; y = n.p + pitch_points(n, default_vib)(loc)
        gfrom = n.g('from')                                          # explicit slide-in offset (semitones)
        gt = n.g('gt', glide_t)
        if gfrom is None and n.g('leg') and prev is not None: gfrom = prev.p - n.p + (prev.g('bend')[-1][1] if prev.g('bend') else 0)
        if gfrom: y = y + gfrom * (1 - np.clip(loc / gt, 0, 1)) ** 1.6
        f[a:b] = hz(y)
        if not n.g('leg'): pl.append(n)
        prev = n
    first = int(max(0, (ns[0].t - t0) * SR / HOP)); f[:first + 1] = f[first] if f[first] > 0 else 220.0
    z = np.where(f <= 0)[0]
    for j in z: f[j] = f[j - 1]
    return f, pl


# string stiffness: all-pass coefficient fitted to measured inharmonicity (about 1e-4) at each pitch
_AP_F = np.log([28, 41.2, 55, 73.4, 82.4, 110, 146.8, 220, 330, 440, 660, 880, 1318, 2000]); _AP_A = np.array([-.94, -.92, -.885, -.83, -.81, -.74, -.655, -.515, -.36, -.255, -.13, -.07, -.025, 0.0])


def string_part(notes, total, bright=0.35, t60=7.0, pickpos=0.17, soft=0.35, pickup=0.12, slide=0.0, vib=None, glide=0.05, mute_t60=0.35,
                strings=1, ring=False, seed=7, jit=0.004, rel_t60=0.12, vel_fc=160.0, direct=0.05, coil=(4200, 1.4), stiff=1.0):
    """Guitar/bass DI signal. strings=1 is a monophonic line; >1 spreads chords over strings. coil: pickup resonance (Hz, Q)."""
    rng = np.random.default_rng(seed); out = np.zeros(int(total * SR) + SR)
    lanes = [[] for _ in range(strings)]; rr = 0
    last_t = -9; k = 0
    for n in sorted(notes, key=lambda n: (n.t, n.p)):
        if strings == 1: lanes[0].append(n); continue
        s = n.g('s')
        if s is None:
            if abs(n.t - last_t) < 0.02: k += 1
            else: k = 0 if not ring else (rr + 1)
            s = k % strings
            if ring: rr = s
        last_t = n.t; lanes[s % strings].append(n)
    for li, lane in enumerate(lanes):
        for reg in regions(lane, 2.0, 0.5):
            t0 = max(0.0, reg[0].t - 0.05); t1 = max(n.t + n.d for n in reg) + 2.0; ln = int((t1 - t0) * SR); m = ln // HOP + 3
            for n in reg: n.t += rng.normal(0, jit) if not n.g('leg') else 0
            reg.sort(key=lambda n: n.t)
            f, pl = _curves(reg, m, t0, slide, vib, glide); f = f * 2 ** (-np.interp(np.log(f), np.log([41, 82, 165, 330]), [5.0, 2.5, 1.5, 1.0]) / 1200)   # centre the stretched partials
            tt = np.arange(m) * HOP / SR + t0; damp = np.full(m, rel_t60)
            for i, n in enumerate(reg):
                e = n.t + n.d
                if i + 1 < len(reg) and reg[i + 1].g('leg'): e = reg[i + 1].t + 0.01
                a, b = np.searchsorted(tt, n.t - 0.004), np.searchsorted(tt, e)
                base = n.g('t60', t60) * (110 / hz(n.p)) ** 0.25
                damp[a:b] = mute_t60 if n.g('mute') else base
            kern = np.ones(9) / 9; damp = np.convolve(damp, kern, 'same'); damp = np.maximum(damp, 0.03)
            pt = np.array([int((n.t - t0) * SR) for n in pl], np.int64); pv = np.array([np.clip(n.v / 127, 0.05, 1) for n in pl])
            pp = np.array([n.g('pos', pickpos) * rng.uniform(0.9, 1.1) for n in pl]); ps = np.array([n.g('soft', soft) for n in pl])
            y = K.string_voice(ln, f, damp, np.interp(np.log(f), _AP_F, _AP_A) * stiff, bright, pt, pv, pp, ps, pickup, seed * 100 + li, slide, vel_fc, direct)
            a = int(t0 * SR); e = min(len(out), a + ln); fade = np.ones(ln); fade[-2400:] = np.linspace(1, 0, 2400)
            out[a:e] += (y * fade)[:e - a]
    if coil: out = fx.eq(out, ('lp', coil[0], coil[1])).astype(np.float64)
    return out[:int(total * SR)]


# ================================================================= keyboards
def organ(events, total):
    """events: list of raw lines for the tonewheel renderer (already in seconds)."""
    exe = os.path.join(SOUNDS, 'organ')
    with tempfile.TemporaryDirectory() as d:
        with open(d + '/e.txt', 'w') as f: f.write('\n'.join(events) + '\n')
        subprocess.run([exe, d + '/e.txt', d + '/o.f32', str(total)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return np.fromfile(d + '/o.f32', dtype=np.float32).reshape(-1, 2)[:int(total * SR)]


def moog(notes, total, cutoff=900, env_amt=3.2, res=1.6, glide=0.045, det=(0, 7, -12 * 100 + 4), lev=(0.5, 0.45, 0.35), shape=(0, 0, 1), pw=0.42,
         att=0.006, dec=0.5, sus=0.75, rel=0.12, vib=(0.22, 5.6, 0.25), noise=0.0, drive=0.9, seed=9):
    """Monophonic, legato-aware lead."""
    out = np.zeros(int(total * SR) + SR)
    for reg in regions(notes, rel * 4 + 0.3, 0.2):
        t0 = max(0.0, reg[0].t - 0.02); t1 = max(n.t + n.d for n in reg) + rel * 5 + 0.1; ln = int((t1 - t0) * SR); m = ln // HOP + 3
        tt = np.arange(m) * HOP / SR + t0; idx = np.array([max(0, int((n.t - t0) * SR / HOP)) for n in reg]); g = lambda k, d0=0.0: np.array([float(n.g(k, d0) or 0) for n in reg])
        p, a, cv = K.mono_ctl(m, tt, idx, np.array([n.t for n in reg], float), np.array([n.d for n in reg], float), np.array([n.p for n in reg], float), np.array([n.v / 127 for n in reg], float), g('leg') > 0, g('from'), g('gt', glide), att, dec, sus, rel)
        extra = np.zeros(m)
        for i, n in enumerate(reg):
            s = idx[i]; b = idx[i + 1] if i + 1 < len(reg) else m
            extra[s:b] += pitch_points(n, vib)(tt[s:b] - n.t)
        f = hz(p + extra); vel = np.convolve(cv, np.ones(5) / 5, 'same')
        cut = cutoff * (0.55 + 0.9 * vel) * 2 ** (env_amt * a ** 1.3 * (0.5 + 0.5 * vel)) * (f / 440) ** 0.45
        y = K.ladder_synth(ln, f, a * (0.35 + 0.65 * vel), np.clip(cut, 60, 16000), res, np.array(det, float), np.array(lev, float), pw, np.array(shape, np.int64), noise, drive, seed)
        s = int(t0 * SR); eidx = min(len(out), s + ln); out[s:eidx] += y[:eidx - s]
    return out[:int(total * SR)]


def tape_strings(notes, total, prog=(20, 49), bank='MuseScore_General_Full', seed=11, bright=5200, lo=140, wow=1.0, hiss=0.0012, dirt=1.3):
    """Mellotron-style: every key its own strip of tape with its own pitch, eight-second limit, narrow band, wow and flutter."""
    rng = np.random.default_rng(seed); n = int(total * SR) + SR; buf = np.zeros(n); act = np.zeros(n // 480 + 2)
    keytune = {}
    for q in notes:
        kt = keytune.setdefault(int(round(q.p)), rng.normal(0, 0.05)); d = min(q.d, 7.8); v = np.clip(q.v / 127, 0.05, 1)
        for side in (4, 2):
            z = pick_zone(bank, prog, q.p, 100, side)
            if z is None: continue
            ph = rng.uniform(0, 6.28, 3)
            def pit(tt, kt=kt, ph=ph, b=pitch_points(q)):
                return b(tt) + kt - 0.55 * np.exp(-tt / 0.028) + wow * (0.035 * np.sin(2 * np.pi * 0.7 * tt + ph[0]) + 0.018 * np.sin(2 * np.pi * 6.3 * tt + ph[1]) + 0.012 * np.sin(2 * np.pi * 9.1 * tt + ph[2]))
            sw = q.g('swell')
            env = (lambda tt, sw=sw, d=d: np.interp(tt / d, [0, 1], sw)) if sw else None
            sample_note(buf, z, zone_src(bank, z), int((q.t + rng.normal(0, 0.006)) * SR), d, q.p, q.v, 0.5 * (0.25 + 0.75 * v), env=env, pitch=pit, off=int(0.02 * z['rate']), rel=0.16, attack=0.018, tune=-cal(bank, prog, z))
        a, b = int(q.t * SR / 480), int((q.t + d + 0.1) * SR / 480) + 1; act[max(0, a):b] = 1
    x = np.tanh(buf * dirt * 1.6) / 1.6
    g = np.interp(np.arange(n), np.arange(len(act)) * 480, np.convolve(act, np.ones(5) / 5, 'same'))
    x = x + hiss * g * rng.standard_normal(n)
    x = fx.eq(x, ('hp', lo, 0.8), ('pk', 1900, 0.9, 3.0), ('lp', bright, 0.75), ('lp', bright * 1.25, 0.6))
    return x[:int(total * SR)]
