"""Build every nebula used in the film."""
from neb import *
def show(name, *ims, h=520):
    o = []
    for a in ims: a = np.dstack([a]*3) if a.ndim == 2 else a; o.append(cv2.resize(np.clip(a, 0, 1), (int(a.shape[1]*h/a.shape[0]), h), interpolation=cv2.INTER_AREA))
    cv2.imwrite(f"{fl.SCR}/thumbs/n_{name}.jpg", (np.hstack(o)[..., ::-1]*255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 85])
def cliffs():
    a = load("cliffs_webb.tif", 9600); gas, tab, A, mk = lift_stars(a, thr=0.085, maxpatch=520, spikes=[210, 330, 150, 30, 90, 270, 0, 180], extra=[(0.7801, -0.0797, 30, 0.75)], segs=[(0.775, 0.141, 0.90, 0.273, 14)]); H, W = gas.shape[:2]; g = blur(gas, 6)
    warm = g[..., 0]*1.0-g[..., 2]*0.92; w = np.clip((warm+0.02)/0.10, 0, 1); y = np.arange(H)[:, None]/H; seed = blur(w, 14); below = np.maximum.accumulate(np.where(y > 0.14, seed, 0)*(seed > 0.55), 0) > 0.55; prior = np.interp(np.arange(W)/W, [0, .05, .13, .19, .22, .26, .35, .45, .55, .62, .7, .8, .9, 1], [.2, .22, .3, .27, .35, .45, .40, .36, .42, .44, .42, .36, .33, .2]); below = np.where(y < prior[None]-0.055, 0, below.astype(f32)); w = np.where(y < prior[None]-0.055, 0, w); m = np.clip(np.maximum(w*(blur(below, 30) > 0.12), blur(below, 3)), 0, 1); m[int(H*0.62):] = 1
    m = np.clip((blur(m, 2.0)-0.35)/0.4, 0, 1); L = gas.max(-1); solid = m > 0.5; ridge = np.argmax(solid, 0).astype(f32); ridge = cv2.GaussianBlur(ridge[None], (0, 0), 90)[0]; ramp = np.clip((np.arange(H)[:, None]-ridge[None])/(H-ridge[None]), 0, 1)
    bump = bandpass(L, [(3, 14), (12, 60), (50, 260)], [0.35, 0.8, 1.0]); D = np.clip(0.30+0.55*ramp**0.8+0.75*bump, 0.02, 1); Df = fill(np.where(solid, D, 0), ~solid); back = fill(gas, m > 0.02); bd = np.clip(0.10+0.25*bandpass(back.max(-1), [(40, 200)], [1.0]), 0, 1)
    back, tab, p = pad_top(back, tab, 0.5); up = lambda a, v=0.: np.pad(a, ((p, 0),)+((0, 0),)*(a.ndim-1), mode="edge") if v is None else np.pad(a, ((p, 0),)+((0, 0),)*(a.ndim-1), constant_values=v)
    save("cliffs", back, up(bd, None), up(gas), up(m), blur(up(Df.astype(f32), None), 2.5), tab, A); show("cliffs", a, gas, back, m, Df)
