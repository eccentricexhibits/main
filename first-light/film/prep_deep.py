"""Hubble Ultra Deep Field, taken apart: real galaxies cut out of the picture and hung at their measured distances."""
from prep_misc import *
import cv2, csv
def cosmology(z):  # comoving distance in billions of light-years, flat universe, H0 = 67.7, Om = 0.31
    g = np.linspace(0, 16, 6000); E = np.sqrt(.31*(1+g)**3+.69); d = np.concatenate([[0], np.cumsum((1/E[1:]+1/E[:-1])/2*np.diff(g))])*299792.458/67.7*3.2616e-3; return np.interp(z, g, d)
def deep():
    im = cv2.imread(A+"img/"+[f for f in os.listdir(A+"img") if f.startswith("hudf") and f.endswith((".jpg", ".tif", ".png"))][0])[..., ::-1]; H, W = im.shape[:2]; print("hudf", W, H); L = lin(im)
    rows = [r.split("\t") for r in open(A+"cat/uvudf.tsv") if not r.startswith("#") and r.strip()]; h = [c.strip() for c in rows[0]]; D = rows[3:]; col = lambda n: np.array([float(r[h.index(n)]) if r[h.index(n)].strip() else np.nan for r in D]); ra, dec = col("RAJ2000"), col("DEJ2000"); zn = [c for c in h if c.lower().startswith("z") or "zph" in c.lower() or "zb" in c.lower()]; print("z columns", zn[:12]); zs = col("zsp"); z = np.where(np.isfinite(zs) & (zs > 0), zs, col("zph1")); mag = np.nanmin(np.stack([col("F775W"), col("F606W"), col("F850LP")]), 0); ok = np.isfinite(ra) & np.isfinite(mag); ra, dec, z, mag = ra[ok], dec[ok], z[ok], mag[ok]
    # detect sources in the picture, then register the catalogue to it (scale, turn, shift) by matching bright objects
    g = L.max(-1); g8 = cv2.GaussianBlur(g, (0, 0), 2.0); bg = np.median(g8[::7, ::7]); n, lab, st, ce = cv2.connectedComponentsWithStats((g8 > bg+.018).astype(np.uint8), connectivity=8); fl_ = np.bincount(lab.ravel(), g.ravel()); area = st[:, 4]; k = np.argsort(-fl_[1:])[:400]+1; P = ce[k]; b = np.argsort(mag)[:260]; ra0, de0 = ra.mean(), dec.mean(); q = np.stack([-(ra-ra0)*math.cos(de0*D2R)*3600, -(dec-de0)*3600], 1); from scipy.spatial import cKDTree; T = cKDTree(P); best = (0, None)
    for s in np.linspace(24, 46, 45):
        for a in np.arange(-180, 180, 1.5):
            c, s_ = math.cos(a*D2R), math.sin(a*D2R); R = s*np.array([[c, -s_], [s_, c]]); u = q[b]@R.T; sh = None
            v = P[:60, None]-u[None, :40]; v = v.reshape(-1, 2); hh, xe, ye = np.histogram2d(v[:, 0], v[:, 1], bins=[np.arange(0, W+1, 40), np.arange(0, H+1, 40)]); m = hh.max()
            if m > best[0]: i, j = np.unravel_index(hh.argmax(), hh.shape); best = (m, (s, a, xe[i]+20, ye[j]+20))
    print("coarse", best); s, a, tx, ty = best[1]; c, s_ = math.cos(a*D2R), math.sin(a*D2R); M = np.array([[s*c, -s*s_, tx], [s*s_, s*c, ty]])
    for tol in (40, 25, 14, 9, 7): u = q@M[:, :2].T+M[:, 2]; d, i = T.query(u[b]); g_ = d < tol; X = np.c_[q[b][g_], np.ones(g_.sum())]; M = np.linalg.lstsq(X, P[i[g_]], rcond=None)[0].T
    u = q@M[:, :2].T+M[:, 2]; d, i = T.query(u[b]); print("matched", (d < 7).sum(), "of", len(b), "median error px", np.median(d[d < 7]))
    np.savez(fl.TEXD+"/hudf_cat.npz", x=u[:, 0], y=u[:, 1], z=z, mag=mag, W=W, H=H)
