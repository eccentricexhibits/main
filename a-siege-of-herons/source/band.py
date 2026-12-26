"""Who plays what, through which gear, and where they stand in the mix."""
import math
import numpy as np
from engine import players as pl, fx, kernels as K
from engine.players import N, SR

mono = lambda x: x.mean(1) if x.ndim == 2 else x


# ------------------------------------------------------------ guitars and bass
def bass(ns, T):
    di = pl.string_part(ns, T, bright=0.40, t60=6.5, pickpos=0.10, soft=0.12, pickup=0.085, glide=0.035, jit=0.003, seed=1, rel_t60=0.10, vel_fc=50, direct=0.05, coil=(3400, 1.2))
    low = fx.amp(di, g1=1.6, g2=1.1, asym=0.1, tight=28, mid=18, lp1=4500, lp2=5000, cabinet='bass')
    low = fx.compress(low, thr=-20, ratio=4, att=0.008, rel=0.11, makeup=4)
    grit = fx.amp(di, g1=16, g2=2.6, asym=0.25, tight=150, mid=60, lp1=5200, lp2=6000, cabinet='british', pre=(('pk', 750, 0.8, 5),))
    # the two paths arrive in opposite phase around 200 Hz, so the grit goes in inverted
    return fx.eq(low - fx.eq(grit, ('hp', 230, 0.7), ('pk', 650, 0.8, -2.5)) * 0.32, ('ls', 125, 0.7, 4.5), ('pk', 215, 0.9, -2.0), ('hp', 34, 0.7))


def upright(ns, T):
    y = pl.upright(ns, T).astype(np.float32)
    return fx.compress(fx.eq(y, ('hp', 38, 0.7), ('pk', 85, 0.9, -2.0), ('pk', 750, 0.8, 5.0), ('pk', 2300, 0.9, 5.0)), thr=-22, ratio=3.5, att=0.012, rel=0.14, makeup=4)


def crunch(seed, cabinet, g1=20, mid=(700, 3), vel_fc=140, direct=0.06, top=2.0):
    def f(ns, T):
        di = pl.string_part(ns, T, strings=3, bright=0.30, t60=5.5, pickpos=0.13, soft=0.15, pickup=0.10, seed=seed, jit=0.005, rel_t60=0.07, vel_fc=vel_fc, direct=direct, coil=(4600, 1.6))
        return fx.amp(di, g1=g1, g2=2.6, asym=0.2, tight=115, mid=70, lp1=6500, lp2=8000, cabinet=cabinet, pre=(('pk', mid[0], 0.8, mid[1]), ('hs', 1800, 0.7, top)))
    return f


def slide(seed, cabinet, g1, bright, pickpos, pickup, tight=140, vel_fc=220, direct=0.10):
    def f(ns, T):
        di = pl.string_part(ns, T, bright=bright, t60=4.8, pickpos=pickpos, soft=0.10, pickup=pickup, slide=0.22, vib=(0.17, 5.5, 0.20), glide=0.055, seed=seed, jit=0.006, rel_t60=0.09, vel_fc=vel_fc, direct=direct, coil=(5200, 1.9))
        return fx.amp(di, g1=g1, g2=1.9, asym=0.3, tight=tight, mid=80, lp1=6500, lp2=8000, cabinet=cabinet)
    return f


def zg(ns, T):                                                       # nasal, half-cocked wah
    di = pl.string_part(ns, T, bright=0.28, t60=4.0, pickpos=0.12, soft=0.18, pickup=0.09, seed=41, jit=0.004, vel_fc=200, direct=0.08)
    return fx.amp(di, g1=9, g2=2.0, asym=0.25, tight=160, mid=90, cabinet='american', pre=(('pk', 1250, 1.6, 9), ('hp', 180)))


def lead(ns, T):                                                     # endless sustain
    di = pl.string_part(ns, T, bright=0.16, t60=26.0, pickpos=0.16, soft=0.30, pickup=0.14, vib=(0.24, 5.6, 0.28), glide=0.07, seed=51, jit=0.005, rel_t60=0.25, vel_fc=120, direct=0.04, coil=(3200, 1.3))
    di = fx.compress(di.astype(np.float32), thr=-34, ratio=8, att=0.004, rel=0.25, makeup=16).astype(np.float64)
    y = fx.amp(di, g1=26, g2=3.4, asym=0.15, tight=170, mid=90, lp1=4600, lp2=5200, cabinet='british', pre=(('pk', 900, 0.9, 5),))
    return fx.echo(y, 0.345, fb=0.36, mix=0.24, lp=2600)


