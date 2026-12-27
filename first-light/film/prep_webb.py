"""Pictures for Act Four: Webb's first deep field, the record-breaking galaxy MoM-z14, Roman's Carina, and the air of WASP-39b."""
from neb import *
A = fl.SCR+"/assets/"
def show(name, *ims, h=520):
    o = []
    for a in ims: a = np.dstack([a]*3) if a.ndim == 2 else a; o.append(cv2.resize(np.clip(a, 0, 1).astype(f32), (int(a.shape[1]*h/a.shape[0]), h), interpolation=cv2.INTER_AREA))
    cv2.imwrite(f"{fl.SCR}/thumbs/n_{name}.jpg", (np.hstack(o)[..., ::-1]*255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 85])
def smacs():
    """Webb's First Deep Field. Every object gets one single depth, so nothing bends as the view moves: spiked stars of our own galaxy nearest, then the cluster, then the lensed galaxies far behind it."""
    a = load("smacs_webb.tif"); a = np.clip((a-.086)/(1-.086), 0, 1); H, W = a.shape[:2]; L = a.max(-1); m = (cv2.GaussianBlur(L, (0, 0), 1.6) > .085).astype(np.uint8); n, lab, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8); print("smacs", W, H, "objects", n)
    ar = st[:, 4]; big_ = ar > 14; s = np.stack([np.bincount(lab.ravel(), (a[..., c]*L).ravel(), n) for c in range(3)], 1)/np.maximum(np.bincount(lab.ravel(), L.ravel(), n), 1e-6)[:, None]; red = (s[:, 0]-s[:, 2])/np.maximum(s.max(1), 1e-3); rs = np.random.RandomState(3); cx, cy = .458*W, .515*H; rad = np.hypot(ce[:, 0]-cx, ce[:, 1]-cy)/W
    d = .10+.22*rs.rand(n)-.10*np.clip(red-.25, 0, .6); d = np.where((red < .22) & (rad < .30) & (ar > 220), .50+.05*rs.rand(n), d)            # pale ellipticals near the middle: the cluster itself
    core = cv2.morphologyEx((cv2.GaussianBlur(a.min(-1), (0, 0), 1.2) > .90).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); k, l2, s2, c2 = cv2.connectedComponentsWithStats(core); star = []
    for i in range(1, k):                                                                                  # stars show six spikes: light along the hexagon axes, dark between them
        x, y = c2[i]; r = math.sqrt(s2[i, 4]/math.pi); q = np.linspace(3.2*r+6, 9*r+22, 26); on = off = 0
        for t in (30, 90, 150, 210, 270, 330):
            f = lambda t: np.median(L[np.clip((y-q*math.sin(math.radians(t))).astype(int), 0, H-1), np.clip((x+q*math.cos(math.radians(t))).astype(int), 0, W-1)]); on += f(t)/6; off += f(t+30)/6
        if on > 1.7*off+.02 and off < .45: star.append((x, y, r)); d[lab[int(y), int(x)]] = .93
    print("spiked stars", len(star)); core_id = lab[int(cy), int(cx)]; d[core_id] = .52; D = d[lab].astype(f32); ok = (m > 0) & big_[lab]; ok = ok & (cv2.erode(m, np.ones((3, 3), np.uint8)) > 0); p = int(.30*W); pad = lambda z: cv2.copyMakeBorder(z, p, p, p, p, cv2.BORDER_REFLECT_101)
    grow = cv2.dilate(np.where(ok, D, 0).astype(f32), np.ones((13, 13), np.uint8)); known = grow > 0; D2 = pad(np.where(ok, D, grow).astype(f32)); D2 = fill(D2, pad((~known).astype(np.uint8)) > 0); D2 = cv2.GaussianBlur(D2, (0, 0), 4); c = pad(a); y, x = np.mgrid[0:c.shape[0], 0:c.shape[1]].astype(f32); o = np.hypot(np.maximum(np.abs(x-c.shape[1]/2)-W/2, 0), np.maximum(np.abs(y-c.shape[0]/2)-H/2, 0))/p; c *= (1-.55*np.clip(o, 0, 1))[..., None]
    fl.make_tex("smacs_b", np.round(np.clip(c, 0, 1)*255).astype(np.uint8), 0, force=True); fl.make_tex("smacs_bd", cv2.resize(np.dstack([D2, D2]), (2600, int(2600*c.shape[0]/c.shape[1])), interpolation=cv2.INTER_AREA), 2, force=True); show("smacs", c, D2)
