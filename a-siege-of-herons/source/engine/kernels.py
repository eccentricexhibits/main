"""Sample-rate DSP loops, compiled with numba. Everything here is mono, float, 48 kHz."""
import math
import numpy as np
import numba as nb

SR = 48000
HOP = 32                       # control-rate step (1.5 kHz)

# ---------------------------------------------------------------- sinc table for resampling
_TAPS, _PH = 16, 512


def _make_table():
    t = np.zeros((_PH + 1, _TAPS))
    beta = 7.0
    for p in range(_PH + 1):
        frac = p / _PH
        for k in range(_TAPS):
            x = k - (_TAPS // 2 - 1) - frac
            w = x / (_TAPS / 2)
            win = np.i0(beta * math.sqrt(max(0.0, 1 - w * w))) / np.i0(beta) if abs(w) <= 1 else 0.0
            t[p, k] = np.sinc(x * 0.94) * 0.94 * win
        t[p] /= t[p].sum()
    return t


SINC = _make_table()


@nb.njit(cache=True, fastmath=True)
def play_sample(out, pos0, src, rate_ctl, amp_ctl, lp_ctl, loop, ls, le, start_off, table):
    """Mix a resampled note into out. rate/amp/lp are control curves, one value per HOP samples."""
    n = (len(amp_ctl) - 1) * HOP
    N = len(src)
    ph = float(start_off)
    llen = le - ls
    lpz = 0.0
    for i in range(n):
        j = pos0 + i
        c = i // HOP
        fr = (i - c * HOP) / HOP
        r = rate_ctl[c] + (rate_ctl[c + 1] - rate_ctl[c]) * fr
        a = amp_ctl[c] + (amp_ctl[c + 1] - amp_ctl[c]) * fr
        k = lp_ctl[c]
        if loop:
            while ph >= le:
                ph -= llen
        elif ph >= N - 1:
            break
        ip = int(ph)
        fp = ph - ip
        pidx = fp * 512.0
        p0 = int(pidx)
        pf = pidx - p0
        s = 0.0
        for t in range(16):
            q = ip + t - 7
            if loop and q >= le:
                q -= llen
            if 0 <= q < N:
                h = table[p0, t] + (table[p0 + 1, t] - table[p0, t]) * pf
                s += h * src[q]
        lpz += k * (s - lpz)
        if 0 <= j < len(out):
            out[j] += lpz * a
        ph += r


# ---------------------------------------------------------------- plucked string (guitars)
@nb.njit(cache=True, fastmath=True)
def string_voice(n, f_ctl, damp_ctl, ap_ctl, bright, pl_t, pl_v, pl_pos, pl_soft, pickup, seed, slide_noise, vel_fc, direct):
    """Single-delay-loop stiff string with moving pitch. pl_*: pluck times/velocity/position/softness.
    damp_ctl = T60 in seconds, ap_ctl = stiffness all-pass coefficient (control rate).
    vel_fc: corner of the integrator that turns string acceleration into what a magnetic pickup hears;
    direct: how much of the raw attack is mixed back in."""
    np.random.seed(seed)
    B = 8192
    M = B - 1
    buf = np.zeros(B)
    ex = np.zeros(B)
    out = np.zeros(n)
    lpz = 0.0
    np_ = len(pl_t)
    ip = 0
    wp = 0
    lastf = f_ctl[0]
    nzl = 0.0
    nzb = 0.0
    dcx = 0.0
    dcy = 0.0
    MA = 6
    xs = np.zeros(MA)
    ys = np.zeros(MA)
    iv = 0.0
    ki = 1 - math.exp(-2 * math.pi * vel_fc / SR)
    gi = math.sqrt(1 + (500.0 / vel_fc) ** 2)
    for i in range(n):
        c = i // HOP
        fr = (i - c * HOP) / HOP
        ac = ap_ctl[c] + (ap_ctl[c + 1] - ap_ctl[c]) * fr
        f = f_ctl[c] + (f_ctl[c + 1] - f_ctl[c]) * fr
        T60 = damp_ctl[c] + (damp_ctl[c + 1] - damp_ctl[c]) * fr
        if ip < np_ and i >= pl_t[ip]:
            v = pl_v[ip]
            P = SR / f
            soft = pl_soft[ip]
            w = max(2.0, (0.00006 + 0.00030 * soft) * SR * (1.25 - 0.5 * v))   # pulse half-width
            d = pl_pos[ip] * P
            L = int(P + 2 * w) + 2
            for k in range(min(L, B - 1)):
                e = 0.0
                x = (k - w) / w
                if -1.0 < x < 1.0:
                    e += 0.5 * (1 + math.cos(math.pi * x))
                x = (k - w - d) / w
                if -1.0 < x < 1.0:
                    e -= 0.5 * (1 + math.cos(math.pi * x))
                nzl += 0.35 * ((np.random.random() * 2 - 1) - nzl)
                e += 0.10 * (0.4 + v) * nzl * math.exp(-3.0 * k / P)
                ex[(wp + k) & M] += e * (0.18 + 0.82 * v)
            # the pick stops most of the old vibration
            for k in range(B):
                buf[k] *= 0.35
            lpz *= 0.35
            for k in range(MA):
                xs[k] *= 0.35
                ys[k] *= 0.35
            ip += 1
        w0 = 2 * math.pi * f / SR
        a = bright * min(1.0, (150.0 / f) ** 0.45)                  # shorter strings lose less treble per trip
        pd = math.atan2(a * math.sin(w0), 1 - a * math.cos(w0)) / w0
        D = SR / f - pd - MA * (1 - 2 * math.atan2(ac * math.sin(w0), 1 + ac * math.cos(w0)) / w0)
        # loop gain set at the fundamental; the in-loop DC guard keeps 0 Hz from building up
        g = 10.0 ** (-3.0 / (f * T60)) * min(1.03, math.sqrt(1 - 2 * a * math.cos(w0) + a * a) / (1 - a))
        # Lagrange-3 read
        rp = wp - D
        ir = math.floor(rp)
        x = rp - ir
        i0 = int(ir)
        ym = buf[(i0 - 1) & M]
        y0 = buf[i0 & M]
        y1 = buf[(i0 + 1) & M]
        y2 = buf[(i0 + 2) & M]
        s = (-x * (x - 1) * (x - 2) / 6) * ym + ((x + 1) * (x - 1) * (x - 2) / 2) * y0 \
            + (-(x + 1) * x * (x - 2) / 2) * y1 + ((x + 1) * x * (x - 1) / 6) * y2
        lpz += (1 - a) * (s - lpz)
        u = lpz
        for k in range(MA):
            z = ac * (u - ys[k]) + xs[k]
            xs[k] = u
            ys[k] = z
            u = z
        y = g * u + ex[wp & M]
        ex[wp & M] = 0.0
        # slide friction noise
        if slide_noise > 0:
            df = abs(f - lastf) / f * SR / 12.0
            nzb += 0.25 * ((np.random.random() * 2 - 1) - nzb)
            y += slide_noise * min(df, 1.0) * nzb * min(1.0, abs(lpz) * 6 + 0.02)
        lastf = f
        # in-loop DC guard
        dcy = y - dcx + 0.9995 * dcy
        dcx = y
        buf[wp & M] = dcy
        # pickup position comb
        pr = wp - pickup * SR / f
        q = math.floor(pr)
        xf = pr - q
        q = int(q)
        yd = buf[q & M] * (1 - xf) + buf[(q + 1) & M] * xf
        o = dcy - 0.92 * yd
        iv += ki * (o - iv)
        out[i] = gi * iv + direct * o
        wp += 1
    return out


# ---------------------------------------------------------------- oversampled valve amp
@nb.njit(cache=True, fastmath=True)
def _shape(x, asym):
    x = x + asym
    # soft knee that saturates like a valve stage
    y = math.tanh(x)
    return y - math.tanh(asym)


@nb.njit(cache=True, fastmath=True)
def valve_amp(x, g1, g2, asym, hp1, hp2, lp1, lp2, fir):
    """Two saturating stages at 4x oversampling. g1/g2 linear gains, hp/lp corner Hz."""
    OS = 4
    T = len(fir)
    K = T // OS
    n = len(x)
    out = np.zeros(n)
    hist = np.zeros(2 * K)                 # mirrored ring buffers: no wrap-around tests in the inner loops
    dh = np.zeros(2 * T)
    poly = np.zeros((OS, K))
    for o in range(OS):
        for k in range(K):
            poly[o, k] = fir[k * OS + o] * OS
    fs = SR * OS
    ah1 = math.exp(-2 * math.pi * hp1 / SR)
    ah2 = math.exp(-2 * math.pi * hp2 / fs)
    al1 = 1 - math.exp(-2 * math.pi * lp1 / fs)
    al2 = 1 - math.exp(-2 * math.pi * lp2 / fs)
    ta = math.tanh(asym)
    as2 = -0.5 * asym
    tb = math.tanh(as2)
    x1 = y1 = hx = hy = z1 = z2 = env = 0.0
    hp = K
    dp = T
    for i in range(n):
        v = ah1 * (y1 + x[i] - x1)
        x1 = x[i]
        y1 = v
        hp = K - 1 if hp == 0 else hp - 1
        hist[hp] = v
        hist[hp + K] = v
        for o in range(OS):
            u = 0.0
            for k in range(K):
                u += poly[o, k] * hist[hp + k]
            u = math.tanh(u * g1 + asym) - ta
            z1 += al1 * (u - z1)
            h = ah2 * (hy + z1 - hx)
            hx = z1
            hy = h
            env += (abs(h) - env) * 0.00012                     # power-supply sag
            w = math.tanh(h * g2 / (1.0 + 0.35 * env) + as2) - tb
            z2 += al2 * (w - z2)
            dp = T - 1 if dp == 0 else dp - 1
            dh[dp] = z2
            dh[dp + T] = z2
        s = 0.0
        for k in range(T):
            s += fir[k] * dh[dp + k]
        out[i] = s
    return out


def os_fir(taps=48, os=4):
    fc = 0.42 / os * 2                      # relative to oversampled nyquist
    k = np.arange(taps) - (taps - 1) / 2
    h = np.sinc(fc * k) * np.kaiser(taps, 7.5)
    return h / h.sum()


OSFIR = os_fir()


# ---------------------------------------------------------------- biquads and one-poles
@nb.njit(cache=True, fastmath=True)
def biquad(x, b0, b1, b2, a1, a2):
    y = np.empty_like(x)
    z1 = 0.0
    z2 = 0.0
    for i in range(len(x)):
        v = x[i]
        o = b0 * v + z1
        z1 = b1 * v - a1 * o + z2
        z2 = b2 * v - a2 * o
        y[i] = o
    return y


@nb.njit(cache=True, fastmath=True)
def svf_sweep(x, fc_ctl, q, mode):
    """TPT state-variable filter with moving cutoff. mode 0 lp, 1 bp, 2 hp"""
    y = np.empty_like(x)
    s1 = 0.0
    s2 = 0.0
    k = 1.0 / q
    for i in range(len(x)):
        c = i // HOP
        fr = (i - c * HOP) / HOP
        fc = fc_ctl[c] + (fc_ctl[c + 1] - fc_ctl[c]) * fr
        g = math.tan(math.pi * min(fc, 20000.0) / SR)
        a1 = 1 / (1 + g * (g + k))
        v3 = x[i] - s2
        v1 = a1 * s1 + g * a1 * v3
        v2 = s2 + g * v1
        s1 = 2 * v1 - s1
        s2 = 2 * v2 - s2
        y[i] = v2 if mode == 0 else (v1 if mode == 1 else x[i] - k * v1 - v2)
    return y


# ---------------------------------------------------------------- three-oscillator ladder synth
@nb.njit(cache=True, fastmath=True)
def _blep(t, dt):
    if t < dt:
        x = t / dt
        return x + x - x * x - 1.0
    if t > 1.0 - dt:
        x = (t - 1.0) / dt
        return x * x + x + x + 1.0
    return 0.0


@nb.njit(cache=True, fastmath=True)
def ladder_synth(n, f_ctl, amp_ctl, cut_ctl, res, det, lev, pw, shape, noise, drive, seed):
    """det: cents per oscillator; shape 0 saw, 1 pulse, 2 triangle-ish; returns mono."""
    np.random.seed(seed)
    out = np.zeros(n)
    ph = np.array([0.13, 0.57, 0.81])
    dr = np.zeros(3)
    s1 = s2 = s3 = s4 = 0.0
    mult = np.empty(3)
    for o in range(3):
        mult[o] = 2 ** (det[o] / 1200)
    tri = np.zeros(3)
    for i in range(n):
        c = i // HOP
        fr = (i - c * HOP) / HOP
        amp = amp_ctl[c] + (amp_ctl[c + 1] - amp_ctl[c]) * fr
        f = f_ctl[c] + (f_ctl[c + 1] - f_ctl[c]) * fr
        fc = cut_ctl[c] + (cut_ctl[c + 1] - cut_ctl[c]) * fr
        x = 0.0
        for o in range(3):
            if lev[o] == 0:
                continue
            if i % 64 == 0:                                       # slow analogue drift
                dr[o] = 0.9996 * dr[o] + 0.00003 * (np.random.random() * 2 - 1)
            dt = f * mult[o] * (1 + dr[o]) / SR
            p = ph[o]
            sh = shape[o]
            if sh == 0:
                v = 2 * p - 1 - _blep(p, dt)
            else:
                v = 1.0 if p < pw else -1.0
                v += _blep(p, dt)
                q = p - pw
                if q < 0:
                    q += 1
                v -= _blep(q, dt)
                if sh == 2:
                    tri[o] = 0.9985 * tri[o] + 4 * dt * v
                    v = tri[o]
            x += lev[o] * v
            p += dt
            if p >= 1:
                p -= 1
            ph[o] = p
        x += noise * (np.random.random() * 2 - 1)
        x *= drive
        for _ in range(2):                                          # 2x oversampled ladder
            g = math.tan(math.pi * min(fc, 18000.0) / (2 * SR))
            G = g / (1 + g)
            G4 = G * G * G * G
            S = (G * G * G * s1 + G * G * s2 + G * s3 + s4) / (1 + g)
            u = (x * (1 + 0.35 * res) - res * S) / (1 + res * G4)
            u = math.tanh(u)
            v = (u - s1) * G
            y = v + s1
            s1 = y + v
            v = (y - s2) * G
            y = v + s2
            s2 = y + v
            v = (y - s3) * G
            y = v + s3
            s3 = y + v
            v = (y - s4) * G
            y = v + s4
            s4 = y + v
        out[i] = y * amp
    return out


@nb.njit(cache=True)
def mono_ctl(m, tt, idx, t, d, p, v, leg, frm, gl, att, dec, sus, rel):
    """keyboard logic of a one-voice synth: glide, legato-aware envelope, held velocity (control rate)"""
    P = np.zeros(m)
    A = np.zeros(m)
    V = np.zeros(m)
    st = HOP / SR
    cur = p[0]
    e = 0.0
    low = 0.0
    stage = 0
    k = -1
    nx = 0
    for j in range(m):
        while nx < len(idx) and idx[nx] == j:
            if not (leg[nx] and k >= 0):              # struck again: damp quickly (not instantly, that ticks), then attack
                stage = -1 if e > 0.02 else 0
                low = e * 0.3
            k = nx
            if k == 0:
                cur = p[0] + frm[0]
            nx += 1
        if k < 0:
            P[j] = cur
            continue
        cur += (p[k] - cur) * (1 - math.exp(-st / max(gl[k] * 0.45, 1e-4)))
        P[j] = cur
        if tt[j] - t[k] < d[k]:
            if stage == -1:
                e *= math.exp(-st / 0.0035)
                if e <= low:
                    stage = 0
            elif stage == 0:
                e += st / att
                if e >= 1:
                    e = 1.0
                    stage = 1
            else:
                e += (sus - e) * (1 - math.exp(-st / dec))
        else:
            e *= math.exp(-st / rel)
            stage = 1
        A[j] = e
        V[j] = v[k]
    return P, A, V


# ---------------------------------------------------------------- dynamics
@nb.njit(cache=True, fastmath=True)
def compress_gain(det, thr_db, ratio, att, rel, knee):
    """Feed-forward compressor; returns linear gain per sample from a detector signal."""
    n = len(det)
    g = np.empty(n, dtype=np.float32)
    aa = math.exp(-1 / (att * SR))
    ar = math.exp(-1 / (rel * SR))
    e = 0.0
    for i in range(n):
        lv = 20 * math.log10(abs(det[i]) + 1e-9)
        o = lv - thr_db
        if 2 * o < -knee:
            r = 0.0
        elif 2 * abs(o) <= knee:
            r = (1 / ratio - 1) * (o + knee / 2) ** 2 / (2 * knee)
        else:
            r = (1 / ratio - 1) * o
        if r < e:
            e = aa * e + (1 - aa) * r
        else:
            e = ar * e + (1 - ar) * r
        g[i] = 10 ** (e / 20)
    return g


@nb.njit(cache=True, fastmath=True)
def limiter_gain(peak, ceil, look, rel):
    """Look-ahead brickwall gain curve. peak: per-sample abs peak (max of channels)."""
    n = len(peak)
    g = np.ones(n, dtype=np.float32)
    # required gain, then sliding minimum over the look-ahead window
    dq = np.empty(n, dtype=np.int64)
    h = 0
    t = 0
    req = np.empty(n, dtype=np.float32)
    for i in range(n):
        req[i] = min(1.0, ceil / (peak[i] + 1e-12))
    ar = math.exp(-1 / (rel * SR))
    mn = np.empty(n, dtype=np.float32)
    for i in range(n + look):
        if i < n:
            while t > h and req[dq[t - 1]] >= req[i]:
                t -= 1
            dq[t] = i
            t += 1
        j = i - look
        if j >= 0:
            while dq[h] < j:
                h += 1
            mn[j] = req[dq[h]]
    # smooth: box average of the min over the window gives a click-free attack
    e = 1.0
    acc = 0.0
    tmp = np.empty(n, dtype=np.float32)
    for i in range(n):
        if mn[i] < e:
            e = mn[i]
        else:
            e = ar * e + (1 - ar) * mn[i]
            if e > mn[i]:
                e = mn[i]
        tmp[i] = e
    for i in range(n):
        acc += tmp[i]
        if i >= look:
            acc -= tmp[i - look]
            g[i] = acc / look
        else:
            g[i] = acc / (i + 1)
    return g


@nb.njit(cache=True, fastmath=True)
def var_delay(x, d_ctl):
    """Moving delay line (samples, control rate): tape wow, chorus, doppler."""
    n = len(x)
    y = np.zeros_like(x)
    for i in range(n):
        c = i // HOP
        fr = (i - c * HOP) / HOP
        d = d_ctl[c] + (d_ctl[c + 1] - d_ctl[c]) * fr
        p = i - d
        ip = math.floor(p)
        t = p - ip
        ip = int(ip)
        if ip < 1 or ip + 2 >= n:
            continue
        ym, y0, y1, y2 = x[ip - 1], x[ip], x[ip + 1], x[ip + 2]
        c1 = 0.5 * (y1 - ym)
        c2 = ym - 2.5 * y0 + 2 * y1 - 0.5 * y2
        c3 = 0.5 * (y2 - ym) + 1.5 * (y0 - y1)
        y[i] = ((c3 * t + c2) * t + c1) * t + y0
    return y


@nb.njit(cache=True, fastmath=True, parallel=True)
def true_peak(x, fir):
    """per-sample absolute peak of a stereo signal, looking between samples at 4x"""
    n = x.shape[0]
    K_ = len(fir) // 4
    out = np.empty(n, dtype=np.float32)
    for i in nb.prange(n):
        m = 0.0
        for c in range(x.shape[1]):
            a = abs(x[i, c])
            if a > m:
                m = a
            if i > K_ and i < n - K_:
                for o in range(1, 4):
                    s = 0.0
                    for k in range(K_):
                        s += fir[k * 4 + o] * x[i + K_ // 2 - k, c]
                    s = abs(s * 4)
                    if s > m:
                        m = s
        out[i] = m
    return out


def _tp_fir(taps=48):
    k = np.arange(taps) - taps / 2
    h = np.sinc(k / 4) * np.kaiser(taps, 6.0) / 4
    return (h / h.sum()).astype(np.float64)


TPFIR = _tp_fir()
