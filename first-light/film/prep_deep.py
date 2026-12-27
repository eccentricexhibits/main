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
if __name__ == "__main__":
    for k in sys.argv[1:] or ["deep", "cut"]: globals()[k]()