def mom():
    """The COSMOS field and, 160 times deeper, the galaxy MoM-z14: three nested pictures on one centre."""
    a = cv2.imread(A+"mom/weic2603c.jpg")[..., ::-1]; H, W = a.shape[:2]; cx, cy = 14816.1, 6367.8; k = np.float32(1/255); b0 = np.array([12., 12., 11.])*k; clean = lambda z: np.clip((z.astype(f32)*k-b0)/(1-b0), 0, 1); u8 = lambda z: np.round(np.clip(z, 0, 1)*255).astype(np.uint8)
    fl.make_tex("mom0", u8(clean(cv2.resize(a, (W//3, H//3), interpolation=cv2.INTER_AREA))), 0, force=True); n = 1500; c = clean(cv2.getRectSubPix(a, (2*n, 2*n), (cx, cy))); y, x = np.mgrid[-1:1:2j*n, -1:1:2j*n]; w = np.clip((1-np.maximum(abs(x), abs(y)))/.18, 0, 1); w = (w*w*(3-2*w)).astype(f32); fl.make_tex("mom1", np.dstack([u8(c*np.sqrt(w)[..., None]), u8(w)]), 0, force=True)
    b = cv2.imread(A+"mom/weic2603a.jpg")[..., ::-1]; k_ = b.shape[1]/1500; i = b[int(292*k_):int(568*k_), int(1143*k_):int(1419*k_)]; i = cv2.resize(i, (900, 900), interpolation=cv2.INTER_AREA).astype(f32)*k; t = i[:120, :430]; i[40:125, 40:430] = i[140:225, 40:430]; i = cv2.GaussianBlur(np.clip((i-.047)/(1-.047), 0, 1), (0, 0), 2.); y, x = np.mgrid[0:900, 0:900].astype(f32); L = i.max(-1); g = L > .35; mx, my = x[g].mean(), y[g].mean(); r = np.hypot(x-mx, y-my)/430; w = np.clip((1-r)/.45, 0, 1); w = w*w*(3-2*w)
    print("smudge centre", mx/900, my/900, "peak", i.reshape(-1, 3).max(0)); fl.make_tex("mom2", np.dstack([u8(i*np.sqrt(w)[..., None]), u8(w)]), 0, force=True); np.savez(fl.TEXD+"/mom.npz", W=W, H=H, cx=cx, cy=cy, crop=2*n, smx=mx/900, smy=my/900); show("mom", clean(cv2.resize(a, (2400, 1000), interpolation=cv2.INTER_AREA)), c, i)
def carina():
    """Roman's first-light mosaic of the Carina region, stars lifted off the gas."""
    a = cv2.imread(A+"roman/carina_25.jpg")[..., ::-1]; H, W = a.shape[:2]; a = a[int(.012*H):int(.988*H), int(.0725*W):int(.9285*W)]; s = 6400/a.shape[1]; a = cv2.resize(a, (6400, int(a.shape[0]*s)), interpolation=cv2.INTER_AREA).astype(f32)/255; g, t, big = cached2("carina", lambda: lift_small(a, thr=.055, rmax=2.5, white=.82)); H, W = g.shape[:2]; bm = star_mask((H, W), big, 6) > .03; cs = fill(g, bm); L = cs.max(-1)
    y, x = np.mgrid[0:H, 0:W].astype(f32); x /= W; y /= H; hole = np.exp(-(((x-.455)/.115)**2+((y-.595)/.19)**2)**2); D = .46-.34*hole+.60*bandpass(L, [(10, 50), (40, 220)], [.45, .8])*(1-.4*hole)+.16*(blur(L, 200)-.3); D = blur(np.clip(D, .03, .97).astype(f32), 8); D = flatten(D, big, 5.5); p, q = int(.42*H), int(.20*W); pad = lambda z: cv2.copyMakeBorder(z, p, p, q, q, cv2.BORDER_REFLECT_101); c = pad(g); D2 = pad(D); Y, X = np.mgrid[0:c.shape[0], 0:c.shape[1]].astype(f32); o = np.hypot(np.maximum(np.abs(X-c.shape[1]/2)-W/2, 0)/q, np.maximum(np.abs(Y-c.shape[0]/2)-H/2, 0)/p); fade = 1-.75*np.clip(o, 0, 1)**1.3; c *= fade[..., None]
    uv = t["uv"]*[W, H]; T = [dict(t, uv=((uv+[q, p])/[c.shape[1], c.shape[0]]).astype(f32))]
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            if sx or sy:
                z = np.c_[(-uv[:, 0] if sx < 0 else 2*W-uv[:, 0]) if sx else uv[:, 0], (-uv[:, 1] if sy < 0 else 2*H-uv[:, 1]) if sy else uv[:, 1]]+[q, p]; k = (z[:, 0] > 0) & (z[:, 1] > 0) & (z[:, 0] < c.shape[1]) & (z[:, 1] < c.shape[0]); z = z[k]; e = {n_: v[k] for n_, v in t.items()}; e["uv"] = (z/[c.shape[1], c.shape[0]]).astype(f32); e["flux"] = e["flux"]*fade[z[:, 1].astype(int), z[:, 0].astype(int)][:, None]; T.append(e)
    T = {n_: np.concatenate([e[n_] for e in T]) for n_ in t}; z = f32(W/c.shape[1]); T["size"] = T["size"]*z; T["core"] = T["core"]*z; T["flux"] = T["flux"]*z*z; print("stars", len(T["uv"])); save("carina", c, D2, None, None, None, T); show("carina", a, c, D2)
def wasp():
    """Transit depth against wavelength (Eureka! reduction, JWST Transiting Exoplanet ERS team) and the best-fitting model atmosphere."""
    p = A+"wasp/d/ZENODO/"; r = [l.split() for l in open(p+"TRANSMISSION_SPECTRA_DATA/EUREKA_REDUCTION.txt") if not l.startswith("#")]; print(r[0], r[1]); hd = r[0]; v = np.array(r[1:], float); m = np.loadtxt(p+"MODEL_FITS/ScCHIMERA_MODEL.txt"); n = np.loadtxt(p+"MODEL_FITS/ScCHIMERA_MODEL_noCO2.txt"); o = np.argsort(v[:, 0]); np.savez(fl.TEXD+"/wasp.npz", data=v[o], model=m, noco2=n, cols=hd); print(v.shape, v[:, 0].min(), v[:, 0].max(), np.nanmin(v[:, 2]), np.nanmax(v[:, 2]))
if __name__ == "__main__":
    for k in sys.argv[1:]: print(k, flush=True); globals()[k]()
