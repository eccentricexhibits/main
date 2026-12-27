"""Pictures for Act Four: Webb's first deep field, the record-breaking galaxy MoM-z14, Roman's Carina, and the air of WASP-39b."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from neb import *
A = fl.SCR+"/assets/"
def show(name, *ims, h=520):
    o = []
    for a in ims: a = np.dstack([a]*3) if a.ndim == 2 else a; o.append(cv2.resize(np.clip(a, 0, 1).astype(f32), (int(a.shape[1]*h/a.shape[0]), h), interpolation=cv2.INTER_AREA))
    cv2.imwrite(f"{fl.SCR}/thumbs/n_{name}.jpg", (np.hstack(o)[..., ::-1]*255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 85])
def directional(a, deg, n=19, step=8):
    """Median along lines in one direction (deg, counter-clockwise from the right), over about n*step pixels: keeps only long straight streaks."""
    H, W = a.shape[:2]; D = int(math.hypot(H, W))//step*step+step; M = cv2.getRotationMatrix2D((W/2, H/2), -deg, 1.); M[:, 2] += [D/2-W/2, D/2-H/2]; r = cv2.warpAffine(a, M, (D, D), flags=cv2.INTER_LINEAR); r = r.reshape(D, D//step, step, -1).mean(2); k = n//2; o = np.empty_like(r); z = np.pad(r, ((0, 0), (k, k), (0, 0)), mode="edge")
    for i in range(0, D, 512): v = np.lib.stride_tricks.sliding_window_view(z[i:i+512], n, axis=1); o[i:i+512] = np.median(v, -1)
    ridge = lambda z: np.maximum(z-np.median(np.stack([np.roll(z, q, 0) for q in (-26, -20, -15, 15, 20, 26)], -1), -1), 0); o = np.minimum(ridge(o), ridge(cv2.blur(r, (3, 1)).reshape(r.shape))); o = cv2.resize(o, (D, D), interpolation=cv2.INTER_LINEAR); return cv2.warpAffine(o, cv2.invertAffineTransform(M), (W, H), flags=cv2.INTER_LINEAR)
def spiked(a, L):
    """Stars show six spikes: light along the hexagon axes, dark between them. Returns (x, y, radius of the burnt-out core)."""
    H, W = L.shape; core = cv2.morphologyEx((cv2.GaussianBlur(a.min(-1), (0, 0), 1.2) > .90).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); k, l2, s2, c2 = cv2.connectedComponentsWithStats(core); star = []
    for i in range(1, k):
        x, y = c2[i]; r = math.sqrt(s2[i, 4]/math.pi); q = np.linspace(3.2*r+6, 9*r+22, 26); on = off = 0
        for t in (30, 90, 150, 210, 270, 330):
            f = lambda t: np.median(L[np.clip((y-q*math.sin(math.radians(t))).astype(int), 0, H-1), np.clip((x+q*math.cos(math.radians(t))).astype(int), 0, W-1)]); on += f(t)/6; off += f(t+30)/6
        if on > 1.7*off+.02 and off < .45: star.append((x, y, r))
    return star
def smacs():
    """Webb's First Deep Field, set into another real Webb field (the one that holds MoM-z14) so that a dome has sky beyond its edges.
    Every object gets one single depth, so nothing bends as the view moves: spiked stars of our own galaxy nearest, then the cluster, then the lensed galaxies far behind it.
    Each takes its whole halo with it; what stays behind is a smooth, dark background."""
    from prep_deep import quiet
    a = load("smacs_webb.tif"); a = np.clip((a-.086)/(1-.086), 0, 1); H0, W0 = a.shape[:2]; q_ = quiet(a, 1., 3); t = np.clip(cv2.GaussianBlur(q_.mean(-1), (0, 0), 1.2)/.40-.20, 0, 1)[..., None]; a = np.clip(q_*(1-t)+a*t, 0, 1); del q_, t
    # spikes of stars that stand outside the picture: long, straight, blue, and not led by any star in it
    st_ = spiked(a, a.max(-1)); keep = np.zeros((H0, W0), np.uint8); print("stars in the picture", len(st_), "brightest", sorted([(round(r), int(x), int(y)) for x, y, r in st_])[::-1][:12])
    for x, y, r in st_:
        for t in (30, 90, 150, 210, 270, 330): l = min(75*r+60, 2600); cv2.line(keep, (int(x), int(y)), (int(x+l*math.cos(math.radians(t))), int(y-l*math.sin(math.radians(t)))), 1, int(16+.9*r))
        cv2.circle(keep, (int(x), int(y)), int(5*r+12), 1, -1)
    kp = 1-cv2.GaussianBlur(keep.astype(f32), (0, 0), 4); gone = 0
    for t in (90, 30, 150): d_ = directional(a, t); blue = np.clip((d_[..., 2]-1.25*d_[..., 0])/np.maximum(d_[..., 2], .004)*3, 0, 1)*np.clip(d_[..., 2]/.006-.5, 0, 1); d_ = d_*(blue*kp*np.clip(1.6-a.max(-1)*4, 0, 1))[..., None]; gone += float((d_.max(-1) > .01).mean()); a = np.maximum(a-1.06*d_, 0)
    print("spikes without a star: %.2f%% of the picture" % (gone*100)); p = int(.30*W0); x0, y0 = 14300, 1900; m0 = cv2.imread(A+"mom/weic2603c.jpg")[y0:y0+H0+2*p, x0:x0+W0+2*p, ::-1].astype(f32)/255; b0 = np.array([12., 12., 11.], f32)/255
    c = np.clip((m0-b0)/(1-b0), 0, 1); del m0; H, W = c.shape[:2]; y, x = np.mgrid[0:H0, 0:W0].astype(f32); e = np.minimum(np.minimum(x, W0-1-x), np.minimum(y, H0-1-y)); w = np.clip(e/90, 0, 1); w = (w*w*(3-2*w))[..., None]; c[p:p+H0, p:p+W0] = c[p:p+H0, p:p+W0]*(1-w)+a*w; a = c; del x, y, e
    L = a.max(-1); cx, cy = p+.512*W0, p+.505*H0
    # the arcs: thin red-gold streaks lying round the cluster, at right angles to its centre
    v = cv2.GaussianBlur(L, (0, 0), 1.2)-cv2.GaussianBlur(L, (0, 0), 16); q = (v > .030).astype(np.uint8); n, lb, st, ce = cv2.connectedComponentsWithStats(q, connectivity=8); yy, xx = np.nonzero(q); l = lb[yy, xx]; N = np.maximum(np.bincount(l, minlength=n), 1); mx, my = np.bincount(l, xx, n)/N, np.bincount(l, yy, n)/N; dx, dy = xx-mx[l], yy-my[l]; A_, B_, C_ = np.bincount(l, dx*dx, n)/N, np.bincount(l, dx*dy, n)/N, np.bincount(l, dy*dy, n)/N; t = np.sqrt((A_-C_)**2/4+B_**2); l1, l0 = (A_+C_)/2+t, np.maximum((A_+C_)/2-t, .05); th = .5*np.arctan2(2*B_, A_-C_); ang = np.arctan2(my-cy, mx-cx); tan = np.abs(np.sin(th-ang)); R_ = np.hypot(mx-cx, my-cy)/W0
    s = np.stack([np.bincount(l, a[yy, xx, c_], n) for c_ in range(3)], 1)/N[:, None]; warm = (s[:, 0]-s[:, 2])/np.maximum(s.max(1), 1e-3); good = (N > 45) & (l1/l0 > 5.0) & (tan > .80) & (R_ > .035) & (R_ < .30) & (warm > .10) & (l1 < 9000); print("arcs", good.sum()); M = cv2.GaussianBlur(cv2.dilate((good[lb] & (q > 0)).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(f32), (0, 0), 2.2); del lb, q, v
    m = ((cv2.GaussianBlur(L, (0, 0), 1.6) > .085) | (M > .55)).astype(np.uint8); n, lab, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8); n0, st0 = n, st; print("smacs", W, H, "objects", n)
    ar = ar0 = st[:, 4]; s = np.stack([np.bincount(lab.ravel(), (a[..., c_]*L).ravel(), n) for c_ in range(3)], 1)/np.maximum(np.bincount(lab.ravel(), L.ravel(), n), 1e-6)[:, None]; red = (s[:, 0]-s[:, 2])/np.maximum(s.max(1), 1e-3); rs = np.random.RandomState(3); cx, cy = p+.512*W0, p+.505*H0; rad = np.hypot(ce[:, 0]-cx, ce[:, 1]-cy)/W0
    d = .10+.22*rs.rand(n)-.10*np.clip(red-.25, 0, .6); d = np.where((red < .22) & (rad < .30) & (ar > 220), .50+.05*rs.rand(n), d)            # pale ellipticals near the middle: the cluster itself
    star = spiked(a, L); isst = np.zeros(n, bool)
    for x, y, r in star: d[lab[int(y), int(x)]] = .93; isst[lab[int(y), int(x)]] = True
    print("spiked stars", len(star)); core_id = lab[int(cy), int(cx)]; lin = lambda v: np.where(v <= .04045, v/12.92, ((v+.055)/1.055)**2.4).astype(f32); inv = lambda v: np.where(v <= .0031308, v*12.92, 1.055*np.maximum(v, 1e-9)**(1/2.4)-.055)
    # each object becomes a small picture of its own, halo and all
    up_ = (np.arange(n0) > 0) & (ar0 > 14) & (np.maximum(st0[:, 2], st0[:, 3]) < np.where(isst, 2600, 900)); up_[core_id] = False; reach = np.minimum(13+.50*np.sqrt(ar0), 110).astype(f32); reach[~up_] = 0; seed = np.where(m > 0, 0, 1).astype(np.uint8); dist, near = cv2.distanceTransformWithLabels(seed, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); lut = np.zeros(near.max()+1, np.int32); zz = seed == 0; lut[near[zz]] = lab[zz]; near = lut[near]; del lut, zz, seed
    del m, L, w; rn = reach[near]; mk = dist < rn; hs = (W//2, H//2); base = fill(cv2.resize(a, hs, interpolation=cv2.INTER_AREA), cv2.resize(mk.astype(f32), hs, interpolation=cv2.INTER_AREA) > .01, 8); soft = np.clip((rn-dist)/np.maximum(.35*rn, 1), 0, 1).astype(f32)*mk; del rn, dist; res = np.zeros((H, W, 3), np.float16); mx_ = np.zeros((H, W), f32); bands = [np.s_[i:min(i+512, H)] for i in range(0, H, 512)]; up2 = cv2.resize(base, (W, H), interpolation=cv2.INTER_LINEAR); del base
    for b_ in bands: q = np.maximum(lin(a[b_])-lin(up2[b_]), 0)*mk[b_][..., None]; res[b_] = q; mx_[b_] = q.max(-1)
    del up2; w = np.clip((cv2.GaussianBlur(mx_, (0, 0), 2.0)-.0006)/.0020, 0, 1); del mx_; w = w*w*(3-2*w)*soft; del soft; base = np.zeros((H, W, 3), np.uint8)
    for b_ in bands: q = res[b_].astype(f32)*w[b_][..., None]; base[b_] = np.round(np.clip(inv(np.maximum(lin(a[b_])-q, 0)), 0, 1)*255)
    ash = cv2.resize(a, (int(520*W/H), 520), interpolation=cv2.INTER_AREA); del a, c, mk
    ids = np.flatnonzero(up_); ids = ids[np.argsort(-st0[ids, 3])]; AW = 8192; pk = []; X = Y = rh = 0
    for i in ids:
        g = int(reach[i])+2; x, y, w_, h = st0[i, :4]; x0, y0, x1, y1 = max(x-g, 0), max(y-g, 0), min(x+w_+g, W), min(y+h+g, H); t = (near[y0:y1, x0:x1] == i) & (w[y0:y1, x0:x1] > .01)
        if not t.any(): pk.append([0, 0, 0, 0, 0, 0]); continue
        r_, c_ = np.flatnonzero(t.any(1)), np.flatnonzero(t.any(0)); x0, x1, y0, y1 = max(x0+c_[0]-3, 0), min(x0+c_[-1]+4, W), max(y0+r_[0]-3, 0), min(y0+r_[-1]+4, H); w_, h = x1-x0, y1-y0; pk.append([0, 0, x0, y0, w_, h])
    pk = np.array(pk); o = np.argsort(-pk[:, 5]); o = o[pk[o, 5] > 0]; pk = pk[o]; ids = ids[o]
    for k_ in range(len(pk)):
        w_, h = pk[k_, 4:]
        if X+w_+2 > AW: X = 0; Y += rh+2; rh = 0
        pk[k_, :2] = X, Y; X += w_+2; rh = max(rh, h)
    AH = int(math.ceil((Y+rh+2)/256))*256; T = np.zeros((AH, AW, 3), np.uint8); flag = np.zeros(len(ids), f32); top = np.zeros(len(ids), f32); print("cut out", len(ids), "atlas", AW, AH)
    for k_, (i, (X, Y, x0, y0, w_, h)) in enumerate(zip(ids, pk)):
        s_ = np.s_[y0:y0+h, x0:x0+w_]; own = cv2.GaussianBlur((near[s_] == i).astype(f32), (0, 0), 1.2); q = res[s_].astype(f32)*(w[s_]*own)[..., None]; T[Y:Y+h, X:X+w_] = np.round(inv(np.clip(q, 0, 1))*255); l = lab[s_] == i; flag[k_] = M[s_][l].mean(); top[k_] = np.percentile(q.max(-1)[l], 92)
    fl.make_tex("smacs_s", T, 0, force=True); z = (3600, int(3600*H/W)); b2 = cv2.resize(base, z, interpolation=cv2.INTER_AREA).astype(f32)/255; arc = np.clip((b2-blur(b2, 15))*cv2.resize(M, z, interpolation=cv2.INTER_AREA)[..., None]*1.4, 0, 1); fl.make_tex("smacs_arc", np.round(arc*255).astype(np.uint8), 0, force=True); del res, w, near, lab; y, x = np.mgrid[0:H//8, 0:W//8].astype(f32)*8; r = np.hypot((x-cx)/W0, (y-cy)/W0); D2 = (.24+.24*np.exp(-(r/.22)**2)).astype(f32)
    fl.make_tex("smacs_b", base, 0, force=True); fl.make_tex("smacs_bd", np.dstack([D2, D2]), 2, force=True); np.savez(fl.TEXD+"/smacs.npz", cx=cx/W, cy=cy/H, frac=W0/W, u=(pk[:, 2]+pk[:, 4]/2)/W, v=(pk[:, 3]+pk[:, 5]/2)/H, hw=pk[:, 4]/2/W, hh=pk[:, 5]/2/W, rect=np.stack([pk[:, 0]/AW, pk[:, 1]/AH, (pk[:, 0]+pk[:, 4])/AW, (pk[:, 1]+pk[:, 5])/AH], 1), depth=d[ids], arc=flag, top=top); show("smacs", ash, b2, arc)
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