def clean(seed, rate):
    def f(ns, T):
        di = pl.string_part(ns, T, strings=2, ring=True, bright=0.24, t60=5.5, pickpos=0.14, soft=0.22, pickup=0.11, vib=(0.05, 5, 0.3), seed=seed, jit=0.004, vel_fc=190, direct=0.18, coil=(7000, 1.5))
        y = fx.amp(di, g1=1.5, g2=1.2, asym=0.12, tight=90, mid=40, lp1=13000, lp2=14000, cabinet='glass')
        return fx.chorus(fx.compress(y, thr=-24, ratio=3, att=0.006, rel=0.12, makeup=4), rate=rate, depth_ms=1.5, mix=0.42)
    return f


# ------------------------------------------------------------ winds
def wind(inst, seed, **kw):
    def f(ns, T):
        y = pl.winds(ns, T, inst, seed=seed, **kw)
        return fx.eq(y, ('hp', 90 if inst in ('bari', 'tbn', 'trombone') else 170, 0.7), ('hs', 7000, 0.7, 2.0))
    return f


def growly(inst, seed, drive=3.0, **kw):
    """sax into a valve preamp"""
    def f(ns, T):
        y = pl.winds(ns, T, inst, seed=seed, **kw)
        d = fx.amp(y * 2.2, g1=drive, g2=1.5, asym=0.3, tight=150, mid=80, lp1=7000, lp2=8500, cabinet=None)
        d = fx.eq(d, ('pk', 1500, 0.8, 3), ('lp', 6800, 0.7))
        return fx.eq(y * 0.55 + d * 0.30, ('hp', 120, 0.7))
    return f


# ------------------------------------------------------------ keys
REG = {   # drawbars 16 5 8 4 2 2 1 1 1, percussion on, vibrato
    'emerson': ('888000000', 1), 'full': ('888600006', 0), 'growl': ('888640000', 1), 'soft': ('838000000', 0), 'whistle': ('808000008', 0), 'reed': ('006876540', 0)}
DRIVE = {'full': (28, 46)}      # wide chords turn to porridge if the preamp is pushed as hard as it is for the solos; default (46, 30)
_DB = ['16', '513', '8', '4', '223', '2', '135', '113', '1']


def organ_lines(sc, T):
    ev = []
    for tr, chn in (('org', 0), ('orgL', 1)):
        last = {}
        for e in sorted(sc.tr.get(tr, []), key=lambda e: e.b):
            p = int(e.p)
            while p < 36: p += 12
            while p > 96: p -= 12
            a, z = sc.time(e.b), sc.time(e.b + e.d)
            if p in last and last[p][1] > a - 0.012: last[p][1] = max(last[p][0] + 0.02, a - 0.012)
            n = [a, max(z, a + 0.03), p, chn]; last[p] = n; ev.append(n)
    out = []
    for a, z, p, c in ev: out.append((a, 1, f'N {a:.5f} {c} {p} 100')); out.append((z, 0, f'F {z:.5f} {c} {p}'))
    def reg(t, nm):
        bars, perc = REG[nm]; ig, og = DRIVE.get(nm, (46, 30)); out.extend([(t, -1, f'C {t:.5f} overdrive.inputgain {ig}'), (t, -1, f'C {t:.5f} overdrive.outputgain {og}')])
        for d, x in zip(bars, _DB): out.append((t, -1, f'C {t:.5f} upper.drawbar{x} {127 - int(int(d) * 127 / 8)}'))
        for d, x in zip('886400000', _DB): out.append((t, -1, f'C {t:.5f} lower.drawbar{x} {127 - int(int(d) * 127 / 8)}'))
        for k, v in (('enable', perc), ('volume', 0), ('decay', 1), ('harmonic', 0)): out.append((t, -1, f'C {t:.5f} percussion.{k} {127 * v}'))
    out += [(0, -2, 'C 0.0 overdrive.enable 127'), (0, -2, 'C 0.0 overdrive.inputgain 46'), (0, -2, 'C 0.0 overdrive.outputgain 30'), (0, -2, 'C 0.0 reverb.mix 0'), (0, -2, 'C 0.0 swellpedal1 90'), (0, -2, 'C 0.0 rotary.speed-preset 10')]
    reg(0.0, 'emerson')
    for b, nm in sc.ctl.get('reg', []): reg(sc.time(b), nm)
    for b, v in sc.ctl.get('leslie', []): out.append((sc.time(b), -1, f'C {sc.time(b):.5f} rotary.speed-preset {120 if v else 10}'))
    sw = sorted(sc.ctl.get('swell', []))
    if sw:
        ts = np.arange(0, T, 0.03); vs = np.interp(ts, [sc.time(b) for b, _ in sw], [v for _, v in sw]); lv = None
        for t, v in zip(ts, vs):
            if lv is None or abs(v - lv) >= 1: out.append((t, -1, f'C {t:.5f} swellpedal1 {int(v)}')); lv = v
    out.sort(key=lambda r: (r[0], r[1]))
    return ['K midi.driver none'] + [r[2] for r in out]


