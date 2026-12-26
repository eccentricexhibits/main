"""Filters, speaker cabinets, rooms and tape: block-level processing built on scipy/numpy."""
import math
import numpy as np
from scipy.signal import oaconvolve, sosfilt
from . import kernels as K, ftz

SR = K.SR


def _rbj(kind, f, q=0.707, db=0.0):
    w = 2 * math.pi * f / SR; c, s = math.cos(w), math.sin(w); A = 10 ** (db / 40); al = s / (2 * q)
    if kind == 'lp': b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'hp': b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'bp': b = [al, 0, -al]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'pk': b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == 'ls':
        r = 2 * math.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * c + r), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - r)]
        a = [(A + 1) + (A - 1) * c + r, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - r]
    elif kind == 'hs':
        r = 2 * math.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + r), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - r)]
        a = [(A + 1) - (A - 1) * c + r, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - r]
    b = np.array(b) / a[0]; a = np.array(a) / a[0]
    return np.concatenate([b, a])


def eq(x, *bands):
    """bands: (kind, hz, q, db) tuples; works on (n,) or (n,2)."""
    sos = np.array([_rbj(b[0], b[1], b[2] if len(b) > 2 else 0.707, b[3] if len(b) > 3 else 0.0) for b in bands])
    return sosfilt(sos, x, axis=0).astype(np.float32)