POLY = [(222,150),(262,112),(305,98),(345,98),(384,128),(384,168),(352,186),(336,182),(330,225),(322,262),(306,290),(296,312),(318,300),(336,340),(350,358),(348,390),(330,425),(340,440),(376,484),(398,440),(400,385),(394,350),(414,300),(434,258),(450,220),(482,212),(502,232),(508,272),(494,312),(484,345),(484,372),(478,408),(505,398),(528,395),(534,350),(552,336),(582,356),(582,398),(566,420),(568,448),(590,465),(588,495),(568,530),(556,575),(552,600),(540,622),(575,650),(574,692),(552,704),(562,740),(562,835),(180,835),(208,780),(224,720),(212,650),(222,630),(205,618),(188,600),(180,540),(178,480),(182,420),(208,408),(222,370),(214,330),(210,290),(226,200)]
def pillars():
    """Hubble's 2014 view and Webb's 2022 view of the Pillars of Creation, registered on one canvas (Hubble orientation)."""
    K = 0.8; CW, CH, ox, oy = 7400, 8600, 990, 1350; F = np.load(fl.TEXD+"/reg_pillars.npy"); h = load("pillars_hst.tif", int(6780*K)); hw = h.shape[1]; k = hw/6780.
    A2C = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1.]]); W2C = A2C@np.diag([k, k, 1])@F
    print(" hubble", flush=True); g1, t1, a1 = cached("pil_h", lambda: lift_stars(h, thr=0.07, white=0.80, maxpatch=300, atlas=4096, spikes=[45, 135, 225, 315], halk=3.2, spk=(0.010, 0.75, 0.02))); w0 = load("pillars_webb.tif"); w0 = cv2.resize(w0, None, fx=0.8, fy=0.8, interpolation=cv2.INTER_AREA); print(" webb", flush=True)
    g2, t2, a2 = cached("pil_w", lambda: lift_stars(w0, thr=0.12, white=0.60, maxpatch=700, atlas=6144, spikes=[30, 90, 150, 210, 270, 330, 0, 180], halk=2.4, spk=(0.014, 0.62, 0.012))); M2 = W2C@np.diag([1/0.8, 1/0.8, 1]); sc = math.hypot(M2[0, 0], M2[1, 0]); rot = math.degrees(math.atan2(M2[1, 0], M2[0, 0]))
    def place(g, M):
        o = cv2.warpAffine(g, M[:2].astype(f32), (CW, CH), flags=cv2.INTER_AREA if g is g2 else cv2.INTER_LINEAR); v = cv2.warpAffine(np.ones(g.shape[:2], f32), M[:2].astype(f32), (CW, CH)); v = cv2.erode((v > 0.999).astype(np.uint8), np.ones((9, 9), np.uint8)); return o, v > 0
    c1, v1 = place(g1, A2C); c2, v2 = place(g2, M2)
    def extend(c, v): # continue the sky outside the frame, darker with distance
        sky = v & (big0 == 0); f = fill(np.where(v[..., None], c, 0), ~v); smooth_ = fill(c, ~cv2.erode(sky.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool)); smooth_ = blur(smooth_, 90); d = cv2.distanceTransform((~v).astype(np.uint8), cv2.DIST_L2, 5); n = clouds(CH, CW, 5, 5, 8, (1.0, 1.7))[..., None]
        e = smooth_*(1+0.42*n)*np.exp(-d/3000)[..., None]; e = e*(1-lowp[..., None])+f*(1+0.25*n)*lowp[..., None]; w = np.clip(d/220, 0, 1)[..., None]; w = w*w*(3-2*w); return np.clip(np.where(v[..., None], c, f*(1-w)+e*w), 0, 1)
    q0 = hw/800.; big0 = np.zeros((CH, CW), np.uint8); cv2.fillPoly(big0, [(np.array(POLY)*q0+[ox, oy]).astype(np.int32)], 1); big0 = cv2.dilate(big0, np.ones((61, 61), np.uint8)); lowp = np.zeros((CH, CW), f32); lowp[int(oy+hw/800.*828):, int(ox+165*q0):int(ox+575*q0)] = 1; lowp = blur(lowp, 40)
    c1, c2 = extend(c1, v1), extend(c2, v2)
    q = 1200/hw; sm = cv2.resize(c1, None, fx=q, fy=q, interpolation=cv2.INTER_AREA); s2 = cv2.resize(c2, sm.shape[1::-1], interpolation=cv2.INTER_AREA); u8 = lambda a: (np.clip(a, 0, 1)*255).astype(np.uint8); pts = (np.array(POLY)*[hw/800., hw/800.]+[ox, oy])*q; pts[pts[:, 1] > (oy+hw/800.*830)*q, 1] = sm.shape[0]+40
    pm = np.zeros(sm.shape[:2], np.uint8); cv2.fillPoly(pm, [pts.astype(np.int32)], 1); el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)); gm = np.full(pm.shape, cv2.GC_BGD, np.uint8); gm[cv2.dilate(pm, el(11)) > 0] = cv2.GC_PR_BGD; gm[pm > 0] = cv2.GC_PR_FGD; gm[cv2.erode(pm, el(17)) > 0] = cv2.GC_FGD
    mt = np.zeros(pm.shape, f32)
    for im in (sm, s2): g = gm.copy(); cv2.grabCut(u8(im), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK); mt += ((g == 1) | (g == 3)).astype(f32)*0.5
    mt = cv2.morphologyEx((mt > 0.4).astype(np.uint8), cv2.MORPH_CLOSE, el(5)); n, lab, st, _ = cv2.connectedComponentsWithStats(mt); mt = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 1500]).astype(f32); d = cv2.distanceTransform((mt > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    H, W = mt.shape; yy, xx = np.mgrid[0:H, 0:W].astype(f32); X = (xx/q-ox)/(hw/800.); Y = (yy/q-oy)/(hw/800.); rnd = np.sqrt(np.clip(1-(1-np.clip(d/62, 0, 1))**2, 0, 1)); left = 1/(1+np.exp((X-392+0.12*(Y-450))/14)); right = 1/(1+np.exp(-(X-522)/10)); base = 0.50*left+(1-left)*(0.68*(1-right)+0.58*right); low = np.clip((Y-420)/380, 0, 1); base = base*0.86+0.20*low**1.2
    big = lambda a: cv2.resize(a, (CW, CH), interpolation=cv2.INTER_CUBIC)
    solid = big(mt) > 0.5; dout = cv2.distanceTransform((~solid).astype(np.uint8), cv2.DIST_L2, 5); L0 = 0.5*(c1.max(-1)+c2.max(-1)); bump = bandpass(L0, [(8, 40), (40, 200)], [0.5, 0.6]); D0 = np.clip(big(0.50+0.20*(base-0.5)+0.16*rnd)+0.35*bump, 0.3, 0.98); Df = blur(fill(np.where(solid, D0, 0).astype(f32), ~solid), 9)
    def layers(c, tag, tab, at):
        g = blur(c, 1.2); ext = np.clip(1-dout/46, 0, 1)**1.5; m = np.where(solid, 1, ext); m = np.where((yy2 > oy+hw/800*833), blur(m, 25), m).astype(f32)
        cut = dout < 60; back = fill(c, cut); soft = np.clip(1-(dout-60)/80, 0, 1)[..., None]; back = np.clip(back*(1+0.16*clouds(CH, CW, 9, 9, 7)[..., None]*np.clip((90-dout)/60, 0, 1)[..., None])+0.016*grain*np.clip((90-dout)/40, 0, 1)[..., None], 0, 1); bd = np.clip(0.12+0.22*bandpass(back.max(-1), [(60, 300), (200, 700)], [0.6, 1.0]), 0, 0.3)
        save(tag, back, blur(bd, 12), c, m, Df, tab, at, rot=np.float32(0 if tag == "pil_h" else rot)); return back, m, Df
    yy2 = np.arange(CH, dtype=f32)[:, None]; grain = cv2.GaussianBlur(np.random.RandomState(2).randn(CH, CW).astype(f32), (0, 0), 0.9)[..., None]*2.6
    def tabmap(t, M, w, h, sc):
        p = np.c_[t["uv"]*[w, h], np.ones(len(t["uv"]))]@M.T; t = dict(t); t["uv"] = (p[:, :2]/[CW, CH]).astype(f32); r = w/CW*sc; t["size"] = t["size"]*f32(r); t["core"] = t["core"]*f32(r); t["flux"] = t["flux"]*f32(r*r); return t
    T1 = tabmap(t1, A2C, h.shape[1], h.shape[0], 1.0); T2 = tabmap(t2, M2, w0.shape[1], w0.shape[0], sc); rs = np.random.RandomState(8); n2 = len(T2["uv"]); inside = np.flatnonzero(T2["size"] < 0.012); k = rs.choice(inside, 26000); uv = rs.rand(26000, 2).astype(f32); ok = ~v2[(uv[:, 1]*(CH-1)).astype(int), (uv[:, 0]*(CW-1)).astype(int)]; T2 = {a: np.concatenate([b, (uv[ok] if a == "uv" else b[k[ok]])]) for a, b in T2.items()}
    b1, m1, d1 = layers(c1, "pil_h", T1, a1); b2, m2, d2 = layers(c2, "pil_w", T2, a2); show("pillars", c1, b1, m1, d1, c2, b2, m2, h=600)
def rho():
    """Webb's first-anniversary image: the Rho Ophiuchi star-forming cloud."""
    a = load("rho_webb.tif", 7000); g, t, A = cached("rho", lambda: lift_stars(a, thr=0.10, white=0.72, maxpatch=300, atlas=6144, spikes=[30, 90, 150, 210, 270, 330, 0, 180], halk=2.0, spk=(0.016, 0.55, 0.012), reach=30)); H, W = g.shape[:2]; L = g.max(-1)
    y, x = np.mgrid[0:H, 0:W].astype(f32); x = x/W; y = y/H; shell = np.exp(-(((x-0.50)/0.27)**2+((y-0.66)/0.27)**2)**2); D = 0.35+0.30*shell+0.55*bandpass(L, [(10, 60), (50, 260)], [0.5, 0.8])+0.12*(blur(L, 160)-0.3); save("rho", g, np.clip(blur(D.astype(f32), 9), 0.02, 0.98), None, None, None, t, A); show("rho", a, g, D)
if __name__ == "__main__":
    for k in sys.argv[1:]: print(k, flush=True); globals()[k]()