def motor(t, up):
    """speed of the tone wheels after the switch is thrown: about two seconds to get going, a good deal longer to coast to a stop"""
    return 1 - np.exp(-(t / 0.75) ** 1.4) if up else np.exp(-(np.maximum(t - 0.9, 0) / 3.4) ** 1.25)


def organ_motor(ns, T):
    """an organ being switched on or off: pitch, tremolo and loudness all follow the wheels"""
    out = np.zeros((int(T * SR), 2), np.float32); groups = {}
    for n in ns: groups.setdefault(round(n.t, 2), []).append(n)
    for t0, g in groups.items():
        L = max(n.d for n in g); ev = ['K midi.driver none', 'C 0.0 overdrive.enable 0', 'C 0.0 reverb.mix 0', 'C 0.0 swellpedal1 100', 'C 0.0 rotary.speed-preset 10', 'C 0.0 percussion.enable 0']
        ev += [f'C 0.0 upper.drawbar{x} {127 - int(int(d) * 127 / 8)}' for d, x in zip('868000000', _DB)] + [f'N 0.05 0 {int(n.p)} 100' for n in g] + [f'F {L + 0.6:.3f} 0 {int(n.p)}' for n in g]
        x = pl.organ(ev, L + 1.0)[int(0.05 * SR):]; t = np.arange(int(L * SR)) / SR; r = motor(t, g[0].g('mot') == 'up')
        pos = np.minimum(np.cumsum(r), len(x) - 2); i = pos.astype(np.int64); f = (pos - i)[:, None]; y = (x[i] * (1 - f) + x[i + 1] * f) * (r ** 1.2 * np.minimum(1, t / 0.02) * np.minimum(1, (L - t) / 0.02))[:, None]
        a = int(t0 * SR); y = y[:max(0, len(out) - a)]; out[a:a + len(y)] += y.astype(np.float32)
    return out


def moog(ns, T):
    y = pl.moog(ns, T, cutoff=850, env_amt=3.0, res=1.9, glide=0.05, det=(0, 8, -1200 + 5), lev=(0.5, 0.45, 0.32), shape=(0, 0, 1), dec=0.6, sus=0.72, rel=0.14, seed=9)
    return fx.echo(fx.eq(y, ('hp', 90, 0.7)), 0.29, fb=0.3, mix=0.18, lp=3000)


def moogb(ns, T):
    return pl.moog(ns, T, cutoff=240, env_amt=2.2, res=0.9, glide=0.02, det=(0, 5, -1200), lev=(0.5, 0.4, 0.6), shape=(0, 0, 1), dec=0.9, sus=0.8, rel=0.25, vib=None, seed=19)


def tape(prog, seed, bright, lo, bank='MuseScore_General_Full'):
    return lambda ns, T: pl.tape_strings(ns, T, prog=prog, bank=bank, seed=seed, bright=bright, lo=lo)


def piano(ns, T):
    y = fx.eq(pl.piano(ns, T).astype(np.float32), ('hp', 45, 0.7), ('pk', 320, 1, -2), ('hs', 5000, 0.7, 2.5))
    return fx.compress(y, thr=-22, ratio=2.5, att=0.012, rel=0.18, makeup=3)


mal = lambda inst, seed: (lambda ns, T: pl.mallet(ns, T, inst, seed=seed).astype(np.float32))
mod = lambda inst, seed: (lambda ns, T: pl.modal(ns, T, inst, seed=seed).astype(np.float32))

