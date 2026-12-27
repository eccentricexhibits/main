"""Build the naked-eye and telescopic star field from the Hipparcos (I/239) and Tycho-2 (I/259) catalogues."""
import numpy as np, sys, os
W = os.environ.get("FL_WORK") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work"); C = W + "/assets/cat/"
def rows(p, n):
    out = []; body = False
    for l in open(p, errors="replace"):
        if l.startswith("---"): body = True; continue
        if not body or l[0] in "#\n": continue
        f = l.rstrip("\n").split("\t")
        if len(f) >= n:
            try: out.append([float(x) if x.strip() else np.nan for x in f[:n]])
            except ValueError: pass
    return np.array(out)
def bv_rgb(bv):
    """B-V colour index -> linear sRGB of the matching black body (Ballesteros 2012 temperature; Planck x CIE fits)."""
    bv = np.clip(np.nan_to_num(bv, nan=0.6), -0.35, 1.9); T = 4600*(1/(0.92*bv+1.7)+1/(0.92*bv+0.62)); l = np.arange(380, 781, 5)*1e-9; g = lambda x, m, a, b: np.exp(-0.5*((x-m)/np.where(x < m, a, b))**2); n = l*1e9
    X = 1.056*g(n, 599.8, 37.9, 31.0)+0.362*g(n, 442.0, 16.0, 26.7)-0.065*g(n, 501.1, 20.4, 26.2); Y = 0.821*g(n, 568.8, 46.9, 40.5)+0.286*g(n, 530.9, 16.3, 31.1); Z = 1.217*g(n, 437.0, 11.8, 36.0)+0.681*g(n, 459.0, 26.0, 13.8)
    B = 1/(l[None]**5*(np.exp(0.014388/(l[None]*T[:, None]))-1)); xyz = np.stack([(B*q).sum(1) for q in (X, Y, Z)], 1); rgb = xyz@np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]).T
    rgb = np.maximum(rgb, 0); rgb /= (rgb@[0.2126, 0.7152, 0.0722])[:, None]; return rgb
h = rows(C+"hip.tsv", 6); h = h[np.isfinite(h[:, 1]) & np.isfinite(h[:, 3])]; t = rows(C+"tyc.tsv", 4); t = t[np.isfinite(t[:, 0]) & np.isfinite(t[:, 3])]
def vec(ra, de): r, d = np.radians(ra), np.radians(de); return np.stack([np.cos(d)*np.cos(r), np.cos(d)*np.sin(r), np.sin(d)], 1)
hv = vec(h[:, 1], h[:, 2]); tv = vec(t[:, 0], t[:, 1])
from scipy.spatial import cKDTree
d, _ = cKDTree(hv).query(tv, distance_upper_bound=4e-5); new = ~np.isfinite(d); t, tv = t[new], tv[new]
tb = 0.85*(t[:, 2]-t[:, 3]); tV = t[:, 3]-0.09*(t[:, 2]-t[:, 3])
pos = np.vstack([hv, tv]); V = np.r_[h[:, 3], np.where(np.isfinite(tV), tV, t[:, 3])]; bv = np.r_[h[:, 4], tb]; plx = np.r_[h[:, 5], np.full(len(t), np.nan)]; hip = np.r_[h[:, 0], np.zeros(len(t))]
o = np.argsort(V); np.savez(W+"/tex/stars.npz", pos=pos[o].astype(np.float32), V=V[o].astype(np.float32), rgb=bv_rgb(bv[o]).astype(np.float32), plx=plx[o].astype(np.float32), hip=hip[o].astype(np.int32))
print(len(V), "stars; brighter than 6.5:", (V < 6.5).sum(), " brightest:", [(int(hip[i]), round(float(V[i]), 2)) for i in o[:6]])