def min_phase_ir(points, n=1024, ripple=0.0, seed=1):
    """FIR with a target magnitude (list of (hz, dB)) and minimum phase."""
    N = 16384
    f = np.fft.rfftfreq(N, 1 / SR)
    hz = np.array([p[0] for p in points], float); db = np.array([p[1] for p in points], float)
    mag = np.interp(np.log10(np.maximum(f, 1.0)), np.log10(hz), db)
    if ripple:
        r = np.random.default_rng(seed)
        for _ in range(26):
            c = 10 ** r.uniform(2.2, 3.85); w = r.uniform(0.02, 0.07)
            mag += r.normal(0, ripple) * np.exp(-0.5 * ((np.log10(np.maximum(f, 1)) - math.log10(c)) / w) ** 2)
    H = 10 ** (mag / 20)
    cep = np.fft.irfft(np.log(H), N)
    w = np.zeros(N); w[0] = 1; w[1:N // 2] = 2; w[N // 2] = 1
    h = np.fft.irfft(np.exp(np.fft.rfft(cep * w)), N)[:n]
    h *= np.concatenate([np.ones(n // 2), 0.5 * (1 + np.cos(np.linspace(0, np.pi, n - n // 2)))])
    return h.astype(np.float64)


CABS = {
    # closed-back 4x12, close dynamic mic
    'british': min_phase_ir([(20, -46), (55, -20), (80, -5), (110, 3), (170, 2), (300, -1.5), (480, -3), (800, -1), (1300, 0.5),
                             (2100, 3.5), (2900, 5.5), (3700, 4), (4600, -2), (5600, -12), (7000, -24), (10000, -42), (20000, -70)], ripple=1.6, seed=3),
    # open-back 2x12, brighter
    'american': min_phase_ir([(20, -50), (60, -22), (90, -6), (130, 1), (220, 1.5), (400, -2.5), (700, -2), (1200, 0), (2000, 2),
                              (3000, 4), (4200, 4.5), (5400, 1), (6800, -8), (8500, -20), (12000, -40), (20000, -66)], ripple=1.5, seed=11),
    # small, honky, slightly broken combo
    'combo': min_phase_ir([(20, -60), (80, -26), (130, -9), (200, 0), (330, 2.5), (600, 1), (1000, 2.5), (1700, 4), (2600, 5),
                           (3600, 3), (4800, -5), (6500, -18), (9000, -34), (20000, -70)], ripple=2.2, seed=23),
    # big clean solid-state combo: open, glassy top
    'glass': min_phase_ir([(20, -50), (70, -16), (110, -2), (200, 0.5), (400, -1), (900, -1), (1800, 0.5), (3200, 2.5), (5000, 2.5), (7000, 0), (9000, -5),
                           (12000, -14), (16000, -28), (20000, -44)], ripple=1.0, seed=47),
    # 8x10 bass cabinet
    'bass': min_phase_ir([(20, -24), (38, -6), (55, 1), (80, 3), (130, 1.5), (250, -1), (450, -2.5), (800, 0), (1500, 2), (2500, 2.5),
                          (3600, -2), (5000, -12), (7000, -24), (12000, -44), (20000, -70)], ripple=1.2, seed=31),
}


def cab(x, name):
    return oaconvolve(x, CABS[name])[:len(x)]


def segments(x, gap=1.5, tail=1.2, floor=1e-6):
    """(start, end) of the stretches where something is playing, with room for tails to ring out"""
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); k = 480; n = len(m) // k + 1; m = np.concatenate([m, np.zeros(n * k - len(m), m.dtype)]).reshape(n, k).max(1)
    on = np.flatnonzero(m > floor * max(1e-9, float(m.max())))
    if not len(on): return []
    cut = np.flatnonzero(np.diff(on) * k / SR > gap + tail); a = np.concatenate([[on[0]], on[cut + 1]]); z = np.concatenate([on[cut], [on[-1]]])
    return [(max(0, int(i) * k - k), min(len(x), int(j) * k + k + int(tail * SR))) for i, j in zip(a, z)]


def sparse(fn, x, **kw):
    """run an effect only where its input is sounding"""
    y = None
    for a, z in segments(x, **kw):
        w = fn(x[a:z])
        if y is None: y = np.zeros((len(x),) + w.shape[1:], np.float32)
        y[a:z] = w
    return y if y is not None else np.zeros(x.shape, np.float32)


def amp(x, *a, **k): return sparse(lambda q: _amp(q, *a, **k), x)


def _amp(x, g1=8.0, g2=2.0, asym=0.15, tight=90, mid=30, lp1=7500, lp2=9000, cabinet='british', pre=(), post=()):
    if pre: x = eq(x, *pre).astype(np.float64)
    y = K.valve_amp(np.ascontiguousarray(x, dtype=np.float64), g1, g2, asym, float(tight), float(mid), float(lp1), float(lp2), K.OSFIR)
    if cabinet: y = cab(y, cabinet)
    if post: y = eq(y, *post)
    return y.astype(np.float32)


# ------------------------------------------------------------------ rooms
def room_ir(t60, predelay=0.012, bright=6000, dark=250, density=1.0, seed=5, er=(), length=None, width=1.0):
    """Stereo reverb impulse: sparse early taps then band-wise decaying noise."""
    n = int((length or t60 * 1.15) * SR); r = np.random.default_rng(seed); t = np.arange(n) / SR
    out = np.zeros((n, 2))
    edges = [60, 180, 400, 900, 2000, 4500, 9000, 16000]
    for lo, hi in zip(edges[:-1], edges[1:]):
        c = math.sqrt(lo * hi)
        k = 1.0 / (1 + (c / bright) ** 1.6) ** 0.8 if c > 900 else 1.0
        if c < dark: k *= 0.8
        tt = t60 * k
        nz = r.standard_normal((n, 2))
        nz = eq(nz, ('hp', lo, 0.707), ('lp', hi, 0.707))
        gain = 1.0 / (1 + (c / (bright * 1.3)) ** 1.5)
        out += nz * (gain * 10 ** (-3 * t / tt))[:, None]
    # diffuse build-up instead of an instant wall
    out *= (1 - np.exp(-t / (0.006 / density)))[:, None]
    mid = out.mean(1, keepdims=True); out = mid + (out - mid) * width
    out /= np.sqrt((out ** 2).sum(0).mean())
    pd = int(predelay * SR); ir = np.zeros((n + pd, 2)); ir[pd:] = out
    for ms, g, pan in er:
        i = int(ms * SR / 1000)
        ir[i, 0] += g * math.cos((pan + 1) * math.pi / 4); ir[i, 1] += g * math.sin((pan + 1) * math.pi / 4)
    return ir.astype(np.float32)


def reverb(x, ir):
    """x: (n,) or (n,2) -> stereo wet, same length."""
    if x.ndim == 1: x = np.stack([x, x], 1)
    return np.stack([oaconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1).astype(np.float32)


# ------------------------------------------------------------------ movement
def lfo_ctl(n, rate, depth, base, phase=0.0, shape=1.0):
    m = n // K.HOP + 2; t = np.arange(m) * K.HOP / SR
    return base + depth * np.sin(2 * np.pi * rate * t + phase)


def chorus(x, rate=0.6, depth_ms=2.2, base_ms=7.0, mix=0.5):
    n = len(x); x = np.ascontiguousarray(x, dtype=np.float64)
    l = K.var_delay(x, lfo_ctl(n, rate, depth_ms * SR / 1000, base_ms * SR / 1000, 0.0))
    r = K.var_delay(x, lfo_ctl(n, rate, depth_ms * SR / 1000, base_ms * SR / 1000, np.pi / 2 * 1.3))
    return np.stack([x * (1 - mix * 0.5) + l * mix, x * (1 - mix * 0.5) + r * mix], 1).astype(np.float32)


def echo(x, time, fb=0.35, mix=0.3, lp=3200, hp=250, taps=6, spread=0.6):
    """Tape-style echo; returns stereo wet+dry."""
    if x.ndim == 1: x = np.stack([x, x], 1)
    y = x.copy(); rep = x; d = int(time * SR)
    for k in range(1, taps + 1):
        if k * d >= len(x): break
        rep = eq(rep, ('lp', lp, 0.6), ('hp', hp, 0.6))
        g = mix * fb ** (k - 1); s = spread * (1 if k % 2 else -1)
        y[k * d:, 0] += rep[:-k * d or None, 0] * g * (1 - max(0, s)); y[k * d:, 1] += rep[:-k * d or None, 1] * g * (1 + min(0, s))
    return y


def pan(x, p):
    """constant-power pan, p in -1..1"""
    a = (p + 1) * math.pi / 4
    return np.stack([x * math.cos(a) * math.sqrt(2), x * math.sin(a) * math.sqrt(2)], 1).astype(np.float32) * 0.7071 * math.sqrt(2) * 0.7071


def db(x): return 10 ** (x / 20)


def compress(x, thr=-18, ratio=3, att=0.01, rel=0.12, knee=6, makeup=0.0, side_hp=None):
    st = x.ndim == 2
    det = np.abs(x).max(1) if st else np.abs(x)
    if side_hp:
        m = x.mean(1) if st else x
        det = np.abs(eq(m, ('hp', side_hp, 0.707)))
    g = K.compress_gain(det.astype(np.float64), thr, ratio, att, rel, knee) * db(makeup)
    return (x * (g[:, None] if st else g)).astype(np.float32)