def cut(NMAX=4200):
    """Atlas of galaxies: 256, 128 and 64 pixel cells, brightest first; plus their places, sizes and redshifts."""
    c = np.load(fl.TEXD+"/hudf_cat.npz"); W, H = int(c["W"]), int(c["H"]); im = cv2.imread(A+"img/"+[f for f in os.listdir(A+"img") if f.startswith("hudf") and f.endswith((".jpg", ".tif", ".png"))][0])[..., ::-1]; L = lin(im); del im; g = cv2.GaussianBlur(L.max(-1), (0, 0), 1.6); bg3 = np.median(L[::9, ::9].reshape(-1, 3), 0); bg = float(np.median(g[::9, ::9])); seg = (g > bg+.0085).astype(np.uint8); n, lab, st, ce = cv2.connectedComponentsWithStats(seg, connectivity=4)
    x, y, z, mag = c["x"], c["y"], c["z"], c["mag"]; ok = (x > 30) & (x < W-30) & (y > 30) & (y < H-30) & np.isfinite(z) & (z > .02) & (z < 9); x, y, z, mag = x[ok], y[ok], z[ok], mag[ok]; o = np.argsort(mag); x, y, z, mag = x[o], y[o], z[o], mag[o]; hit = lab[np.clip(y.round().astype(int), 0, H-1), np.clip(x.round().astype(int), 0, W-1)]; keep = hit > 0; x, y, z, mag, hit = x[keep][:NMAX], y[keep][:NMAX], z[keep][:NMAX], mag[keep][:NMAX], hit[keep][:NMAX]; r0 = np.clip(4+26*10**(-.2*(mag-22.5)), 5, 120); N = len(x); from scipy.spatial import cKDTree; T = cKDTree(np.c_[x, y]); S = np.zeros((8192, 8192, 3), f32); rec = []; cur = {256: [0, 0], 128: [0, 0], 64: [0, 0]}; items = []; ns = 0; st_ = []; ns = 0
    for i in range(N):
        a, b, w, h, ar = st[hit[i]]; R = int(np.clip(max(r0[i]*1.35, min(1.9*math.sqrt(ar/math.pi), r0[i]*2.6)), 9, 150)); xi, yi = int(round(x[i])), int(round(y[i])); x0, x1, y0, y1 = max(xi-R, 0), min(xi+R+1, W), max(yi-R, 0), min(yi+R+1, H); sub = L[y0:y1, x0:x1]-bg3*1.05; mk = (lab[y0:y1, x0:x1] == hit[i]).astype(f32); nb = [j for j in T.query_ball_point((x[i], y[i]), 2.4*R) if j != i and hit[j] == hit[i]]
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(f32); d = np.hypot(xx-x[i], yy-y[i])
        for j in nb: mk *= (d/r0[i]**.8 <= np.hypot(xx-x[j], yy-y[j])/r0[j]**.8)
        mk = cv2.GaussianBlur(cv2.dilate(mk, np.ones((5, 5), np.uint8)), (0, 0), 2.2)*np.clip((1-d/R)/.18, 0, 1); q = np.zeros((2*R+1, 2*R+1, 3), f32); q[y0-yi+R:y1-yi+R, x0-xi+R:x1-xi+R] = np.maximum(sub, 0)*mk[..., None]
        l_ = q.max(-1); qs = cv2.GaussianBlur(q, (0, 0), 1.3); q = qs+(q-qs)*np.clip(cv2.GaussianBlur(l_, (0, 0), 1.0)/.035, 0, 1)[..., None]
        yy, xx = np.mgrid[-R:R+1, -R:R+1].astype(f32); rr = np.hypot(xx, yy); an = np.arctan2(yy, xx); lum = q.sum(-1); lo, hi = max(.34*R, 7), max(.72*R, 12); an4 = np.abs(((an/(np.pi/2)+.5) % 1)-.5)*90; ring = (rr > lo) & (rr < hi); cr = lum[ring & (an4 < 5)].mean(); dg = lum[ring & (an4 > 25)].mean(); pk = q[R-3:R+4, R-3:R+4].max()
        star = R > 22 and cr > .012 and cr > 2.1*max(dg, .002) and pk > .5; st_.append((i, R, round(float(cr), 4), round(float(dg), 4), round(float(pk), 2), star))
        if star: ns += 1; continue
        m_ = np.zeros((2*R+1, 2*R+1), f32); m_[y0-yi+R:y1-yi+R, x0-xi+R:x1-xi+R] = mk; e = (m_ > .25) & (m_ < .75); lv = np.median(q[e]/np.maximum(m_[e], .3)[:, None], 0) if e.sum() > 8 else 0
        q = np.maximum(q-lv*np.clip(1.15*m_, 0, 1)[..., None], 0)*np.clip((m_-.05)/.6, 0, 1)[..., None]; g_ = q.mean(-1, keepdims=True); q = np.maximum(g_+(q-g_)*.86, 0)   # take away the level at the edge of the mask, so that every halo fades to nothing
        fx = q.sum()
        if fx < .15: continue
        cs = 256 if R > 75 else 128 if R > 30 else 64; items.append((cs, q, x[i], y[i], z[i], mag[i], R))
    for cs in (256, 128, 64): print(cs, sum(1 for t in items if t[0] == cs))
    X = Y = 0
    for cs in (256, 128, 64):
        for (c_, q, xx, yy, zz, mm, R) in [t for t in items if t[0] == cs]:
            if X+cs > 8192: X = 0; Y += cs
            if Y+cs > 8192: break
            m = 3 if cs == 256 else 2; S[Y+m:Y+cs-m, X+m:X+cs-m] = cv2.resize(q, (cs-2*m, cs-2*m), interpolation=cv2.INTER_AREA if 2*R+1 > cs else cv2.INTER_CUBIC).clip(0); rec.append(((X+m)/8192, (Y+m)/8192, (X+cs-m)/8192, (Y+cs-m)/8192, xx, yy, zz, mm, R, q.reshape(-1, 3).sum(0)[0]/q.sum())); X += cs
        X = 0; Y += cs
    HT = 4096 if Y <= 4096 else 8192; print("atlas height", Y, HT); S = S[:HT]; rec = np.array(rec, np.float32); rec[:, [1, 3]] *= 8192/HT; fl.make_tex("gals", S, 1, force=True); np.save(fl.TEXD+"/gals.npy", rec); print("stars left out", ns, [t[:5] for t in st_ if t[-1]][:40]); print("not stars", [t[:5] for t in st_ if not t[-1]][:20]); print("galaxies", len(rec), "z", np.percentile(rec[:, 6], [1, 25, 50, 75, 99]).round(2)); cv2.imwrite(fl.SCR+"/thumbs/gals.jpg", srgb8(1-np.exp(-1.6*S[:1536:1, :3072]))[..., ::-1])
