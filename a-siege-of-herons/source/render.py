"""score -> cached stems -> mix -> master"""
import hashlib, inspect, json, os, sys, time
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from engine import players as pl, fx, kernels as K
from engine.players import N, SR
import band

WORK = os.environ.get('WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'))      # rendered stems are cached here; safe to delete
CACHE = os.path.join(WORK, 'stems')
os.makedirs(CACHE, exist_ok=True)
_code = ''.join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'engine', f)).read() for f in ('kernels.py', 'players.py', 'fx.py', 'sf2.py'))
ENGINE = hashlib.md5(_code.encode()).hexdigest()[:8]


def lufs(x):
    """integrated loudness with BS.1770 gating"""
    seg = fx.segments(x, gap=2.0, tail=0.6, floor=1e-5)
    if not seg: return -120.0
    x = np.concatenate([x[a:z] for a, z in seg]); st = 1 if x.ndim == 2 else 2                     # silence is gated out anyway, so skip it
    k = fx.eq(x, ('hs', 1681.97, 0.7072, 4.0), ('hp', 38.135, 0.5003)); k = k if k.ndim == 2 else k[:, None]; n = int(0.4 * SR); h = n // 4
    c = np.cumsum(np.concatenate([[0.0], st * (k.astype(np.float64) ** 2).sum(1)])); i = np.arange(0, max(1, len(x) - n), h); e = (c[np.minimum(i + n, len(x))] - c[i]) / n
    l = -0.691 + 10 * np.log10(e + 1e-15); g = e[l > -70]
    if not len(g): return -120.0
    r = -0.691 + 10 * np.log10(g.mean()) - 10; g = e[(l > -70) & (l > r)]
    return -0.691 + 10 * np.log10(g.mean())


def to_notes(sc, track):
    out = []
    for e in sc.tr.get(track, []):
        a = sc.time(e.b); out.append(N(a, sc.time(e.b + e.d) - a, e.p, e.v, **e.x))
    return out


def _job(a):
    kind, name, payload, T, key = a
    path = f'{CACHE}/{name}_{key}.npy'
    if os.path.exists(path): return name, path, 0.0
    t = time.time()
    if kind == 'organ': y = pl.organ(payload, T)
    elif kind == 'drum': y = pl.drums(payload, T, kit=name.split('-')[2], group=name.split('-')[1]).astype(np.float32)
    else: y = np.asarray(band.TRACKS[name][0](payload, T), np.float32)
    for f in os.listdir(CACHE):
        if f.startswith(name + '_'): os.remove(f'{CACHE}/{f}')
    np.save(path, y); return name, path, time.time() - t


def stems(sc, T, kits=(('Red_Zeppelin_4_LV2', None),), only=None):
    jobs = []
    for t in sc.tr:
        if t in ('drums', 'org', 'orgL') or (only and t not in only): continue
        ns = to_notes(sc, t); src = repr([(round(n.t, 5), round(n.d, 5), n.p, n.v, sorted(n.x.items())) for n in ns])
        fn = band.TRACKS[t][0]; code = inspect.getsource(fn) + repr([c.cell_contents for c in (fn.__closure__ or ()) if not callable(c.cell_contents)])
        jobs.append(('track', t, ns, T, hashlib.md5((src + code + ENGINE + str(T)).encode()).hexdigest()[:10]))
    if not only or 'org' in only:
        ev = band.organ_lines(sc, T); jobs.append(('organ', 'org', ev, T, hashlib.md5(('\n'.join(ev) + str(T)).encode()).hexdigest()[:10]))
    if not only or 'drums' in only:
        ns = to_notes(sc, 'drums')
        for g in band.DRUM:
            sub = [n for n in ns if pl.GROUP[n.x['k']] == g]
            if not sub: continue
            src = repr([(round(n.t, 5), n.v, n.x['k']) for n in sub])
            jobs.append(('drum', f'dr-{g}-Red_Zeppelin_4_LV2', sub, T, hashlib.md5((src + ENGINE + str(T)).encode()).hexdigest()[:10]))
    jobs.sort(key=lambda j: -len(j[2])); out = {}
    with ProcessPoolExecutor(4) as ex:
        slow = []
        for n, p, dt in ex.map(_job, jobs): out[n] = p; slow.append((round(dt, 1), n))
    print('   slowest stems:', sorted(slow, reverse=True)[:6])
    return out


# ---------------------------------------------------------------------- mix
ROOM = fx.room_ir(0.55, 0.004, bright=5200, seed=5, er=((7, 0.9, -0.6), (11, 0.8, 0.5), (17, 0.6, -0.3), (23, 0.5, 0.7), (31, 0.35, -0.8)))
PLATE = fx.room_ir(1.7, 0.018, bright=7000, seed=6, density=2.0)
HALL = fx.room_ir(3.4, 0.032, bright=4200, seed=7, density=0.6, er=((38, 0.5, -0.5), (53, 0.45, 0.6), (71, 0.35, -0.2)))
IRG = {'room': 0.9, 'plate': 0.9, 'hall': 0.9}


