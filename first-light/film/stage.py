"""Shared stagecraft: star field, sky, Earth, text and helpers used by every shot."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
import numpy as np, math, fl
from fl import norm, rotm, radec, smooth, smoother, lerp, pulse, spline, Frame, camera
R2D = 180/math.pi; D2R = math.pi/180; RE = 6371.0
_S = np.load(fl.TEXD + "/stars.npz"); SP, SV, SC, SPLX, SHIP = (_S[k] for k in ("pos", "V", "rgb", "plx", "hip"))
_rs = np.random.RandomState(7); SPH = _rs.rand(len(SV), 3).astype(np.float32)
SCOL = np.maximum(SC.mean(1, keepdims=True) + (SC-SC.mean(1, keepdims=True))*1.25, 0.02); SCOL /= (SCOL@np.array([.2126, .7152, .0722], np.float32))[:, None]
def star_sigma(fmt): return {"wide": 0.88, "imax": 0.90, "dome": 0.80}[fmt.name]*max(0.62, fmt.W/{"wide": 3840, "imax": 4096, "dome": 4096}[fmt.name])
def stars(fr, cam, gain=1.0, vmax=9.6, gamma=0.80, vfade=None, twinkle=0.0, t=0.0, blur=0.0, rot=None, tint=(1, 1, 1), only=None, keep=None):
    """Real stars. vmax: faintest magnitude drawn; twinkle: atmospheric scintillation amount; blur: extra seeing in pixels."""
    n = int(np.searchsorted(SV, vmax)); f = fr.fmt; k = f.W/{"wide": 3840, "imax": 4096, "dome": 4096}[f.name]; V = SV[:n]
    F = (70.0*k*k*gain*(0.8 if f.dome else 1.0))*10**(-0.4*gamma*V)
    if vfade is not None: F = F*np.clip((vfade-V)/1.0+0.5, 0, 1)
    if keep is not None: F = F*keep[:n]
    pos = SP[:n] if rot is None else SP[:n]@np.asarray(rot, np.float32).T
    if twinkle:
        a, b, c = SPH[:n].T; w = 2*np.pi; s = np.sin(w*(a+t*(5+6*b)))*0.5+np.sin(w*(b+t*(9+7*c)))*0.35+np.sin(w*(c+t*(2+2*a)))*0.3; F = F*np.exp(twinkle*s)
        jit = twinkle*2.0e-4; pos = pos + jit*np.stack([np.sin(w*(c+t*(7+5*a))), np.sin(w*(a+t*(6+6*b))), np.sin(w*(b+t*(8+4*c)))], 1).astype(np.float32)
    s0 = star_sigma(f); sig = s0*(1+0.20*np.clip(3.2-V, 0, 5)); sig = np.sqrt(sig**2+(blur*k)**2)
    rgb = SCOL[:n]*F[:, None]*np.array(tint, np.float32); fr.points(cam, pos, rgb.astype(np.float32), sig)
    m = int(np.searchsorted(SV, 3.0)); fr.points(cam, pos[:m], (rgb[:m]*0.10).astype(np.float32), np.maximum(sig[:m]*5.5, 3.0*k)); fr.points(cam, pos[:m], (rgb[:m]*0.05).astype(np.float32), sig[:m]*16)
    return fr
def milkyway(fr, cam, gain=1.0, sat=1.25, floor=0.0035, tint=(1, 1, 1), hi=True): return fr.sky(cam, fl.tex("milkyway16" if hi else "milkyway"), gain=gain, sat=sat, floor=floor, tint=tint)
GC = radec(266.405, -28.936); NGP = radec(192.859, 27.128)       # galactic centre and north pole
def gal(l, b):
    l, b = l*D2R, b*D2R; y = np.cross(NGP, GC); return math.cos(b)*(math.cos(l)*GC+math.sin(l)*norm(y))+math.sin(b)*NGP
def sheet(paths, out, h=560):
    import cv2
    a = [cv2.imread(p) for p in paths]; a = [cv2.resize(x, (int(x.shape[1]*h/x.shape[0]), h), interpolation=cv2.INTER_AREA) for x in a]; cv2.imwrite(out, np.hstack(a), [cv2.IMWRITE_JPEG_QUALITY, 88])
def preview(fn, out, k=0.4, names=("wide", "imax", "dome"), h=560, **g):
    """Render fn(fmt)->(Frame, cam) in all formats at reduced size and lay the results side by side."""
    import time, cv2; o = []
    for n in names:
        f = fl.FORMATS[n].scaled(k); t = time.time(); r = fn(f); fr = r[0] if isinstance(r, tuple) else r; gr = r[1] if isinstance(r, tuple) else {}; im = fl.to_rgb8(fr, fl.grade(f, **{**gr, **g})); o.append(im); print(n, im.shape[1::-1], round(time.time()-t, 2), "s mean", round(float(im.mean()), 1), end=" | ")
    o = [cv2.resize(x, (int(x.shape[1]*h/x.shape[0]), h), interpolation=cv2.INTER_AREA) for x in o]; cv2.imwrite(out, np.hstack(o)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88]); print()
class Nebula:
    """A telescope image as a place: relief layers, plus its own stars hung at different depths."""
    def __init__(s, name, look, up, angle, relief=0.5, dmid=0.5, seed=1, near=0.55, backrel=None, edge=0.05, u0=0.5, v0=0.5):
        s.name = name; T = fl.TEXD+"/"+name; s.has_f = os.path.exists(T+"_f.bin"); s.bk = fl.ShellMap(fl.tex(name+"_b"), fl.tex(name+"_bd"), look, up, angle, 1.0, relief if backrel is None else backrel, dmid, u0, v0, edge) if os.path.exists(T+"_b.bin") else None
        s.fr = fl.ShellMap(fl.tex(name+"_f"), fl.tex(name+"_fd"), look, up, angle, 1.0, relief, dmid, u0, v0, edge) if s.has_f else None; m = s.fr or s.bk; s.m = m
        if os.path.exists(T+"_s.npz"):
            z = np.load(T+"_s.npz"); s.at = fl.tex(name+"_s"); uv = z["uv"]; s.kind = z["kind"]; s.rect = z["rect"]; s.flux = z["flux"]; s.size = z["size"]; s.core = z["core"]; rs = np.random.RandomState(seed); q = rs.rand(len(uv)); d = m.dirs(uv[:, 0], uv[:, 1]); s.surf = s._surf(uv); s.r = s.surf*(1-near*q**1.8); big = s.kind == 1; s.r[big] = s.surf[big]*(1-near*(0.25+0.75*q[big])); s.P = d*s.r[:, None]; s.k = m.scale(uv[:, 0], uv[:, 1]); e = 1e-3; s.ex = d*0; s.ex = m.dirs(uv[:, 0]+e, uv[:, 1])-m.dirs(uv[:, 0]-e, uv[:, 1]); s.ex /= np.linalg.norm(s.ex, axis=1, keepdims=True); s.uv = uv
    def _surf(s, uv):
        out = None
        for m in (s.bk, s.fr):
            if m is None: continue
            T = m.D; w, h = T.lw[0], T.lh[0]; a = fl._TC[s.name+("_bd" if m is s.bk else "_fd")][1]; ix = np.clip((uv[:, 0]*w).astype(int), 0, w-1); iy = np.clip((uv[:, 1]*h).astype(int), 0, h-1); r = m.radius((a[iy*w+ix] & 65535)/65535.)
            if m is s.fr:
                F = m.T; a = fl._TC[s.name+"_f"][1]; w, h = F.lw[0], F.lh[0]; ix = np.clip((uv[:, 0]*w).astype(int), 0, w-1); iy = np.clip((uv[:, 1]*h).astype(int), 0, h-1); al = (a[iy*w+ix] >> 24)/255.; r = np.where(al > 0.5, r, out if out is not None else r)
            out = r
        return out
    def gas(s, fr, cam, pos, gain=1.0, alpha=1.0, **k):
        if s.bk: fr.shell(cam, s.bk.params(pos, gain, alpha, 1, **k), s.bk.T, s.bk.D)
        if s.fr: fr.shell(cam, s.fr.params(pos, gain, alpha, 1, **k), s.fr.T, s.fr.D)
        return fr
    def suns(s, fr, cam, pos, gain=1.0, pgain=1.0, tint=(1, 1, 1), minr=0.10, sig=1.0, grow=1.0, keep=None):
        P = s.P-np.asarray(pos); d = np.linalg.norm(P, axis=1); f = fr.fmt; pix = (math.pi/2)/(f.W/2) if f.dome else 1/cam.f; fade = np.clip((d-minr)/(minr*1.2), 0, 1)
        if keep is not None: fade = fade*keep
        k = s.kind == 0; tw = s.m.T.w; pxu = s.k*s.r/d/pix                 # screen pixels per unit of image width
        i = np.flatnonzero(k & (fade > 0)); F = s.flux[i]*(pxu[i]**2/4e6)[:, None]*(fade[i]*gain)[:, None]*np.array(tint); s0 = np.sqrt((s.core[i]*pxu[i]*0.55)**2+(star_sigma(f)*0.85*sig)**2); fr.points(cam, P[i], F.astype(np.float32), np.minimum(s0, 6))
        i = np.flatnonzero((~k) & (fade > 0))
        if not len(i): return fr
        i = i[np.argsort(-d[i])]; n = P[i]/d[i, None]; ex = s.ex[i]-n*(s.ex[i]*n).sum(1, keepdims=True); ex /= np.linalg.norm(ex, axis=1, keepdims=True); ey = np.cross(ex, n); h = (s.size[i]*s.k[i]*s.r[i]*grow)[:, None]
        a = np.zeros(len(i), fl.SPR); a["c"] = P[i]; a["ex"] = ex*h; a["ey"] = ey*h; a["uv"] = s.rect[i]; a["rgb"] = (fade[i]*gain*pgain)[:, None]*np.array(tint); fr.sprites(cam, a, s.at); return fr
# ---- Earth ----
REGIONS = {"reg_gulf": (-98.24, 13.6, -67.52, 39.2), "reg_aden": (35.0, -2.0, 65.72, 23.6), "reg_guiana": (-64.0, -6.24, -43.52, 14.24), "nreg_gulf": (-104.0, 8.0, -65.68, 43.0), "reg_cape": (-81.9, 27.4, -79.65, 29.65)}
def geo(lon, lat, alt=0.0): lo, la = lon*D2R, lat*D2R; return (RE+alt)*np.array([math.cos(la)*math.cos(lo), math.cos(la)*math.sin(lo), math.sin(la)])
def enu(lon, lat):
    lo, la = lon*D2R, lat*D2R; e = np.array([-math.sin(lo), math.cos(lo), 0]); u = np.array([math.cos(la)*math.cos(lo), math.cos(la)*math.sin(lo), math.sin(la)]); return e, np.cross(u, e), u
def earth(fr, cam, C, M, sun, day="day_apr", region=None, night=0.0, sunI=3.4, expo=1.0, airglow=0.0, glint=1.0, mie=1.0, moon=(0, 0, 1), moonI=0.0, steps=20, nreg=None, cloud=None, cloudk=1.0, region2=None, veil=0.0):
    """C: Earth centre relative to the camera (km). M: rotation world -> Earth-fixed."""
    E = fl.Earth(); E.C[:] = C; E.M[:] = np.asarray(M, float).ravel(); E.sun[:] = norm(sun); E.sunI = sunI; E.expo = expo; E.night = night; E.airglow = airglow; E.glint = glint; E.mie = mie; E.moon[:] = norm(moon); E.moonI = moonI; E.veil = veil; E.steps = steps; E.has_night = int(night > 0); rg = region or nreg; E.has_region = 1 if region else 2 if nreg else 0; E.has_cloud = int(cloud is not None); E.cloudk = cloudk
    if rg: E.lon0, E.lat0, E.lon1, E.lat1 = [x*D2R for x in REGIONS[rg]]
    if region2: E.has_region = 3; E.has_night = 0; E.r2[:] = [x*D2R for x in REGIONS[region2]]; return fr.earth(cam, E, fl.tex(day), fl.tex(rg), fl.tex(cloud) if cloud else None, fl.tex(region2))
    return fr.earth(cam, E, fl.tex(day), fl.tex(rg) if rg else None, fl.tex(cloud) if cloud else None, fl.tex("night") if night > 0 else None)
