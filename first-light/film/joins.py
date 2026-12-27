"""Remove the joins between satellite passes from a day of VIIRS imagery.

One satellite's passes meet along a ruler-straight line where clouds are cut off.  A sister satellite (NOAA-20) flies the same orbit half a revolution away,
so on the same day it looked straight down on exactly those places.  Along each join a strip of its picture is laid in:
  1. the join is predicted from the orbit (points equally far from two successive ground tracks) and then followed to the pixel,
  2. haze and sun glint in the strip are matched to the picture on both sides,
  3. the strip is cut along paths where both pictures agree, away from cloud edges, and blended in softly."""
import numpy as np, cv2
INC, STEP = np.radians(98.74), 360*101.44/1440                                   # inclination; degrees of longitude between successive passes
def _vec(lo, la): lo, la = np.radians(lo), np.radians(la); return np.stack([np.cos(la)*np.cos(lo), np.cos(la)*np.sin(lo), np.sin(la)], -1)
def curve(lats):
    """Longitude of the join at each latitude, relative to the node of the eastern pass."""
    u = np.linspace(-np.pi/2, np.pi/2, 721); la = np.degrees(np.arcsin(np.sin(INC)*np.sin(u))); lo = np.degrees(np.unwrap(np.arctan2(np.cos(INC)*np.sin(u), np.cos(u))))-STEP*u/(2*np.pi); A, B = _vec(lo, la), _vec(lo-STEP, la); out = np.full(len(lats), np.nan)
    for i, p in enumerate(lats):
        x = np.interp(p, la, lo); s = np.linspace(x-STEP-2, x+2, 1200); v = _vec(s, np.full_like(s, p)); d = (v@A.T).max(1)-(v@B.T).max(1); j = np.where((d[:-1] < 0) & (d[1:] >= 0))[0]
        if len(j): out[i] = s[j[0]]-d[j[0]]*(s[1]-s[0])/(d[j[0]+1]-d[j[0]])
    return out
def trace(im, bb, phase, reach, lat):
    """Every join in the picture as (rows, columns): the sharpest continuous step within `reach` degrees of the predicted line, smoothed."""
    H, W = im.shape[:2]; lo0, la0, lo1, la1 = bb; px = (lo1-lo0)/W; R = max(8, int(reach/px)); ys = np.arange(H); la = la1-(ys+.5)*px; k = (la > lat[0]) & (la < lat[1]); yy, la = ys[k], la[k]; g = np.linspace(la[-1], la[0], 160); C = np.interp(la[::-1], g, curve(g))[::-1]; out = []
    for q in range(-9, 10):
        x0 = (C+phase+q*STEP-lo0)/px; m = np.isfinite(x0) & (x0 > R+4) & (x0 < W-R-5)
        if m.sum() < 200: continue
        y, c = yy[m], np.round(x0[m]).astype(int); v = im[y[:, None], c[:, None]+np.arange(-R-3, R+4)[None]].astype(np.float32).mean(2); d = np.minimum(np.abs(v[:, 2:]-v[:, :-2]), 40)[:, 1:2*R+2]; s = cv2.blur(d/(cv2.blur(d, (21, 7))+2.), (1, 5)); acc = s.copy(); src = np.zeros(s.shape, np.int8)
        for i in range(1, len(s)): p = acc[i-1]; t = np.stack([np.append(-1e9, p[:-1])-.6, p, np.append(p[1:], -1e9)-.6]); j = t.argmax(0); acc[i] += t[j, np.arange(s.shape[1])]; src[i] = j-1
        j = int(acc[-1].argmax()); P = np.zeros(len(s), int)
        for i in range(len(s)-1, -1, -1): P[i] = j; j += int(src[i][j])
        t = np.linspace(-1, 1, len(s)); sc = np.minimum(s[np.arange(len(s)), P], 3); w = np.ones(len(s))
        for _ in range(6): f = np.polynomial.legendre.legval(t, np.polynomial.legendre.legfit(t, P-R, 4, w=w*sc)); w = 1/(1+((P-R-f)/2.)**2)
        out.append((y, c+f))
    return out
def _field(S, N, use, bh, bw):
    """Per block: the typical clear-sky difference S-N and the darkest usual tone of S. Clouds are left out; gaps are filled from the nearest blocks."""
    h, w = use.shape; nh, nw = max(1, round(h/bh)), max(1, round(w/bw)); ye, xe = np.linspace(0, h, nh+1).astype(int), np.linspace(0, w, nw+1).astype(int); M = np.zeros((nh, nw, 6), np.float32); k = np.zeros((nh, nw), np.float32); ls, ln = S.mean(2), N.mean(2)
    for i in range(nh):
        for j in range(nw):
            b = (slice(ye[i], ye[i+1]), slice(xe[j], xe[j+1])); u = use[b]
            if u.sum() < 8: continue
            ps, pn = np.percentile(ls[b][u], 25), np.percentile(ln[b][u], 25)
            if ps > 105 or pn > 140: continue
            c = u & (ls[b] < ps+20) & (ln[b] < pn+20)
            if c.sum() >= 6: s_, n_ = S[b][c], N[b][c]; M[i, j, :3] = np.median(s_-n_, 0); M[i, j, 3:] = np.percentile(s_, 12, axis=0); k[i, j] = c.sum()/u.size
    out, left = np.zeros_like(M), np.ones((nh, nw), np.float32)
    for g in (.8, 1.6, 3.2, 6.4, 13., 40.): q = cv2.GaussianBlur(k, (0, 0), g); f = np.stack([cv2.GaussianBlur(M[..., c]*k, (0, 0), g) for c in range(6)], 2)/np.maximum(q, 1e-7)[..., None]; a = np.minimum(np.clip(q/.10, 0, 1), left) if g < 40 else left; out += f*a[..., None]; left = left-a
    return cv2.resize(out, (w, h), interpolation=cv2.INTER_LINEAR)