def shape(name, x): return fx.sparse(lambda q: _shape(name, q), x, floor=1e-5)


def _shape(name, x):
    """channel strip"""
    if name.startswith('dr-'):
        g = name.split('-')[1]
        if g == 'kick': x = fx.compress(fx.eq(x, ('hp', 32), ('pk', 62, 1.1, 3.5), ('pk', 330, 1.0, -5), ('pk', 3600, 1.0, 4)), thr=-16, ratio=3, att=0.012, rel=0.09, makeup=3)
        if g == 'snare': x = fx.compress(fx.eq(x, ('hp', 90), ('pk', 200, 1.0, 2.0), ('pk', 700, 1.2, -2), ('hs', 5500, 0.7, 3)), thr=-18, ratio=3.2, att=0.010, rel=0.10, makeup=4)
        if g == 'toms': x = fx.compress(fx.eq(x, ('hp', 50), ('pk', 100, 1, 2.5), ('pk', 420, 1.0, -4), ('pk', 4000, 1, 3)), thr=-18, ratio=2.6, att=0.012, rel=0.14, makeup=3)
        if g == 'hats': x = fx.eq(x, ('hp', 420), ('hs', 9000, 0.7, 1.5))
        if g == 'cym': x = fx.eq(x, ('hp', 260), ('pk', 700, 1, -2))
    elif name in ('mar', 'xyl', 'vib'): x = fx.compress(x, thr=-20, ratio=2.2, att=0.004, rel=0.12, makeup=2)
    elif name in ('sop', 'alt', 'ten', 'bar', 'tpt', 'tbn', 'bcl', 'fl'): x = fx.compress(x, thr=-22, ratio=2.4, att=0.010, rel=0.16, makeup=2)
    elif name == 'org': x = fx.eq(x, ('hp', 55), ('pk', 260, 0.9, -3.0), ('hs', 4000, 0.7, 2.5)); m = x.mean(1, keepdims=True); x = m + (x - m) * 0.62   # rotor in stereo, but not wall to wall
    elif name in ('gL', 'gR'): x = fx.eq(x, ('hp', 85), ('pk', 300, 0.9, -2))
    elif name == 'moogb': x = fx.eq(x, ('lp', 900, 0.7))
    return x.astype(np.float32)


def _strip(a):
    """shape one stem and measure it; cached, so moving a fader costs nothing"""
    name, path = a; src = inspect.getsource(_shape); key = hashlib.md5((os.path.basename(path) + src + ENGINE).encode()).hexdigest()[:10]
    out = f'{CACHE}/{name}~{key}.npy'; js = out + '.json'
    if not (os.path.exists(js) and os.path.exists(out)):
        x = shape(name, np.asarray(np.load(path, mmap_mode='r'), np.float32)); l = lufs(x)
        for f in os.listdir(CACHE):
            if f.startswith(name + '~'): os.remove(f'{CACHE}/{f}')
        np.save(out, x); json.dump(float(l), open(js, 'w'))
    return name, out, json.load(open(js))


DSEND = {'kick': (0.10, 0, 0), 'snare': (0.26, 0.10, 0), 'toms': (0.28, 0.05, 0.03), 'hats': (0.12, 0, 0), 'cym': (0.14, 0.02, 0.03), 'perc': (0.16, 0.06, 0)}


def _chunk(a):
    """sum one stretch of time: faders, pans, rides, sends, rooms"""
    i0, i1, strips, sp = a; pre = min(i0, int(4.2 * SR)); s0 = i0 - pre; n = i1 - s0
    dry = np.zeros((n, 2), np.float32); bus = [np.zeros((n, 2), np.float32) for _ in range(3)]
    for name, path, l, lev, pn, wide, ride, sends, spin in strips:
        m = np.load(path, mmap_mode='r'); x = np.asarray(m[s0:i1], np.float32)
        if not len(x) or not np.any(x[::7]): continue
        x = x * fx.db(lev - l)
        if ride:
            g = fx.db(np.interp((s0 + np.arange(0, len(x) + 256, 256)) / SR, ride[0], ride[1])); g = np.interp(np.arange(len(x)), np.arange(len(g)) * 256, g).astype(np.float32); x = x * (g[:, None] if x.ndim == 2 else g)
        if x.ndim == 1:
            if wide:
                d = int(wide * SR); z = np.zeros_like(x); z[d:] = x[:-d]; z = fx.eq(z, ('hp', 300)); x = np.stack([x + 0.45 * z, x - 0.45 * z], 1)
            else: x = np.stack([x, x], 1)
            th = (pn + 1) * np.pi / 4; x = x * np.array([np.cos(th), np.sin(th)], np.float32) * 1.4142
        elif pn: x = x * np.array([min(1, 1 - pn), min(1, 1 + pn)], np.float32)
        if spin:
            p = np.interp((s0 + np.arange(len(x))) / SR, spin[0], spin[1]).astype(np.float32); m_ = x.mean(1); w = np.abs(p)[:, None]                  # a moving pan: fold to mono as it swings out
            th = (p + 1) * np.pi / 4; x = x * (1 - w) + w * np.stack([m_ * np.cos(th), m_ * np.sin(th)], 1) * 1.4142
        dry[:len(x)] += x
        for b, sd in zip(bus, sends):
            if sd: b[:len(x)] += x * sd
    g = fx.db(np.interp((s0 + np.arange(0, n + 256, 256)) / SR, sp[0], sp[1])); g = np.interp(np.arange(n), np.arange(len(g)) * 256, g).astype(np.float32)[:, None]; bus = [b * g for b in bus]
    wet = fx.reverb(bus[0], ROOM * IRG['room']) + fx.eq(fx.reverb(bus[1], PLATE * IRG['plate']), ('hp', 220)) + fx.eq(fx.reverb(bus[2], HALL * IRG['hall']), ('hp', 160))
    return i0, (dry + wet)[pre:].astype(np.float32)


