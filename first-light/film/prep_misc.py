"""Textures for planets, galaxies, the portrait, glows, smoke and type. Run: prep_misc.py [name ...]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage import *
import cv2, tifffile, json
A = fl.SCR+"/assets/"; f32 = np.float32
def lin(a): a = a.astype(f32)/255.; return np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4).astype(f32)
def srgb8(x): x = np.clip(x, 0, 1); return (np.where(x <= .0031308, x*12.92, 1.055*x**(1/2.4)-.055)*255+.5).astype(np.uint8)
def rd(p): return cv2.imread(A+p, cv2.IMREAD_COLOR)[..., ::-1]
def fbm(h, w, s0, octs=6, seed=0, gain=0.55, aniso=1.0):
    r = np.random.RandomState(seed); o = np.zeros((h, w), f32); a = 1.; n = 0
    for k in range(octs):
        gh, gw = max(2, int(h/s0*2**k*aniso)+3), max(2, int(w/s0*2**k)+3); g = r.randn(gh, gw).astype(f32); o += a*cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); n += a*a; a *= gain
        if min(gh, gw) > min(h, w)/2: break
    return o/math.sqrt(n)
def fx():
    """Glow shapes (HDR): soft halo, starburst, ring, point core."""
    n = 1024; y, x = np.mgrid[0:n, 0:n].astype(f32); x = (x+.5)/n*2-1; y = (y+.5)/n*2-1; r = np.sqrt(x*x+y*y); a = np.arctan2(y, x); w = np.clip((1-r)/.35, 0, 1)**2; halo = (np.exp(-r*9)*.55+.018/(r*r+.012)*.06)*w; rs = np.random.RandomState(3); ray = np.zeros_like(r)
    for k in range(26): t = rs.rand()*2*math.pi; s = .010+.02*rs.rand(); d = np.abs(np.angle(np.exp(1j*(a-t)))); ray += np.exp(-(d/s)**2)*(.25+rs.rand())*np.exp(-r*(5+7*rs.rand()))
    ray = ray*w*.5+np.exp(-(r/.045)**2)*2; ring = np.exp(-((r-.62)/.05)**2)*w*.4+np.exp(-((r-.30)/.02)**2)*.3; core = np.exp(-(r/.22)**2); t = np.vstack([np.hstack([halo, ray]), np.hstack([ring, core])]); fl.make_tex("fx", np.repeat(t[..., None], 3, 2), 1, force=True)
def puff():
    """Sixteen smoke puffs with soft self-shadowing."""
    n = 512; T = np.zeros((4*n, 4*n, 4), np.uint8); y, x = np.mgrid[0:n, 0:n].astype(f32); x = x/n*2-1; y = y/n*2-1; r = np.sqrt(x*x+y*y)
    for i in range(16):
        f = fbm(n, n, 220, 7, 40+i, .62); b = np.clip(1.15-r*1.45+f*.24, 0, 1); d = b**1.3; g = cv2.GaussianBlur(d, (0, 0), 9); sh = np.clip(.72+.9*(g-cv2.GaussianBlur(np.roll(g, 26, 0), (0, 0), 14))+.10*f, .25, 1.15); al = np.clip(d*1.6, 0, 1)*np.clip((1-r)/.12, 0, 1); q = np.dstack([srgb8(sh*al)]*3+[(al*255).astype(np.uint8)]); a, c = divmod(i, 4); T[a*n:a*n+n, c*n:c*n+n] = q
    fl.make_tex("puff", T, 0, force=True)
def jupiter():
    a = tifffile.imread(A+"planets/jupiter2018.tif"); a = a.transpose(1, 2, 0) if a.shape[0] == 3 else a; a = a[..., :3].astype(f32); a = a/np.percentile(a[400:1300], 99.9); H, W = a.shape[:2]; ok = (a.min(-1) > .06); rows = np.flatnonzero(ok.mean(1) > .985); y0, y1 = rows[0]+6, rows[-1]-6; print("jupiter valid rows", y0, y1, a.shape)
    ok2 = a.min(-1) > .06; za = np.array([a[k][ok2[k]].mean(0) if ok2[k].sum() > W*.3 else [np.nan]*3 for k in range(H)]); y0, y1 = 170, 1640; rs = np.random.RandomState(1); n = fbm(H, W, 60, 5, 8, .6, 3.0)[..., None]
    for yy, src, pole in [(np.arange(0, y0+60), y0, 0), (np.arange(y1-60, H), y1, H)]:   # grey, darker polar hoods, as Hubble sees them obliquely
        t = np.clip(np.abs(yy-src)/abs(pole-src), 0, 1)*np.where((yy < src) if pole == 0 else (yy > src), 1, 0); base = np.nanmean(za[src-20:src+20], 0); hood = base*[.62, .66, .74]; f = base+(hood-base)*(np.clip(t*1.4, 0, 1)**.7)[:, None]; w = np.where((yy < src) if pole == 0 else (yy > src), 1., np.clip(1-np.abs(yy-src)/60., 0, 1))[:, None, None]; a[yy] = a[yy]*(1-w)+w*f[:, None]*(1+.07*n[yy])
    L = a.mean(-1, keepdims=True); d = a-cv2.GaussianBlur(a, (0, 0), 14); a = a+.55*d; m = a.mean((0, 1)); a = m+(a-m)*1.12; L = a.mean(-1, keepdims=True); a = np.clip(L+(a-L)*1.28, 0.01, 1.0)*[1.03, 1.0, .97]; a = cv2.resize(a.astype(f32), (7200, 3600), interpolation=cv2.INTER_CUBIC); H, W = 3600, 7200
    fl.make_tex("jup", (np.clip(a, 0, 1)*255+.5).astype(np.uint8), 0, wrap=True, force=True)
    # comet Shoemaker-Levy 9, July 1994: scars near 44 deg south; (east longitude offset in this map, size in degrees, darkness)
    lon = np.arange(W)/W*360; lat = 90-(np.arange(H)+.5)/H*180; X, Y = np.meshgrid(lon, lat); D = np.zeros((H, W), f32); n1 = fbm(H, W, 90, 6, 5, .6); n2 = fbm(H, W, 34, 5, 6, .6); band = slice(int((90+20)/180*H), int((90+66)/180*H)); X, Y, n1, n2, S = X[band], Y[band], n1[band], n2[band], D[band]
    # Each scar as Hubble saw them: a dark core, a clear gap, and a broad soft crescent of debris thrown out to one side
    for l0, s, k, a0 in [(150, 4.6, 1.0, -.95), (164, 2.7, .80, -.8), (172, 3.0, .92, -1.1), (186, 2.3, .70, -.9), (118, 4.0, 1.0, -.85), (206, 3.9, .95, -1.0), (223, 2.2, .65, -.8), (91, 3.1, .80, -1.0)]:
        dx = (X-l0)*math.cos(44*D2R); dy = Y+44; r = np.hypot(dx/1.12, dy)+n1*.10*s+n2*.05*s; core = np.exp(-(np.maximum(r, 0)/(s*.60))**2.6); u, v = dx-.42*s*math.cos(a0), dy-.42*s*math.sin(a0); q = np.hypot(u, v)+n1*.16*s+n2*.07*s; an = np.arctan2(v, u); w = np.clip(np.cos(an-a0)*.75+.42, 0, 1); w = w*w*(3-2*w); cres = np.exp(-((q-s*1.62)/(s*.46))**2)*w; hz = np.exp(-(q/(s*2.1))**2)*.20*w; S += k*np.maximum(core, np.maximum(cres*.62*(1+.25*n2), hz))
    D = cv2.GaussianBlur(np.clip(D, 0, 1), (0, 0), 3.0)[..., None]; g = a.mean(-1, keepdims=True); c = g+(a-g)*.70; c = np.clip(c, 0, 1)**1.08*[1.0, .965, .93]; b = c*(1-D*np.array([.80, .84, .86])); fl.make_tex("jup9", (np.clip(b, 0, 1)*255+.5).astype(np.uint8), 0, wrap=True, force=True); cv2.imwrite(fl.SCR+"/thumbs/jup9.jpg", cv2.resize((np.clip(b, 0, 1)*255).astype(np.uint8), (2000, 1000), interpolation=cv2.INTER_AREA)[..., ::-1])
def saturn():
    a = tifffile.imread(A+"planets/saturn2023.tif"); a = a.transpose(1, 2, 0) if a.shape[0] == 3 else a; a = a[..., :3].astype(f32); a = np.nan_to_num(a); a /= np.percentile(a, 99.5); H, W = a.shape[:2]; z = np.array([np.median(r[r.min(-1) > .15], 0) if (r.min(-1) > .15).mean() > .5 else [np.nan]*3 for r in a]); north = z[:H//2]; ok = np.isfinite(north[:, 0]); 
    k = np.flatnonzero(ok); north = np.stack([np.interp(np.arange(H//2), k, north[k, c]) for c in range(3)], -1); n = 2048; v = (np.arange(n)+.5)/n*H; full = np.concatenate([north, north[::-1]]); p = np.stack([np.interp(v, np.arange(H), full[:, c]) for c in range(3)], -1); L = p.mean(-1, keepdims=True); L = (L-L.min())/(L.max()-L.min()); hf = L-cv2.GaussianBlur(L.astype(f32), (1, 0), 0, sigmaY=70).reshape(-1, 1); tone = np.array([.93, .80, .56])*(.60+.42*L+.55*hf)+np.array([.04, .02, -.05])*np.sin(np.linspace(0, 22, n))[:, None]*.35
    t = np.repeat(tone[:, None], 4096, 1).astype(f32); t *= (1+.018*fbm(n, 4096, 700, 6, 2, .6, 7.0))[..., None]; fl.make_tex("sat", (np.clip(t, 0, 1)*255+.5).astype(np.uint8), 0, wrap=True, force=True)
    r = tifffile.imread(A+"planets/PIA11142.tif")[..., :3]; r = lin(r); mid = r.shape[0]//2; prof = r[mid-12:mid+12].mean(0); lum = prof.max(-1); xs = np.flatnonzero(lum > .004); x0, x1 = xs[0], xs[-1]; print("ring scan", x0, x1, r.shape); R0, R1 = 74565., 136780.; w = 8192; q = prof[x0:x1+1]; g = np.linspace(0, len(q)-1, w); c = np.stack([np.interp(g, np.arange(len(q)), q[:, k]) for k in range(3)], -1); l = c.max(-1); rad = np.linspace(R0, R1, w); al = np.clip((l/l.max())**.62*1.05, 0, 1); al = np.where((rad > 92000) & (rad < 117580), np.maximum(al, .80), al); c = c/np.maximum(l[:, None], .02)*np.clip(l[:, None]/l.max(), 0, 1)**.55; im = np.dstack([np.repeat(srgb8(np.clip(c, 0, 1))[None], 512, 0), np.repeat((al*255).astype(np.uint8)[None], 512, 0)]); fl.make_tex("ring", im, 0, force=True)
def m31():
    """Andromeda from the Kitt Peak 4-metre panorama (Local Group Survey Team and T.A. Rector). Foreground stars of our own galaxy are taken out: the flight leaves them behind.
    Image axes: up = position angle 127.7 degrees (south-east), right = 37.7 (north-east). The notched mosaic edge is filled from the opposite side of the disc, which is nearly point-symmetric."""
    import neb
    a = cv2.imread(A+"m31lgs/m31_lgs.jpg", cv2.IMREAD_REDUCED_COLOR_4)[..., ::-1].astype(f32)/255; H, W = a.shape[:2]; ok = cv2.erode((a.max(-1) > .012).astype(np.uint8), np.ones((3, 3), np.uint8)); ok = cv2.morphologyEx(cv2.morphologyEx(ok, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), cv2.MORPH_ERODE, np.ones((31, 31), np.uint8)) > 0
    y, x = np.mgrid[0:H, 0:W].astype(f32); cx, cy = .5083*W, .540*H; u = (x-cx)/W; v = (y-cy)/W; e = np.sqrt((u/.300)**2+(v/.088)**2); core = np.hypot(u, v*1.5) < .030; m32 = np.hypot(x-.4195*W, y-.298*H) < .013*W
    g, tab, big = neb.lift_small(a, thr=.045, rmax=2.6, white=.9); big = [b for b in big]; L0 = a.max(-1)
    for s0 in (3.5, 7., 13.):                                                 # large, coloured or saturated stars that the fine filter misses
        S = cv2.GaussianBlur(L0, (0, 0), s0)-cv2.GaussianBlur(L0, (0, 0), 2.6*s0); n, lab, st, ce = cv2.connectedComponentsWithStats((S > .10).astype(np.uint8), connectivity=8); ar = st[:, 4]; asp = np.maximum(st[:, 2], st[:, 3])/np.maximum(np.minimum(st[:, 2], st[:, 3]), 1)
        for i in np.flatnonzero((np.arange(n) > 0) & (ar > 3*s0*s0) & (asp < 1.45) & (ar/(st[:, 2]*st[:, 3]) > .62)): big.append(np.array([ce[i][0], ce[i][1], math.sqrt(ar[i]/math.pi)*.75]))
    big = np.array([b for b in big if not core[int(b[1]), int(b[0])] and not m32[int(b[1]), int(b[0])] and b[2] < 60]); print("m31", W, H, "large stars", len(big)); bm = np.zeros((H, W), f32)
    for lo, hi, k in ((0, 4, 3.6), (4, 9, 4.4), (9, 99, 5.2)): q = big[(big[:, 2] >= lo) & (big[:, 2] < hi)]; bm = np.maximum(bm, neb.star_mask((H, W), q, k, .1)) if len(q) else bm
    bm = bm > .02; f = neb.fill(g, bm | ~ok); gr = np.where(bm[..., None], 0, g-cv2.GaussianBlur(f, (0, 0), 6)); amp = cv2.GaussianBlur(np.abs(gr).mean(-1)*(~bm), (0, 0), 25)/np.maximum(cv2.GaussianBlur((~bm).astype(f32), (0, 0), 25), .05); t = np.roll(gr, (61, 97), (0, 1)); ta = np.roll(amp, (61, 97), (0, 1)); f = np.where(bm[..., None], np.clip(f+t*np.minimum(amp/np.maximum(ta, 1e-4), 1.5)[..., None], 0, 1), f)
    M = np.array([[-1, 0, 2*cx], [0, -1, 2*cy]], np.float64); no32 = np.hypot(x-.4195*W, y-.298*H) < .024*W; f2 = np.where(no32[..., None], neb.fill(f, no32), f); fr = cv2.warpAffine(f2.astype(f32), M, (W, H), flags=cv2.INTER_LINEAR); okr = cv2.warpAffine(ok.astype(np.uint8), M, (W, H), flags=cv2.INTER_NEAREST) > 0; L = lin(np.clip(f, 0, 1)*255); Lr = lin(np.clip(fr, 0, 1)*255); sel = ok & (e > 1.35); sky = np.median(L[sel], 0); L = np.maximum(L-sky*1.05, 0); Lr = np.maximum(Lr-sky*1.05, 0)
    d1 = cv2.distanceTransform(ok.astype(np.uint8), cv2.DIST_L2, 5); w1 = np.clip(d1/420, 0, 1); w1 = w1*w1*(3-2*w1); d2 = cv2.distanceTransform(okr.astype(np.uint8), cv2.DIST_L2, 5); w2 = np.clip(d2/420, 0, 1); w2 = w2*w2*(3-2*w2)*(1-w1); bl = lambda q: cv2.GaussianBlur(q, (0, 0), 60); ra = bl(L*w1[..., None]).mean(-1)/np.maximum(bl(Lr*w1[..., None]).mean(-1), 1e-5); ra = np.clip(ra, .4, 1.6)[..., None]; tot = np.maximum(w1+w2, 1e-3); wd = np.clip((w1+w2)*1.6, 0, 1); L = (L*w1[..., None]+Lr*ra*w2[..., None])/tot[..., None]
    t = np.clip((1.34-e)/.72, 0, 1); t = t*t*(3-2*t); mm = np.hypot(x-.4195*W, y-.298*H)/(.016*W); w = np.maximum(t, np.clip(1.6-mm, 0, 1))*wd; lum = L.mean(-1, keepdims=True); cool = np.clip((e-.30)/.5, 0, 1)[..., None]; L = lum+(L-lum)*1.12; L = L*(np.array([1.0, .95, .86])*(1-cool)+np.array([.88, .98, 1.34])*cool); hot = np.clip((lum-.35)/.6, 0, 1); L = L*(1-hot*np.array([0, .07, .20])); d = L-cv2.GaussianBlur(L, (0, 0), 22); L = np.maximum(L+.5*d, 0)
    T = cv2.resize((L*w[..., None]).astype(f32), (8192, int(8192*H/W)), interpolation=cv2.INTER_AREA); T = np.maximum(T, 0); fl.make_tex("m31", T, 1, force=True); print("texture", T.shape, "peak", T.max()); cv2.imwrite(fl.SCR+"/thumbs/m31.jpg", cv2.resize(srgb8(1-np.exp(-1.8*T)), (2000, int(2000*H/W)), interpolation=cv2.INTER_AREA)[..., ::-1])
def m100():
    a = tifffile.imread(A+"more/m100_cmp.tif")[..., :3]; H, W = a.shape[:2]; col = a[:, W//2-60:W//2+60].mean((0, 2)); s = W//2-60+int(np.argmax(col)); w = min(s, W-s)-14; b, c = a[:, 6:6+w], a[:, s+12:s+12+w]; print("m100 split at", s, "of", W, "panel", w)
    for n, q in (("m100a", b), ("m100b", c)):
        q = q.copy(); 
        q[:360, :760] = cv2.GaussianBlur(q[360:720, :760][::-1], (0, 0), 14)     # cover the printed label with neighbouring sky
        y, x = np.mgrid[0:q.shape[0], 0:q.shape[1]].astype(f32); r = np.maximum(np.abs(x/q.shape[1]*2-1), np.abs(y/q.shape[0]*2-1)); rr = np.sqrt((x/q.shape[1]*2-1)**2+(y/q.shape[0]*2-1)**2); k = np.clip((1.0-rr)/.34, 0, 1); k = k*k*(3-2*k); L = lin(q); L = np.maximum(L-np.percentile(L.reshape(-1, 3)[::71], 8, 0), 0); fl.make_tex(n, (L*k[..., None]).astype(f32), 1, force=True)
def portrait():
    a = rd("portrait/roman_model.jpeg"); g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(f32)/255; H, W = g.shape; y, x = np.mgrid[0:H, 0:W].astype(f32); r = ((np.abs(x/W-.50)/.50)**2.6+(np.abs(y/H-.50)/.50)**2.6)**(1/2.6); k = np.clip((1-r)/.40, 0, 1); k = k*k*(3-2*k); L0 = np.clip(lin(a).mean(-1), 0, 1); L = L0**1.32*.62; q = np.repeat((L*k)[..., None], 3, 2)*np.array([.98, .99, 1.02]); fl.make_tex("ngr", cv2.resize(q.astype(f32), (2560, 1980), interpolation=cv2.INTER_CUBIC).clip(0), 1, force=True); fl.make_tex("ngr_m", np.round(cv2.resize(np.dstack([k*0]*3+[np.clip(k*1.25, 0, 1)]), (640, 495), interpolation=cv2.INTER_AREA)*255).astype(np.uint8), 0, force=True); rs = np.random.RandomState(5); n = 60000; px = rs.rand(n)*W; py = rs.rand(n)*H; L = L0**1.12*.62; v = (L*k)[py.astype(int), px.astype(int)]; keep = rs.rand(n) < np.clip(v*2.4+.05*k[py.astype(int), px.astype(int)], 0, 1); np.savez(fl.TEXD+"/ngr_pts.npz", x=px[keep]/W*2-1, y=1-py[keep]/H*2, v=v[keep], asp=H/W); print("portrait points", keep.sum())
def galaxies():
    for n, p, sc in (("m51", "more/m51.jpg", .36), ("n1300", "more/ngc1300.jpg", .62), ("m104", "more/m104.jpg", .40)):
        a = rd(p); a = cv2.resize(a, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA); L = lin(a); L = np.maximum(L-np.percentile(L.reshape(-1, 3)[::31], 4, 0)*1.1, 0); y, x = np.mgrid[0:L.shape[0], 0:L.shape[1]].astype(f32); r = np.sqrt((x/L.shape[1]*2-1)**4+(y/L.shape[0]*2-1)**4)**.5; k = np.clip((1-r)/.30, 0, 1); k = k*k*(3-2*k); fl.make_tex(n, (L*k[..., None]).astype(f32), 1, force=True); print(n, L.shape)
def psf():
    """Hubble's star image from diffraction theory: 2.4 m aperture, 33% obstruction, four vanes, three pads, and the spherical aberration found in orbit
    (about 0.29 micron rms of wavefront). 32 steps from flawed to corrected, 4x8 atlas of 512 px."""
    n = 1024; ap = 210; y, x = np.mgrid[0:n, 0:n].astype(f32); x = (x-n/2)/ap; y = (y-n/2)/ap; r = np.sqrt(x*x+y*y); P = ((r < 1) & (r > .33)).astype(f32); P[(np.abs(x) < .011) | (np.abs(y) < .011)] = 0
    for k in (90, 210, 330): P[(x-.89*math.cos(k*D2R))**2+(y-.89*math.sin(k*D2R))**2 < .065**2] = 0
    Z = math.sqrt(5)*(6*r**4-6*r**2+1); zon = .012*np.cos(2*math.pi*r*6.5)+.008*np.cos(2*math.pi*r*11+1); As = np.zeros((4*512, 8*512, 3), f32); lam = np.array([.44, .47, .50, .53, .56, .59, .62, .65, .69]); cc = np.stack([np.exp(-((lam-.63)/.05)**2), np.exp(-((lam-.545)/.05)**2), np.exp(-((lam-.46)/.04)**2)], 1); cc /= cc.sum(0)
    for i in range(32):
        a = .290*(1-i/31.)**1.0; im = np.zeros((512, 512, 3), f32)
        for l, c in zip(lam, cc):
            E = np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(P*np.exp(2j*math.pi*(a*Z+zon*P)/l)))); I = (np.abs(E)**2).astype(f32); I /= I.sum(); sc = l/.55; M = np.float32([[1/sc, 0, 512-256/sc], [0, 1/sc, 512-256/sc]]); I2 = cv2.warpAffine(I, M, (512, 512), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)/sc**2; im += I2[..., None]*c
        yy, xx = np.mgrid[0:512, 0:512]/256.-1; w = np.clip((1-np.maximum(np.abs(xx), np.abs(yy)))/.12, 0, 1); im = cv2.GaussianBlur(im, (0, 0), .8)*w[..., None]; q, c = divmod(i, 8); As[q*512:q*512+512, c*512:c*512+512] = im
    As *= 900; print("psf peak flawed", As[:512, :512].max(), "corrected", As[-512:, -512:].max()); fl.make_tex("psf", As, 1, force=True); cv2.imwrite(fl.SCR+"/thumbs/psf.jpg", np.hstack([srgb8(1-np.exp(-As[:512, :512]*1.)), srgb8(1-np.exp(-As[3*512:, 7*512:]*1.))])[..., ::-1])
def beam():
    v = np.linspace(-1, 1, 64); g = np.exp(-(v/.33)**2)*np.clip((1-np.abs(v))/.2, 0, 1); fl.make_tex("beam", np.repeat(np.repeat(g[:, None], 64, 1)[..., None], 3, 2).astype(f32), 1, force=True)
if __name__ == "__main__":
    J = [k for k in sys.argv[1:]] or ["fx", "puff", "jupiter", "saturn", "m31", "m100", "portrait", "galaxies"]
    for k in J: globals()[k]()