#            player                         level  pan   room plate hall
TRACKS = {
    'bass': (bass,                          -18.6, 0.0,  0.03, 0.00, 0.00),
    'ab':   (upright,                       -18.2, 0.04, 0.08, 0.00, 0.00),
    'gL':   (crunch(21, 'british'),         -19.3, -0.72, 0.16, 0.00, 0.00),
    'gR':   (crunch(33, 'american', 17, (850, 2), 160, 0.10, 5.0), -19.6, 0.72, 0.16, 0.00, 0.00),
    'sl1':  (slide(13, 'combo', 8.0, 0.20, 0.12, 0.075), -20.5, -0.42, 0.20, 0.03, 0.00),
    'sl2':  (slide(17, 'american', 5.0, 0.15, 0.085, 0.055, 180, 280, 0.14), -21.5, 0.46, 0.20, 0.04, 0.00),
    'zg':   (zg,                            -25.0, 0.22, 0.14, 0.04, 0.00),
    'lead': (lead,                          -17.8, 0.08, 0.06, 0.12, 0.10),
    'cl1':  (clean(61, 0.55),               -23.0, -0.60, 0.10, 0.08, 0.06),
    'cl2':  (clean(67, 0.71),               -23.0, 0.60, 0.10, 0.08, 0.06),
    'sop':  (wind('soprano', 71),           -21.5, 0.15, 0.12, 0.16, 0.05),
    'alt':  (growly('alto', 72, 2.5),       -21.0, 0.28, 0.14, 0.10, 0.00),
    'ten':  (growly('tenor', 73, 3.0),      -19.5, -0.12, 0.14, 0.11, 0.03),
    'bar':  (growly('bari', 74, 4.0),       -23.5, -0.30, 0.14, 0.04, 0.00),
    'tpt':  (wind('trumpet', 75, bright=1.1), -22.5, -0.24, 0.14, 0.14, 0.04),
    'tbn':  (wind('trombone', 76),          -23.0, 0.38, 0.14, 0.10, 0.04),
    'bcl':  (wind('clarinet', 77),          -22.0, 0.30, 0.18, 0.06, 0.00),
    'fl':   (wind('flute', 78),             -23.0, -0.20, 0.10, 0.16, 0.10),
    'org':  (None,                          -20.0, 0.0,  0.10, 0.04, 0.02),
    'orgm': (organ_motor,                   -22.5, 0.0,  0.12, 0.03, 0.06),
    'moog': (moog,                          -20.5, -0.10, 0.04, 0.08, 0.10),
    'moogb': (moogb,                        -22.0, 0.0,  0.00, 0.00, 0.02),
    'mel':  (tape((20, 49), 81, 5200, 150), -22.5, 0.0,  0.04, 0.08, 0.26),
    'melf': (tape((0, 73), 82, 4200, 180),  -24.0, -0.18, 0.04, 0.08, 0.26),
    'melc': (tape((0, 52), 83, 4600, 130),  -22.5, 0.0,  0.04, 0.06, 0.30),
    'pno':  (piano,                         -22.5, 0.0,  0.10, 0.05, 0.03),
    'mar':  (mal('marimba', 91),            -22.0, 0.34, 0.12, 0.05, 0.00),
    'xyl':  (mal('xylo', 92),               -25.5, -0.36, 0.14, 0.06, 0.00),
    'vib':  (mod('vibes', 93),              -25.0, -0.26, 0.08, 0.10, 0.06),
    'glk':  (mal('glock', 94),              -27.0, 0.40, 0.08, 0.16, 0.12),
    'bell': (mod('bells', 95),              -21.5, 0.30, 0.04, 0.10, 0.24),
    'timp': (mal('timpani', 96),            -18.5, -0.15, 0.08, 0.06, 0.20),
    'tmp':  (mal('temple', 97),             -26.0, -0.45, 0.16, 0.06, 0.00),
}
DRUM = {'kick': -20.0, 'snare': -20.0, 'toms': -21.5, 'hats': -27.0, 'cym': -23.8, 'perc': -28.0}
WIDE = {'mel': 0.012, 'melf': 0.009, 'melc': 0.014, 'moogb': 0.0}       # mono tape keys get a gentle stereo spread