def fader(sc, n):
    """level, pan, width, rides and sends of one stem"""
    if n.startswith('dr-'): g = n.split('-')[1]; lev, pn, sends = band.DRUM[g], 0.0, DSEND[g]; keys = ('gain:drums', 'gain:' + g, 'gain:all')
    else: lev, pn = band.TRACKS[n][1:3]; sends = band.TRACKS[n][3:6]; keys = ('gain:' + n, 'gain:all')
    qs = [sorted((sc.time(b), v) for b, v in sc.ctl[k]) for k in keys if sc.ctl.get(k)]; ride = None
    if qs:
        ts = sorted({t for q in qs for t, _ in q}); ride = (ts, [sum(float(np.interp(t, [a for a, _ in q], [v for _, v in q])) for q in qs) for t in ts])
    sp = sorted((sc.time(b), v) for b, v in sc.ctl.get('pan:' + n, []))
    return lev, pn, band.WIDE.get(n), ride, sends, ([t for t, _ in sp], [v for _, v in sp]) if sp else None


def space(sc): q = sorted((sc.time(b), v) for b, v in sc.ctl.get('gain:space', [(0, 0)])); return [t for t, _ in q], [v for _, v in q]


def mix(sc, paths, T, win=None, solo=None):
    with ProcessPoolExecutor(4) as ex: st = list(ex.map(_strip, sorted(paths.items())))
    strips = []; info = {}
    for n, p, l in st:
        info[n] = round(l, 1)
        if l < -90 or (solo and n not in solo and n.split('-')[0] not in solo): continue
        strips.append((n, p, l) + fader(sc, n))
    i0, i1 = (0, int(T * SR)) if win is None else (int(win[0] * SR), int(win[1] * SR)); step = int(27 * SR)
    jobs = [(a, min(i1, a + step), strips, space(sc)) for a in range(i0, i1, step)]; out = np.zeros((i1 - i0, 2), np.float32)
    with ProcessPoolExecutor(4) as ex:
        for a, x in ex.map(_chunk, jobs): out[a - i0:a - i0 + len(x)] = x
    return out, info


MASTER_EQ = [('hp', 27, 0.7), ('ls', 110, 0.7, 0.8), ('pk', 330, 0.7, -1.2), ('pk', 2100, 0.6, -1.5), ('hs', 6500, 0.6, 5.0)]


def master(x, target=-12.8, ceiling=-1.0, gain=None):
    """gain: reuse the full-mix drive when only a window is rendered"""
    x = fx.eq(x, *MASTER_EQ); g0 = -17 - lufs(x) if gain is None else gain[0]; x = x * fx.db(g0)
    x = fx.compress(x, thr=-14, ratio=1.6, att=0.030, rel=0.25, knee=8, side_hp=110)
    x = (np.tanh(x * 1.1) / 1.1).astype(np.float32)
    if gain is None:
        g1 = 0.0
        for _ in range(2): g1 += float(np.clip(target - lufs(limit(x * fx.db(g1), ceiling)), -6, 6))
    else: g1 = gain[1]
    return limit(x * fx.db(g1) + hiss(len(x)), ceiling), (float(g0), float(g1))


def hiss(n, level=-72.0):
    """a trace of tape noise, so that the pauses are a room and not a void"""
    r = np.random.default_rng(1974).standard_normal((n, 2)).astype(np.float32); r = fx.eq(r, ('hp', 90), ('hs', 3500, 0.6, -7), ('lp', 13000)); r *= fx.db(level) / np.sqrt((r ** 2).mean())
    f = np.minimum(np.arange(n) / (0.4 * SR), np.arange(n)[::-1] / (1.6 * SR)).clip(0, 1).astype(np.float32); return r * (f * f)[:, None]


def limit(x, ceil_db):
    x = np.ascontiguousarray(x, np.float32); g = K.limiter_gain(K.true_peak(x, K.TPFIR), fx.db(ceil_db), int(0.0025 * SR), 0.09)
    return (x * g[:, None]).astype(np.float32)
