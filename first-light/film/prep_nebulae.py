"""Build every nebula used in the film."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from neb import *
def show(name, *ims, h=520):
    o = []
    for a in ims: a = np.dstack([a]*3) if a.ndim == 2 else a; o.append(cv2.resize(np.clip(a, 0, 1), (int(a.shape[1]*h/a.shape[0]), h), interpolation=cv2.INTER_AREA))
    cv2.imwrite(f"{fl.SCR}/thumbs/n_{name}.jpg", (np.hstack(o)[..., ::-1]*255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 85])
def ease(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)
def starlight(c, clean): return np.clip((np.clip(c-clean, 0, 1).max(-1)-.012)/.10, 0, 1)      # only a star's own light goes to the front layer, not the patch of sky around it
def cliffs():
    a = load("cliffs_webb.tif", 9600); gas, tab, big = cached2("cliffs", lambda: lift_small(a, thr=0.06)); H, W = gas.shape[:2]; bm = star_mask((H, W), big, 7) > .03; cs = fill(gas, bm); g = blur(cs, 6)
    warm = g[..., 0]*1.0-g[..., 2]*0.92; w = np.clip((warm+0.02)/0.10, 0, 1); y = np.arange(H)[:, None]/H; seed = blur(w, 14); below = np.maximum.accumulate(np.where(y > 0.14, seed, 0)*(seed > 0.55), 0) > 0.55; prior = np.interp(np.arange(W)/W, [0, .05, .13, .19, .22, .26, .35, .45, .55, .62, .7, .8, .9, 1], [.2, .22, .3, .27, .35, .45, .40, .36, .42, .44, .42, .36, .33, .2]); below = np.where(y < prior[None]-0.055, 0, below.astype(f32)); w = np.where(y < prior[None]-0.055, 0, w); m = np.clip(np.maximum(w*(blur(below, 30) > 0.12), blur(below, 3)), 0, 1); m[int(H*0.62):] = 1
    m = np.clip((blur(m, 2.0)-0.35)/0.4, 0, 1); L = cs.max(-1); solid = m > 0.5; ridge = np.argmax(solid, 0).astype(f32); ridge = cv2.GaussianBlur(ridge[None], (0, 0), 90)[0]; ramp = np.clip((np.arange(H)[:, None]-ridge[None])/(H-ridge[None]), 0, 1)
    bump = bandpass(L, [(3, 14), (12, 60), (50, 260)], [0.35, 0.8, 1.0]); D = np.clip(0.30+0.55*ramp**0.8+0.75*bump, 0.02, 1); Df = fill(np.where(solid, D, 0), ~solid)
    fs = front_stars(cv2.distanceTransform((~solid).astype(np.uint8), cv2.DIST_L2, 5), big, reach=14); fm = star_mask((H, W), fs, 5.5); mf = np.maximum(m, fm*starlight(gas, cs)); cut = (m > .02) | (fm > .01); wc = np.maximum((m > .02).astype(f32), ease(fm/.6))[..., None]; back = gas*(1-wc)+fill(cs, cut)*wc; del wc; clean = np.where(cut[..., None], back, cs); bd = np.clip(0.10+0.25*bandpass(clean.max(-1), [(40, 200)], [1.0]), 0, 1); del cs, w, below, seed
    n0 = len(tab["uv"]); back, tab, p = pad_top(back, tab, 0.5, clean=clean); up = lambda a, v=0.: np.pad(a, ((p, 0),)+((0, 0),)*(a.ndim-1), mode="edge") if v is None else np.pad(a, ((p, 0),)+((0, 0),)*(a.ndim-1), constant_values=v); b2 = big+np.array([0, p, 0], f32); f2 = fs+np.array([0, p, 0], f32) if len(fs) else fs; tab.pop("n0", None)
    save("cliffs", back, flatten(up(bd, None).astype(f32), b2, 5.5), up(gas), up(mf), flatten(blur(up(Df.astype(f32), None), 2.5), b2, 5.5), tab); show("cliffs", a, gas, back, mf, Df)
def cliffs_sky():
    """Above the Cosmic Cliffs, for the dome. Three light spikes run off the top of Webb's picture: they belong to a bright star just outside it. The star goes back where they meet, and the sky continues smoothly above."""
    gas, tab, big = cached2("cliffs", None); H, W = gas.shape[:2]; p = int(H*0.5); q = 1400; T = gas[:q].astype(f32); L = cv2.GaussianBlur(T.max(-1), (0, 0), 3)
    def ridge(x0, slope):                                                       # follow a spike down from the edge, then fit a straight line
        P = []
        for y in range(20, 520, 6): c = int(x0+slope*y); a = L[y, c-70:c+71]; b = a-np.median(a); i = int(b.argmax()); P.append((c-70+i, y, b[i])) if b[i] > .05 else None
        P = np.array(P); k = np.ones(len(P), bool)
        for _ in range(6): m, n = np.polyfit(P[k, 1], P[k, 0], 1); r = np.abs(P[:, 0]-(m*P[:, 1]+n)); k = r < max(4, 2*np.median(r))
        return m, n
    (m0, n0), (m1, n1), (m2, n2) = ridge(7488, 0), ridge(6760, -1.73), ridge(8200, 1.73); y1, y2, y3 = (n1-n0)/(m0-m1), (n2-n0)/(m0-m2), (n2-n1)/(m1-m2); sy = float(np.median([y1, y2, y3])); sx = float(m0*sy+n0); print(f"  spikes meet at x {sx:.0f}, y {sy:.0f} ({y1:.0f} {y2:.0f} {y3:.0f}); slopes {m0:.3f} {m1:.3f} {m2:.3f}")
    k = 4; s8 = (cv2.resize(T, None, fx=1/k, fy=1/k, interpolation=cv2.INTER_AREA).clip(0, 1)*255).astype(np.uint8); med = np.dstack([cv2.medianBlur(cv2.medianBlur(s8[..., c], 61), 41) for c in range(3)]).astype(f32)/255; med = cv2.GaussianBlur(med, (0, 0), 6); h2, w2 = p//k, W//k
    m = np.zeros((h2+60, w2), bool); m[:h2] = True; base = fill(np.vstack([np.zeros((h2, w2, 3), f32), med[:60]]), m)[:h2]; far = (np.arange(h2)[::-1]/h2)[:, None, None]    # 0 at the picture's edge, 1 at the top
    base = blur(base, 14)*np.clip(far*14, 0, 1)+base*(1-np.clip(far*14, 0, 1)); mir = np.vstack([med[:h2][::-1]]) if len(med) >= h2 else np.vstack([np.repeat(med[-1:], h2-len(med), 0), med[::-1]]); tex = mir-blur(mir, 22); f = 0.10+0.90*(1-fl.smooth(0.0, 0.95, far)); n = clouds(h2, w2, 11, 5, 7, (1.0, 1.4))[..., None]
    ext = np.clip((base+tex*np.clip(1-far*2.2, 0, 1))*(1+0.16*n*np.clip(far*8, 0, 1))*f, 0, 1); ext = cv2.resize(ext, (W, p), interpolation=cv2.INTER_CUBIC); lowT = cv2.resize(med, (W, q), interpolation=cv2.INTER_CUBIC); g = np.random.RandomState(4).randn(p, W).astype(f32); ext += cv2.GaussianBlur(g, (0, 0), 1.2)[..., None]*.006
    d = np.clip((T-lowT)[:3], -.03, .03).mean(0); d = cv2.GaussianBlur(d[None], (0, 0), 26)[0]; ext += d[None]*np.exp(-np.arange(p)[::-1]/140.)[:, None, None]                          # match the edge row exactly
    R = np.clip(T[:160]-lowT[:160], 0, 1); b = (R.max(-1) > .05).astype(np.uint8); c, lab = cv2.connectedComponents(b); hit = np.unique(lab[0]); hit = hit[hit > 0]; ed = np.isin(lab, hit); xs = np.arange(W)[None]; yy = np.arange(160)[:, None]
    for mm, nn in ((m0, n0), (m1, n1), (m2, n2)): ed &= np.abs(xs-(mm*yy+nn)) > 46                                                                                         # stars cut by the edge get their other half
    e = R*cv2.GaussianBlur(ed.astype(f32), (0, 0), 1.0)[..., None]; ext[p-160:] = np.maximum(ext[p-160:], ext[p-160:]+e[::-1]); print("  stars completed at the edge:", len(hit))
    # the ordinary stars of the top rows, dealt out again above the edge so that their number does not suddenly drop
    qf = 1300; R = np.clip(T[:qf]-lowT[:qf], 0, 1); c, lab, st, _ = cv2.connectedComponentsWithStats((R.max(-1) > .045).astype(np.uint8)); ok = (np.maximum(st[:, 2], st[:, 3]) < 64) & (st[:, 1] > 2); ok[0] = False; R *= cv2.GaussianBlur(ok[lab].astype(f32), (0, 0), 1.0)[..., None]; R = np.roll(R[::-1], int(.37*W), 1); ft = np.clip((np.arange(qf)/qf)*1.15, 0, 1)[:, None, None]**1.4; ext[p-qf:] = np.maximum(ext[p-qf:], np.clip(ext[p-qf:]+R*ft, 0, 1)); del R, lab
    # the missing star, drawn with the brightness and width measured along its own spikes inside the picture
    def cross(m, n, sl):                                                        # a spike's mean cross-section where it leaves the picture (per colour), and how fast it fades with distance
        xs_ = np.arange(-80, 81); g_ = lambda y: T[y, np.clip((m*y+n+xs_).round().astype(int), 0, W-1)]; near = np.median(np.stack([g_(y) for y in range(3, 90)]), 0); sky_ = np.percentile(near, 25, axis=0); near = 1-(1-near)/(1-sky_); near = .5*(near+near[::-1]); near = np.clip(near, 0, 1)*np.exp(-(np.abs(xs_)/44.)**4)[:, None]
        pk = [np.median([g_(y)[74:87].max(0).mean()-np.median(g_(y)) for y in range(a_, a_+60)]) for a_ in (4, 500)]; return xs_*sl, near, max(math.log(max(pk[0], .02)/max(pk[1], .02))*sl/496, .0006)
    out = np.vstack([ext, gas.astype(f32)]); del ext, gas; X, Y = sx, p+sy; r = 1500; x0, y0, x1, y1 = int(X-r), max(int(Y-r), 0), min(int(X+r), W), min(int(Y+r), len(out)); y, x = np.mgrid[y0:y1, x0:x1].astype(f32); x -= f32(X); y -= f32(Y); rr = np.hypot(x, y)+1e-3; q_ = np.zeros(rr.shape+(3,), f32); C1, C2 = cross(m0, n0, 1.0), cross(m1, n1, .5)
    for a_, (px_, near, fade), d0 in ((90, C1, 419.), (30, C2, 838.), (-30, C2, 838.)):
        c_, s_ = np.cos(a_*np.pi/180), np.sin(a_*np.pi/180); pr = np.abs(-x*s_+y*c_); al = np.abs(x*c_+y*s_); k_ = math.log(1.3/max(near.max(), .05))/d0; F_ = np.where(al < d0, np.exp(k_*(d0-al)), np.exp(-fade*(al-d0)))*np.clip((1450-al)/600, 0, 1); wd = 1+1.1*np.exp(-al/80)
        q_ = np.maximum(q_, np.stack([np.interp(pr/wd, px_[80:], near[80:, i]) for i in range(3)], -1).astype(f32)*F_[..., None].astype(f32))
    print("  spike heights at the edge:", near.max(0).round(2), C1[1].max(0).round(2), "fading", round(C1[2], 5), round(C2[2], 5)); hw = 9.; l_ = q_.max(-1, keepdims=True); q_ = np.where(l_ > 1, 1, q_)
    q_ = np.maximum(q_, (.8*np.exp(-np.abs(x)/95)*np.exp(-.693*(np.abs(y)/(hw*.6))**2))[..., None]); th = np.arctan2(y, x); rs = np.random.RandomState(12); hair = np.zeros(1440, f32); hair[rs.randint(0, 1440, 90)] = rs.rand(90); hair = cv2.GaussianBlur(np.r_[hair, hair, hair][None], (0, 0), 2.2)[0][1440:2880]; hair /= hair.max(); hh = hair[((th/(2*np.pi)+.5)*1439).astype(int)]
    glow = 1-(1-.62*np.exp(-rr/46))*(1-.10*np.exp(-rr/330)); q_ = 1-(1-np.clip(q_, 0, 1))*(1-(1-(1-np.clip(1.5*np.exp(-(rr/50)**2.2), 0, 1))*(1-glow)*(1-.5*hh*np.exp(-rr/62)))[..., None]*np.array([.95, .985, 1.], f32)); inside = np.clip((np.arange(y0, y1)-p)/16, 0, 1)[:, None, None]; q_ = q_*(1-inside)+(glow[..., None]*np.array([.95, .985, 1.], f32))*inside; out[y0:y1, x0:x1] = 1-(1-np.clip(out[y0:y1, x0:x1], 0, 1))*(1-np.clip(q_, 0, 1))
    fl.make_tex("cliffs_b", np.round(np.clip(out, 0, 1)*255).astype(np.uint8), 0, force=True); cv2.imwrite(f"{fl.SCR}/thumbs/n_cliffsky.jpg", (cv2.resize(out[:p+1500], (2000, int(2000*(p+1500)/W)), interpolation=cv2.INTER_AREA)[..., ::-1].clip(0, 1)*255).astype(np.uint8), [1, 90])