def _cut(E, wob):
    """Cheapest top-to-bottom path through a cost picture."""
    acc = E.copy(); src = np.zeros(E.shape, np.int8); n = np.arange(E.shape[1])
    for i in range(1, len(E)): p = acc[i-1]; t = np.stack([np.append(1e9, p[:-1])+wob, p, np.append(p[1:], 1e9)+wob]); j = t.argmin(0); acc[i] += t[j, n]; src[i] = j-1
    j = int(acc[-1].argmin()); P = np.zeros(len(E), int)
    for i in range(len(E)-1, -1, -1): P[i] = j; j += int(src[i][j])
    return P
def heal(im, other, bb, phase, reach=.25, lat=(-58, 61), inner=25., outer=120., soft=9., wide=190., bgr=False):
    """Lay the sister satellite's picture along every join of `im` (changed in place). Distances in kilometres."""
    H, W = im.shape[:2]; lo0, la0, lo1, la1 = bb; px = (lo1-lo0)/W; ease = lambda a: (lambda t: t*t*(3-2*t))(np.clip(a, 0, 1)); J = trace(im, bb, phase, reach, lat)
    for y, x in J:
        K = (px*111.32*np.cos(np.radians(la1-(y+.5)*px))).astype(np.float32); X = np.round(x).astype(int); R = int(wide/K.min()); o = np.arange(-R, R+1); ix = X[:, None]+o[None]; good = (ix >= 0) & (ix < W); ix = np.clip(ix, 0, W-1); iy = y[:, None]; d = ((o[None]-(x-X)[:, None])*K[:, None]).astype(np.float32); h, w = d.shape
        S, N = im[iy, ix].astype(np.float32), other[iy, ix].astype(np.float32); lit = (N.max(2) > 3) & (S.max(2) > 3) & good; m = np.minimum(S, N); r, g, b = (m[..., 2], m[..., 1], m[..., 0]) if bgr else (m[..., 0], m[..., 1], m[..., 2])
        sea = cv2.medianBlur(((b >= g-1) | ((g+b)*.5 > r*1.35)).astype(np.uint8), 5) > 0; F = N.copy(); bk = 14. if px < .01 else 34.; bh, bw = bk/(px*111.32), bk/K.mean(); del m, r, g, b
        for part in (sea, ~sea):                                                                 # sun glint and haze differ between the two pictures, and differ again between sea and land
            A = np.concatenate([_field(S[:, :R-1], N[:, :R-1], (part & lit)[:, :R-1], bh, bw), np.zeros((h, 3, 6), np.float32), _field(S[:, R+2:], N[:, R+2:], (part & lit)[:, R+2:], bh, bw)], 1); A[:, R-1:R+1] = A[:, R-2:R-1]; A[:, R+1] = A[:, R+2]
            n = max(2, int(8/K.mean())); st = A[:, R+2:R+2+n].mean(1)-A[:, R-1-n:R-1].mean(1); q = 3*n; st = np.stack([np.convolve(np.pad(st[:, c], q, mode="edge"), np.hanning(2*q+1)/q, "valid") for c in range(6)], 1)
            A += st[:, None]*np.where(d < 0, ease((d+85)/85)*.5, -ease((85-d)/85)*.5)[..., None]  # what the two passes themselves disagree on is spread over a wide band
            G = np.maximum(N+A[..., :3]*(1-N.mean(2, keepdims=True)/255), A[..., 3:]*.9 if part is sea else 0); F[part] = G[part]; del A, G
        np.clip(F, 0, 255, out=F)
        c = np.minimum(np.abs(S-F).sum(2), 160); c = cv2.GaussianBlur(c, (0, 0), max(1., 2/K.mean()))+.06*np.maximum(S, F).mean(2)+(~lit)*400.; q = max(1, int(round(1.0/K.mean())))
        def path(lo, hi): e = cv2.resize(np.where((d >= lo) & (d <= hi), c, 1e5).astype(np.float32), (w//q, h//q), interpolation=cv2.INTER_AREA); return np.interp(np.arange(h), (np.arange(h//q)+.5)*h/(h//q)-.5, (_cut(e, 3.)+.5)*w/(w//q)-.5)[:, None]
        f = soft/K[:, None]; j = np.arange(w)[None]; m = ease((j-path(-outer, -inner)+f)/(2*f))*ease((path(inner, outer)+f-j)/(2*f)); m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(.8, 1.5/K.mean()))*lit)[..., None]
        im[iy, ix] = np.where(good[..., None], np.clip(S*(1-m)+F*m+.5, 0, 255), im[iy, ix]).astype(np.uint8)
    return J