def quiet(im, k_=1., scales=5):
    """Take the camera noise out of the photograph (0..1, as displayed) without softening the galaxies: at every scale, detail is kept where it stands above the noise around it."""
    H, W = im.shape[:2]; C = np.array([[1, 1, 1], [1, 0, -1], [1, -2, 1]], f32); C /= np.linalg.norm(C, axis=1, keepdims=True); out = np.zeros_like(im); ker = np.array([1, 4, 6, 4, 1], f32)/16
    for c in range(3):
        a = im@C[c]; o = np.zeros((H, W), f32)
        for j in range(scales):
            k = np.zeros(4*2**j+1, f32); k[::2**j] = ker; b = cv2.sepFilter2D(a, -1, k, k, borderType=cv2.BORDER_REFLECT); w = a-b; a = b
            B = 200; m = np.abs(w[:H//B*B, :W//B*B:]).reshape(H//B, B, W//B, B).transpose(0, 2, 1, 3).reshape(H//B, W//B, -1)[..., ::7]; sd = cv2.resize(cv2.medianBlur((np.median(m, -1)/.6745).astype(f32), 5), (W, H), interpolation=cv2.INTER_LINEAR)      # noise here, at this scale
            e = cv2.GaussianBlur(w*w, (0, 0), (1.6 if c == 0 else 2.4)*2**j*(.8 if j > 2 else 1)); g = np.clip(1-k_*(2.3 if c == 0 else 3.0)*sd*sd/np.maximum(e, 1e-12), 0, 1); o += w*g*np.sqrt(g)
        o += a; out += o[..., None]*C[c]
    return out
def recut():
    """Second pass over the galaxies chosen by cut(), in the same order: quieter pictures; light shared smoothly between galaxies that overlap; fragments given back to the galaxy they belong to."""
    from scipy.spatial import cKDTree
    G = np.load(fl.TEXD+"/gals.npy"); c = np.load(fl.TEXD+"/hudf_cat.npz"); im = cv2.imread(A+"img/hudf.tif")[..., ::-1].astype(f32)/255; H, W = im.shape[:2]; Q = quiet(im); lum = lambda a: a.mean(-1)
    t = np.clip(cv2.GaussianBlur(lum(Q), (0, 0), 1.2)/.55-.35, 0, 1)[..., None]; Q = np.clip(Q*(1-t)+im*t, 0, 1); del im, t; L = np.where(Q <= .04045, Q/12.92, ((Q+.055)/1.055)**2.4).astype(f32); del Q      # bright parts: the photograph itself
    small = cv2.resize(L, (W//10, H//10), interpolation=cv2.INTER_AREA); sky = np.stack([cv2.resize(cv2.GaussianBlur(cv2.erode(cv2.medianBlur(small[..., k], 5), np.ones((25, 25))), (0, 0), 14), (W, H), interpolation=cv2.INTER_LINEAR) for k in range(3)], -1); L = np.maximum(L-sky*1.02-.0006, 0); del sky; I = cv2.GaussianBlur(lum(L), (0, 0), 1.3)
    x, y, z, mag = (np.concatenate([G[:, k], c[n]]) for k, n in ((4, "x"), (5, "y"), (6, "z"), (7, "mag"))); N = len(G); d, i = cKDTree(G[:, 4:6]).query(np.c_[c["x"], c["y"]]); new = np.concatenate([np.ones(N, bool), (d > 1.5) & np.isfinite(c["mag"]) & (c["x"] > 5) & (c["x"] < W-5) & (c["y"] > 5) & (c["y"] < H-5)]); ids = np.flatnonzero(new); x, y, z, mag = x[ids], y[ids], z[ids], mag[ids]; M = len(x); r0 = np.clip(4+26*10**(-.2*(mag-22.5)), 5, 150); T = cKDTree(np.c_[x, y]); own = np.arange(M); xi, yi = x.round().astype(int), y.round().astype(int)
    def share(k, F, m=2.6):      # the part of image F that has a counterpart on the far side of galaxy k's centre, and the window it was taken in
        r = int(np.clip(m*2.1*r0[k], 14, 330)); a0, b0, a1, b1 = max(xi[k]-r, 0), max(yi[k]-r, 0), min(xi[k]+r+1, W), min(yi[k]+r+1, H); X = 2*xi[k]-np.arange(a0, a1); Y = 2*yi[k]-np.arange(b0, b1); far = np.ix_(np.clip(Y, 0, H-1), np.clip(X, 0, W-1)); A1, B1 = F[b0:b1, a0:a1], F[far]; K1, K2 = (np.clip(Sum[q_]/(I[q_]+1e-4)*2.5-.9, 0, 1) for q_ in (np.ix_(np.arange(b0, b1), np.arange(a0, a1)), far)); q = np.minimum(A1, B1); full_ = q+(np.maximum(A1, B1)-q)*np.where(A1 < B1, K1, K2)      # where a brighter neighbour covers one side, the other side counts
        d2 = (np.arange(a0, a1)-x[k])[None]**2+(np.arange(b0, b1)-y[k])[:, None]**2; rb = np.sqrt(d2).astype(int); pro = np.bincount(rb.ravel(), q.ravel())/np.maximum(np.bincount(rb.ravel()), 1); q = np.minimum(full_, np.maximum(q, 2.2*pro[rb]))      # but no more than the galaxy's own profile allows
        return (cv2.GaussianBlur(q.astype(f32), (0, 0), 1.6)*np.exp(-np.maximum(d2/(2*(2.1*r0[k])**2)-.25, 0)*1.1)).astype(f32), (1e-5*np.exp(-np.sqrt(d2)/r0[k]*2.2)).astype(f32), (a0, b0, a1, b1)
    order = np.argsort(mag); Res = I.copy(); Sum = np.full((H, W), 1e-7, f32); part = {}
    for k in order:      # brightest first; each fainter galaxy is measured on what the brighter ones leave
        t, pr, (a0, b0, a1, b1) = share(k, Res); at = float(t[yi[k]-b0-2:yi[k]-b0+3, xi[k]-a0-2:xi[k]-a0+3].mean()) if t.size else 0.; al = float(I[max(yi[k]-2, 0):yi[k]+3, max(xi[k]-2, 0):xi[k]+3].mean()); part[int(k)] = (t+pr, (a0, b0, a1, b1), at/max(al, 1e-6)); Res[b0:b1, a0:a1] = np.maximum(Res[b0:b1, a0:a1]-t, 0); Sum[b0:b1, a0:a1] += t+pr
    for i in order:      # fragments: at the same distance, or hardly brighter than the body of the galaxy they lie in
        if own[i] != i: continue
        for j in T.query_ball_point((x[i], y[i]), 1.3*r0[i]):
            if j == i or own[j] != j or mag[j] < mag[i]+.4: continue
            d = math.hypot(x[i]-x[j], y[i]-y[j]); same = np.isfinite(z[j]) and np.isfinite(z[i]) and abs(z[i]-z[j]) < .06*(1+z[i]) and d < 1.1*r0[i]
            if same or (d < .95*r0[i] and mag[j] > mag[i]+1.2 and part[int(j)][2] < .55): own[j] = i
    print("fragments given back:", (own[:N] != np.arange(N)).sum(), "of", N, "| among the 230 brightest:", (own[np.argsort(mag[:N])[:230]] != np.argsort(mag[:N])[:230]).sum()); kids = {}
    for j in range(M):
        if own[j] != j: kids.setdefault(int(own[j]), []).append(j)
    cells = []; rec = G.copy(); cs = np.zeros(N, int)
    for i in range(N):
        if own[i] != i: cells.append(None); continue
        R = int(np.clip(max(2.3*r0[i], G[i, 8]*1.25), 12, 190)); w = 2*R+1; a, b = xi[i]-R, yi[i]-R; mine = np.zeros((w, w), f32); al = np.ones((w, w), f32); full = np.zeros((w, w, 3), f32); a0, b0, a1, b1 = max(a, 0), max(b, 0), min(a+w, W), min(b+w, H); full[b0-b:b1-b, a0-a:a1-a] = L[b0:b1, a0:a1]; al[b0-b:b1-b, a0-a:a1-a] = Sum[b0:b1, a0:a1]
        for k in [i]+kids.get(i, []):
            t, (p0, q0, p1, q1), _ = part[int(k)]; u0, v0, u1, v1 = max(p0, a), max(q0, b), min(p1, a+w), min(q1, b+w)
            if u1 > u0 and v1 > v0: mine[v0-b:v1-b, u0-a:u1-a] += t[v0-q0:v1-q0, u0-p0:u1-p0]
        sh = cv2.GaussianBlur((mine/al).clip(0, 1), (0, 0), 1.0); hid = np.clip(1.6-sh*3.2, 0, 1)*np.clip(sh[::-1, ::-1]*3.2-1.6, 0, 1); yy, xx = np.mgrid[-R:R+1, -R:R+1].astype(f32); dd = np.hypot(xx, yy); q = full*sh[..., None]; q = q+(q[::-1, ::-1]-q)*hid[..., None]; ring = (dd > .80*R) & (dd < .97*R); lv = np.median(q[ring], 0); q = np.maximum(q-lv*1.05, 0)      # nothing is left at the rim
        l_ = cv2.GaussianBlur(q.mean(-1), (0, 0), 2.2); seg = (l_ > .0011).astype(np.uint8); n_, lab, st, _ = cv2.connectedComponentsWithStats(seg, connectivity=8); core = lab[R-3:R+4, R-3:R+4]; best = np.bincount(core[core > 0]).argmax() if (core > 0).any() else 0
        if best == 0: cells.append(None); continue
        m = cv2.GaussianBlur(cv2.dilate((lab == best).astype(f32), np.ones((5, 5))), (0, 0), 2.0)*np.clip(l_/.0045, 0, 1)*np.clip((1-dd/R)/.30, 0, 1); q = q*m[..., None]; g_ = q.mean(-1, keepdims=True); hw = np.clip(1-g_/.22, .02, 1); hue = (q*hw).reshape(-1, 3).sum(0); hue = hue/max(hue.mean(), 1e-9); f = .90*np.clip(l_/.03, .35, 1)[..., None]; q = np.maximum(g_*((1-f)*(1+(hue-1)*.80))+q*f, 0)      # the faint outskirts take the colour of the whole
        ext = dd[(q.max(-1) > .0012)]; r2 = int(np.clip((ext.max() if len(ext) else 6)+3, 8, R)); q = q[R-r2:R+r2+1, R-r2:R+r2+1]; cells.append(q); rec[i, 8] = r2; cs[i] = 384 if r2 > 124 else 256 if r2 > 62 else 128 if r2 > 30 else 64
    print("cells", {k: int((cs == k).sum()) for k in (384, 256, 128, 64)}, "empty", int((cs == 0).sum())); S = np.zeros((8192, 8192, 3), f32); X = Y = 0; rec[:, :4] = 8190/8192
    for size in (384, 256, 128, 64):
        for i in np.flatnonzero(cs == size):
            if X+size > 8192: X = 0; Y += size
            assert Y+size <= 8190; mg = 3 if size > 128 else 2; n = size-2*mg; q = cells[i]; S[Y+mg:Y+size-mg, X+mg:X+size-mg] = cv2.resize(q, (n, n), interpolation=cv2.INTER_AREA if len(q) > n else cv2.INTER_CUBIC).clip(0); rec[i, :4] = (X+mg)/8192, (Y+mg)/8192, (X+size-mg)/8192, (Y+size-mg)/8192; X += size
        if X: X = 0; Y += size
    HT = 4096 if Y <= 4090 else 8192; S = S[:HT]; rec[:, [1, 3]] *= 8192/HT; print("atlas", Y, HT); name = os.environ.get("FL_GALS", "gals"); fl.make_tex(name, S, 1, force=True); np.save(f"{fl.TEXD}/{name}.npy", rec); print("galaxies", int((cs > 0).sum()))
if __name__ == "__main__":
    for k in sys.argv[1:] or ["deep", "cut", "recut"]: globals()[k]()