POLY = [(222,150),(262,112),(305,98),(345,98),(384,128),(384,168),(352,186),(336,182),(330,225),(322,262),(306,290),(296,312),(318,300),(336,340),(350,358),(348,390),(330,425),(340,440),(376,484),(398,440),(400,385),(394,350),(414,300),(434,258),(450,220),(482,212),(502,232),(508,272),(494,312),(484,345),(484,372),(478,408),(505,398),(528,395),(534,350),(552,336),(582,356),(582,398),(566,420),(568,448),(590,465),(588,495),(568,530),(556,575),(552,600),(540,622),(575,650),(574,692),(552,704),(562,740),(562,835),(180,835),(208,780),(224,720),(212,650),(222,630),(205,618),(188,600),(180,540),(178,480),(182,420),(208,408),(222,370),(214,330),(210,290),(226,200)]
def pillars():
    """Hubble's 2014 view and Webb's 2022 view of the Pillars of Creation, registered on one canvas (Hubble orientation)."""
    K = 0.8; CW, CH, ox, oy = 7400, 8600, 990, 1350; F = np.load(fl.TEXD+"/reg_pillars.npy"); hw = int(6780*K); k = hw/6780.; A2C = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1.]]); W2C = A2C@np.diag([k, k, 1])@F; M2 = W2C@np.diag([1/0.8, 1/0.8, 1]); sc = math.hypot(M2[0, 0], M2[1, 0])
    q0 = hw/800.; big0 = np.zeros((CH, CW), np.uint8); cv2.fillPoly(big0, [(np.array(POLY)*q0+[ox, oy]).astype(np.int32)], 1); big0 = cv2.dilate(big0, np.ones((61, 61), np.uint8)); lowp = np.zeros((CH, CW), f32); lowp[int(oy+hw/800.*828):, int(ox+165*q0):int(ox+575*q0)] = 1; lowp = blur(lowp, 40)
    def source(tag):
        if tag == "h": g = load("pillars_hst.tif", hw); return lift_small(g, thr=0.05, rmax=2.4, white=0.80)
        g = load("pillars_webb.tif"); g = cv2.resize(g, None, fx=0.8, fy=0.8, interpolation=cv2.INTER_AREA); return lift_small(g, thr=0.07)
    def canvas(tag, M):
        g, t, big = cached2("pil_"+tag, lambda: source(tag)); h, w = g.shape[:2]; r = math.hypot(M[0, 0], M[1, 0]); b = np.c_[np.c_[big[:, :2], np.ones(len(big))]@M[:2].T, big[:, 2]*r].astype(f32); c = cv2.warpAffine(g, M[:2].astype(f32), (CW, CH), flags=cv2.INTER_LINEAR if r < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101); v = cv2.warpAffine(np.ones((h, w), f32), M[:2].astype(f32), (CW, CH)); del g; v = cv2.erode((v > 0.999).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        bm = star_mask((CH, CW), b, 7) > .03; sky = v & (big0 == 0) & ~bm; f = fill(np.where((v & ~bm)[..., None], c, 0), ~v | bm); smooth_ = blur(fill(c, ~cv2.erode(sky.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool)), 90); d = cv2.distanceTransform((~v).astype(np.uint8), cv2.DIST_L2, 5); n = clouds(CH, CW, 5, 5, 8, (1.0, 1.7))[..., None]    # continue the sky outside the frame, darker with distance
        e = smooth_*(1+0.42*n)*np.exp(-d/3000)[..., None]; del smooth_; ms = cv2.warpAffine(cv2.warpAffine(sky.astype(np.uint8), cv2.invertAffineTransform(M[:2]).astype(f32), (w, h), flags=cv2.INTER_NEAREST), M[:2].astype(f32), (CW, CH), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT_101).astype(f32); ms = blur(ms, 30)*np.exp(-(d/2600)**2); refl = c*np.exp(-d/3400)[..., None]; e = np.where(v[..., None], e, e*(1-ms[..., None])+refl*ms[..., None]); del refl; e = e*(1-lowp[..., None])+f*(1+0.25*n)*lowp[..., None]; wt = np.clip(d/220, 0, 1)[..., None]; wt = wt*wt*(3-2*wt); e = f*(1-wt)+e*wt; clean = np.clip(np.where(v[..., None], f, e), 0, 1); c = np.clip(np.where(v[..., None], c, e), 0, 1); del e, f, n, wt
        p = np.c_[t["uv"]*[w, h], np.ones(len(t["uv"]))]@M[:2].T; t = dict(t); t["uv"] = (p/[CW, CH]).astype(f32); z = w/CW*r; t["size"] = t["size"]*f32(z); t["core"] = t["core"]*f32(z); t["flux"] = t["flux"]*f32(z*z)
        return np.round(c*65535).astype(np.uint16), np.round(clean*255).astype(np.uint8), clean.max(-1), v, t, b
    C1 = canvas("h", A2C); print(" hubble ready", flush=True); C2 = canvas("w", M2); print(" webb ready", flush=True)
    q = 1200/hw; sm = cv2.resize(C1[1], None, fx=q, fy=q, interpolation=cv2.INTER_AREA); s2 = cv2.resize(C2[1], sm.shape[1::-1], interpolation=cv2.INTER_AREA); pts = (np.array(POLY)*[hw/800., hw/800.]+[ox, oy])*q; pts[pts[:, 1] > (oy+hw/800.*830)*q, 1] = sm.shape[0]+40
    pm = np.zeros(sm.shape[:2], np.uint8); cv2.fillPoly(pm, [pts.astype(np.int32)], 1); el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)); gm = np.full(pm.shape, cv2.GC_BGD, np.uint8); gm[cv2.dilate(pm, el(11)) > 0] = cv2.GC_PR_BGD; gm[pm > 0] = cv2.GC_PR_FGD; gm[cv2.erode(pm, el(17)) > 0] = cv2.GC_FGD
    mt = np.zeros(pm.shape, f32)
    for im in (sm, s2): g = gm.copy(); cv2.grabCut(im, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK); mt += ((g == 1) | (g == 3)).astype(f32)*0.5
    mt = cv2.morphologyEx((mt > 0.4).astype(np.uint8), cv2.MORPH_CLOSE, el(5)); n, lab, st, _ = cv2.connectedComponentsWithStats(mt); mt = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 1500]).astype(f32); d = cv2.distanceTransform((mt > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    H, W = mt.shape; yy, xx = np.mgrid[0:H, 0:W].astype(f32); X = (xx/q-ox)/(hw/800.); Y = (yy/q-oy)/(hw/800.); rnd = np.sqrt(np.clip(1-(1-np.clip(d/62, 0, 1))**2, 0, 1)); left = 1/(1+np.exp((X-392+0.12*(Y-450))/14)); right = 1/(1+np.exp(-(X-522)/10)); base = 0.50*left+(1-left)*(0.68*(1-right)+0.58*right); low = np.clip((Y-420)/380, 0, 1); base = base*0.86+0.20*low**1.2
    big = lambda a: cv2.resize(a, (CW, CH), interpolation=cv2.INTER_CUBIC)
    solid = big(mt) > 0.5; dout = cv2.distanceTransform((~solid).astype(np.uint8), cv2.DIST_L2, 5); L0 = 0.5*(C1[2]+C2[2]); bump = bandpass(L0, [(8, 40), (40, 200)], [0.5, 0.6]); D0 = np.clip(big(0.50+0.20*(base-0.5)+0.16*rnd)+0.35*bump, 0.3, 0.98); Df = blur(fill(np.where(solid, D0, 0).astype(f32), ~solid), 9); del bump, D0, L0
    yy2 = np.arange(CH, dtype=f32)[:, None]; grain = cv2.GaussianBlur(np.random.RandomState(2).randn(CH, CW).astype(f32), (0, 0), 0.9)[..., None]*2.6; v2 = C2[3]
    rs = np.random.RandomState(8); T2 = C2[4]; inside = np.flatnonzero(T2["size"] < 0.012); k_ = rs.choice(inside, 60000); uv = rs.rand(60000, 2).astype(f32); ok = ~v2[(uv[:, 1]*(CH-1)).astype(int), (uv[:, 0]*(CW-1)).astype(int)]; T2 = {a: np.concatenate([b, (uv[ok] if a == "uv" else b[k_[ok]])]) for a, b in T2.items()}
    for tag, (c, clean, _, v, tab, bg), tab in (("pil_h", C1, C1[4]), ("pil_w", C2, T2)):
        c = c.astype(f32)/65535; clean = clean.astype(f32)/255; fs = front_stars(dout, bg); fm = star_mask((CH, CW), fs, 5.5); ext = np.clip(1-dout/46, 0, 1)**1.5; m = np.where(solid, 1, ext); m = np.where((yy2 > oy+hw/800*833), blur(m, 25), m).astype(f32); m = np.maximum(m, fm*starlight(c, clean))
        cut = (dout < 60) | (fm > .01); back = fill(clean, cut); nr = ease((56-dout)/44)[..., None]; back = np.clip(back*(1+0.16*clouds(CH, CW, 9, 9, 7)[..., None]*nr)+0.016*grain*np.maximum(nr, ease(fm/.6)[..., None]*.6), 0, 1); del nr; bd = np.clip(0.12+0.22*bandpass(back.max(-1), [(60, 300), (200, 700)], [0.6, 1.0]), 0, 0.3); wc = np.maximum(ease((60-dout)/26), ease(fm/.6))[..., None]; back = c*(1-wc)+back*wc; del wc
        save(tag, back, flatten(blur(bd, 12), bg, 5.5), c, m, flatten(Df.astype(f32), bg, 5.5), tab); show(tag, c, back, m, h=700); print(" saved", tag, len(fs), "stars moved to the front layer", flush=True)
def rho():
    """Webb's first-anniversary image: the Rho Ophiuchi star-forming cloud."""
    a = load("rho_webb.tif", 7000); g, t, big = cached2("rho", lambda: lift_small(a, thr=0.07)); H, W = g.shape[:2]; cs = fill(g, star_mask((H, W), big, 7) > .03); L = cs.max(-1)
    y, x = np.mgrid[0:H, 0:W].astype(f32); x = x/W; y = y/H; shell = np.exp(-(((x-0.50)/0.27)**2+((y-0.66)/0.27)**2)**2); D = 0.35+0.30*shell+0.55*bandpass(L, [(10, 60), (50, 260)], [0.5, 0.8])+0.12*(blur(L, 160)-0.3); save("rho", g, flatten(np.clip(blur(D.astype(f32), 9), 0.02, 0.98), big, 5.5), None, None, None, t); show("rho", a, g, D)
def beyond_webb(new=""):
    """Past the two upper edges of Webb's picture of the Pillars its star field goes on: copies of its own stars, as many to the square degree as inside, over a soft continuation of the blue. Run after pillars(); the first version is kept as pil_w_b0 and pil_w_s0."""
    import shutil
    T = fl.TEXD+"/pil_w"
    for a, o in (("_b.bin", "_b0.bin"), ("_b.bin.json", "_b0.bin.json"), ("_s.npz", "_s0.npz")):
        if not os.path.exists(T+o): shutil.copyfile(T+a, T+o)
    b, W, H = stars_of("pil_w"); F = np.load(fl.TEXD+"/reg_pillars.npy"); k = int(6780*.8)/6780.; M = np.array([[1, 0, 990], [0, 1, 1350], [0, 0, 1.]])@np.diag([k, k, 1])@F@np.diag([1/.8, 1/.8, 1]); gw, gh = 6738, 11671
    c = [(M@[u*gw, v*gh, 1])[:2] for u, v in ((0, 0), (1, 0), (1, 1))]; E = []
    for p, q in ((c[0], c[1]), (c[1], c[2])): n = np.array([q[1]-p[1], p[0]-q[0]])/math.hypot(*(q-p)); E.append((*n, -n@p+10))                  # positive = outside; the outermost pixels of the picture are not used
    dist = lambda x, y: np.maximum(E[0][0]*x+E[0][1]*y+E[0][2], E[1][0]*x+E[1][1]*y+E[1][2])
    t = fl.tex("pil_w_b0"); A = fl._TC["pil_w_b0"][1]; level = lambda t, A, i: A[t.off[i]:t.off[i]+t.lw[i]*t.lh[i]].view(np.uint8).reshape(t.lh[i], t.lw[i], 4); im = level(t, A, 0); f = fl.tex("pil_w_f"); al = level(f, fl._TC["pil_w_f"][1], 3)[..., 3]; h8, w8 = al.shape; lin, srgb = fl._luts()
    med = cv2.medianBlur(np.ascontiguousarray(level(t, A, 3)[..., :3]), 21).astype(f32)/255; y, x = np.mgrid[0:h8, 0:w8].astype(f32)*8+4; d8 = dist(x, y); on = fill(med, d8 > -8); e = ease(d8/900)[..., None]
    low = ((blur(on, 9.)*(1-e)+blur(on, 70.)*e)*(1+.16*ease(d8/500)[..., None]*clouds(h8, w8, 21, 7, 5)[..., None])).astype(f32); area = float((d8 > 0).sum())*64/1e6; rim = float(((d8 < 0) & (d8 > -1100) & (al < 25)).sum())*64/1e6
    p = b*[W, H, W]; r = p[:, 2]; R = np.clip(5*r+1.1*r*r, 12, 420).astype(int); I = cv2.integral((al > 25).astype(np.uint8)); cl = lambda v, n: np.clip(v, 0, n).astype(int); x0, x1, y0, y1 = cl((p[:, 0]-R)/8, w8), cl((p[:, 0]+R)/8+1, w8), cl((p[:, 1]-R)/8, h8), cl((p[:, 1]+R)/8+1, h8)
    away = dist(p[:, 0], p[:, 1]); free = (I[y1, x1]-I[y0, x1]-I[y1, x0]+I[y0, x0] == 0) & (p[:, 0] > R+6) & (p[:, 0] < W-R-7) & (p[:, 1] > R+6) & (p[:, 1] < H-R-7); per = ((away < 0) & (away > -1100) & free).sum()/rim;                                                                 # as many as in the 1,100 pixels next to the edges
    ok = np.flatnonzero(free & (away < -R)); cut = np.flatnonzero(free & (away < 0) & (away >= -R)); memo = {}
    def star(i):
        """A star on black. Webb's stars look the same turned by half a turn; what does not (its neighbours, a wisp of gas) is left away. Stars cut by the edge are completed the same way."""
        if i in memo: return memo[i]
        q = int(R[i])+4; cx, cy = int(round(p[i, 0])), int(round(p[i, 1])); g = np.ascontiguousarray(im[cy-q:cy+q+1, cx-q:cx+q+1, :3]); S = lin[g].astype(f32)-lin[cv2.medianBlur(g, min(2*int(3*r[i]+6)+1, 151))]; e = away[i] >= -R[i]
        if e: yy, xx = np.mgrid[cy-q:cy+q+1, cx-q:cx+q+1]; S[dist(xx, yy) > 0] = 0
        z = min(int(2.5*r[i]+4), q-3); C_ = S[q-z:q+z+1, q-z:q+z+1].max(-1); best = max(((float(np.minimum(C_, S[q-z-dy:q+z+1-dy, q-z-dx:q+z+1-dx].max(-1)[::-1, ::-1]).sum()), dx, dy) for dx in range(-3, 4) for dy in range(-3, 4)))[1:]; turn = np.roll(S[::-1, ::-1], (-best[1], -best[0]), (0, 1)); S = turn if e else np.minimum(S, turn); S = S[4:-4, 4:-4]
        q -= 4; o = np.arange(-q, q+1, dtype=f32)/q; S = np.clip(S/65535-.002, 0, 1)*(np.clip(1.15*(1-o[:, None]**2-o[None]**2), 0, 1)**1.5)[..., None]; L = cv2.connectedComponents((S.max(-1) > .0035).astype(np.uint8), connectivity=8)[1]; S = S*cv2.GaussianBlur(cv2.dilate((L == L[q, q]).astype(f32), np.ones((3, 3))), (0, 0), 1.)[..., None] if L[q, q] else S; m = S[q-1:q+2, q-1:q+2].reshape(-1, 3).max(0); g = np.minimum(S.max(-1), .25); gy, gx = np.nonzero(g > .004); v = np.linalg.eigvalsh(np.cov(np.stack([gy, gx]), aweights=g[gy, gx])) if len(gy) > 3 else (0, 1); S = S if m.max() > .1 and m.min() > .3*m.max() and v[1] < 2.6*v[0] else None      # a real star: white enough and round, not a piece of another star's ray
        if r[i] < 7 or S is None: memo[i] = S
        return S
    rs = np.random.RandomState(31); n = int(per*area); pick = rs.choice(ok, n); first = np.zeros(n, bool); first[np.unique(pick, return_index=True)[1]] = True; pick = pick[(r[pick] < 7) | first]; n = len(pick); Q = np.zeros((0, 2))                # the brightest are used once only
    while len(Q) < n: q = rs.rand(4*n, 2)*[W, H]; Q = np.concatenate([Q, q[dist(q[:, 0], q[:, 1]) > 0]])
    Q = Q[:n]; glow = [(4307, 2064, 6.2), (4486, 2306, 5.6)]; own = [ok[np.argsort(np.abs(r[ok]-q))[k_]] for k_, (_, _, q) in enumerate(glow)]; Q = np.concatenate([Q, [g[:2] for g in glow]]); pick = np.concatenate([pick, own]); n += len(glow)     # two bright stars just outside the picture, of which it shows only the glow
    Q = np.round(Q).astype(int); pick = np.concatenate([pick, cut]); Q = np.concatenate([Q, np.round(p[cut, :2]).astype(int)]); print(f"  {len(ok)} stars to copy from, {n} placed on {area:.1f} megapixels, {len(cut)} completed at the edge", flush=True)
    out = np.array(im); step = 860
    for a in range(0, H, step):
        z = min(a+step, H); add = np.zeros((z-a, W, 3), f32); yy, xx = np.mgrid[a:z, 0:W].astype(f32); d = dist(xx, yy); del yy, xx
        for j in np.flatnonzero((Q[:, 1]+R[pick] >= a) & (Q[:, 1]-R[pick] < z)):
            q = int(R[pick[j]]); X, Y = Q[j]; u0, u1, v0, v1 = max(X-q, 0), min(X+q+1, W), max(Y-q, a), min(Y+q+1, z)
            if u1 <= u0 or v1 <= v0 or (S := star(pick[j])) is None: continue
            S = S[v0-Y+q:v1-Y+q, u0-X+q:u1-X+q]; add[v0-a:v1-a, u0:u1] += S*(d[v0-a:v1-a, u0:u1, None] > 0) if j >= n else S
        yy, xx = np.mgrid[a:z, 0:W].astype(f32); w = ease(d/9)[..., None]; L = cv2.remap(low, (xx+.5)/8-.5, (yy+.5)/8-.5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); del yy, xx; B = out[a:z, :, :3].astype(f32)/255; B = B+(np.clip(L+rs.randn(z-a, W, 1).astype(f32)*.007, 0, 1)-B)*w; touched = (w[..., 0] > 0) | (add.max(-1) > 0)
        B = np.where(add > 0, srgb[np.round(np.clip(lin[np.round(B*255).astype(np.uint8)]/65535.+add, 0, 1)*65535).astype(np.uint16)], np.round(B*255+rs.rand(z-a, W, 1)-.5).clip(0, 255).astype(np.uint8)); out[a:z, :, :3][touched] = B[touched]
    out[..., 3] = 255; fl.make_tex("pil_w_b"+new, out, 0, force=True); Z = np.load(T+"_s0.npz"); uv = Z["uv"]; si = np.flatnonzero(dist(uv[:, 0]*W, uv[:, 1]*H) < 0); so = int((dist(uv[:, 0]*W, uv[:, 1]*H) > 0).sum()); e = dist(uv[:, 0]*W, uv[:, 1]*H); dens = ((e < 0) & (e > -1100) & (al[np.clip((uv[:, 1]*h8).astype(int), 0, h8-1), np.clip((uv[:, 0]*w8).astype(int), 0, w8-1)] < 25)).sum()/rim; more = max(int(dens*area)-so, 0); Q = np.zeros((0, 2))
    while len(Q) < more: q = rs.rand(4*more+9, 2); Q = np.concatenate([Q, q[dist(q[:, 0]*W, q[:, 1]*H) > 0]])
    k = rs.choice(si, more); np.savez(T+"_s"+new+".npz", **{a: np.concatenate([Z[a], Q[:more].astype(uv.dtype) if a == "uv" else Z[a][k]]) for a in Z.files}); print(f"  small stars: {so} outside, {more} added", flush=True)
SLOPE = dict(cliffs=.0040, pil_h=.0040, pil_w=.0040, carina=.0040)
def stars_of(name):
    """The bright stars that stayed in the picture, in fractions of the finished canvas: x, y, core radius (of the width), and the canvas in pixels."""
    import pickle; g, _, b = pickle.load(open(f"{fl.SCR}/tex/_small_{name}.pkl", "rb")); h, w = g.shape[:2]; del g; b = np.asarray(b, f32)
    if name == "cliffs": p = int(h*.5); W, H = w, h+p; b = b+np.array([0, p, 0], f32)
    elif name == "carina": p, q = int(.42*h), int(.20*w); W, H = w+2*q, h+2*p; b = b+np.array([q, p, 0], f32)
    else:                                                                       # the same registration as in pillars()
        K = 0.8; W, H, ox, oy = 7400, 8600, 990, 1350; F = np.load(fl.TEXD+"/reg_pillars.npy"); k = int(6780*K)/6780.; M = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1.]])
        if name == "pil_w": M = M@np.diag([k, k, 1])@F@np.diag([1/0.8, 1/0.8, 1])
        b = np.c_[np.c_[b[:, :2], np.ones(len(b))]@M[:2].T, b[:, 2]*math.hypot(M[0, 0], M[1, 0])]
    return b/[W, H, W], W, H
def depths(*names, new=""):
    """Last step for every nebula: relief that stays whole when it is seen from the side (see neb.tame). Works on the saved maps; the first ones are kept in *_d0.npy, so it can be run again."""
    for name in names or SLOPE:
        q = "_fd" if os.path.exists(f"{fl.TEXD}/{name}_fd.bin") else "_bd"; o = f"{fl.TEXD}/{name}{q}0.npy"
        if not os.path.exists(o): w, h = fl.tex(name+q).lw[0], fl.tex(name+q).lh[0]; np.save(o, (np.asarray(fl._TC[name+q][1][:w*h]) & 65535).astype(np.uint16).reshape(h, w))
        D = np.load(o).astype(f32)/65535; h, w = D.shape; b, W, H = stars_of(name); b = b[b[:, 2]*W > 4.5]; T = tame(D, SLOPE[name], 25, (b*[w, h, w]).astype(f32), 5.5); j = lambda a: float(np.abs(np.diff(a, axis=1)).max()); print(f"  {name}{q} {w}x{h}, {len(b)} bright stars, steepest step {j(D):.4f} -> {j(T):.4f}, range {T.min():.2f} {T.max():.2f}", flush=True); fl.make_tex(new+name+q, np.dstack([T, T]).astype(f32), 2, force=True)
if __name__ == "__main__":
    for k in sys.argv[1:]: print(k, flush=True); globals()[k]()
