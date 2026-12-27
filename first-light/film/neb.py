"""Turn a flat telescope image into a volume: lift the stars off, split gas into depth layers, build relief maps.

Every layer is made only from the original pixels; the depths are an artistic estimate, as in NASA's own fly-throughs."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
import numpy as np, cv2, math, fl
f32 = np.float32; IMG = fl.SCR + "/assets/img/"
def load(name, width=None):
    import tifffile
    p = IMG+name; a = tifffile.imread(p) if p.endswith("tif") else cv2.imread(p, cv2.IMREAD_UNCHANGED)[..., 2::-1]; a = a[..., :3]
    if a.dtype == np.uint16: a = (a >> 8).astype(np.uint8)
    if width and a.shape[1] > width: a = cv2.resize(a, (width, int(round(a.shape[0]*width/a.shape[1]))), interpolation=cv2.INTER_AREA)
    return a.astype(f32)/255
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REPLICATE) if s < 12 else cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=4/s, fy=4/s, interpolation=cv2.INTER_AREA), (0, 0), 4, borderType=cv2.BORDER_REPLICATE), a.shape[1::-1], interpolation=cv2.INTER_CUBIC)
def fill(img, mask, levels=11):
    """Push-pull interpolation: replace masked (True) pixels by a smooth continuation of their surroundings."""
    w = (~mask).astype(f32); sq = img.ndim == 2; a = img[..., None] if sq else img; P = [(a*w[..., None], w)]
    for _ in range(levels):
        c, q = P[-1]
        if min(q.shape) < 4: break
        s = (max(1, (q.shape[1]+1)//2), max(1, (q.shape[0]+1)//2)); c2 = cv2.resize(cv2.GaussianBlur(c, (5, 5), 1.0), s, interpolation=cv2.INTER_AREA); c2 = c2.reshape(s[1], s[0], -1); q2 = cv2.resize(cv2.GaussianBlur(q, (5, 5), 1.0), s, interpolation=cv2.INTER_AREA); k = np.minimum(1, q2*3)/np.maximum(q2, 1e-6); P.append((c2*k[..., None], q2*k))
    up = P[-1][0]/np.maximum(P[-1][1], 1e-6)[..., None]
    for c, q in P[-2::-1]: u = cv2.resize(up, q.shape[::-1], interpolation=cv2.INTER_LINEAR).reshape(q.shape+(-1,)); up = c+u*(1-np.minimum(q, 1))[..., None]
    return up[..., 0] if sq else up
def spike_angles(res, stars, n=6):
    """Find the diffraction-spike directions shared by the brightest stars."""
    acc = np.zeros(360); H, W = res.shape
    for x, y, r in stars[:14]:
        for i, a in enumerate(np.radians(np.arange(0, 360, 1))):
            d = np.linspace(2.5*r+4, 6*r+14, 24); xx, yy = (x+d*np.cos(a)).astype(int), (y-d*np.sin(a)).astype(int); ok = (xx >= 0) & (yy >= 0) & (xx < W) & (yy < H)
            if ok.sum() > 12: acc[i] += np.median(res[yy[ok], xx[ok]])
    acc = cv2.GaussianBlur(np.r_[acc, acc, acc].astype(f32)[None], (0, 0), 1.2)[0][360:720]; base = np.median(acc); pk = [i for i in range(360) if acc[i] == max(acc[(i+j) % 360] for j in range(-12, 13)) and acc[i] > base*1.35+0.004]; return sorted(pk, key=lambda i: -acc[i])[:n]
def lift_stars(img, thr=0.09, white=0.86, bgk=41, maxpatch=260, atlas=6144, spikes=None, minpatch=5, sig=1.1, pcap=460, extra=(), segs=(), reach=20, starsat=0.55, halk=2.0, spk=(0.022, 0.50, 0.0), verbose=True):
    """Separate stars from gas. Returns starless image, star table and a sprite atlas cut from the original pixels."""
    H, W = img.shape[:2]; q = cv2.resize(img, (W//4, H//4), interpolation=cv2.INTER_AREA); bg = np.dstack([cv2.medianBlur((q[..., c]*255).astype(np.uint8), bgk) for c in range(3)]).astype(f32)/255; bg = cv2.resize(cv2.GaussianBlur(bg, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)
    L = img.max(-1); res = np.clip((img-bg).max(-1), 0, 1); S = cv2.GaussianBlur(L, (0, 0), sig)-cv2.GaussianBlur(L, (0, 0), sig*6)
    # 1: saturated cores of the bright, spiked stars
    core0 = cv2.morphologyEx((cv2.GaussianBlur(img.min(-1), (0, 0), 1.0) > white).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))); n, lab, st, ce = cv2.connectedComponentsWithStats(core0, connectivity=8); area = st[:, 4]; asp = np.maximum(st[:, 2], st[:, 3])/np.maximum(np.minimum(st[:, 2], st[:, 3]), 1); ids = np.flatnonzero((np.arange(n) > 0) & (area > 25) & (asp < 2.6)); xy1 = ce[ids]; core1 = np.sqrt(area[ids]/math.pi)*1.15
    if len(xy1) > 1:                                                     # merge fragments of the same star
        o = np.argsort(-core1); keep = []
        for i in o:
            if all(np.hypot(*(xy1[i]-xy1[k])) > 1.6*core1[k]+4 for k in keep): keep.append(i)
        xy1, core1 = xy1[keep], core1[keep]
    near = np.zeros((H, W), np.uint8)
    for (x, y), r in zip(xy1, core1): cv2.circle(near, (int(x), int(y)), int(2.2*r+4), 1, -1)
    # 2: ordinary stars, judged against the local texture of the gas
    rms = np.sqrt(blur(np.minimum(np.abs(S), 0.12)**2, 48)); tl = np.maximum(thr, 3.2*rms); m = ((S > tl) & (near == 0)).astype(np.uint8); n, lab, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8); area = st[:, 4]; bw, bh = st[:, 2], st[:, 3]; asp = np.maximum(bw, bh)/np.maximum(np.minimum(bw, bh), 1); dens = area/(bw*bh)
    pk = np.zeros(n, f32); np.maximum.at(pk, lab.ravel(), S.ravel()); ok = (np.arange(n) > 0) & (area >= 3) & (((asp < 1.9) & (dens > 0.45)) | ((pk > 0.45) & (asp < 3)))
    ids = np.flatnonzero(ok); core = np.r_[core1, np.sqrt(area[ids]/math.pi)]; xy = np.vstack([xy1.reshape(-1, 2), ce[ids]]); o = np.argsort(-core); core, xy = core[o], xy[o]; ids = np.arange(len(core)); print("  cores", len(core1), "small", len(o)-len(core1), end=";")
    ang = spikes if spikes is not None else spike_angles(res, [(x, y, r) for (x, y), r in zip(xy, core)]); mask = np.zeros((H, W), np.uint8); size = np.zeros(len(ids)); th = np.radians(np.arange(0, 360, 6)); rb = cv2.GaussianBlur(res, (0, 0), 1.5)
    src = img; img = img.copy(); rb0 = cv2.GaussianBlur(L, (0, 0), 2.0); xm = np.zeros((H, W), np.uint8)
    for u, v, w, ln in extra:
        for a in ang: cv2.line(xm, (int(u*W), int(v*H)), (int(u*W+ln*W*math.cos(math.radians(a))), int(v*H-ln*W*math.sin(math.radians(a)))), 1, int(w))
    for u0, v0, u1, v1, w in segs: cv2.line(xm, (int(u0*W), int(v0*H)), (int(u1*W), int(v1*H)), 1, int(w))
    ok = xm[np.clip(xy[:, 1].astype(int), 0, H-1), np.clip(xy[:, 0].astype(int), 0, W-1)] == 0; xy, core, size = xy[ok], core[ok], size[ok]; ids = np.arange(len(core))
    for i, ((x, y), r) in enumerate(zip(xy, core)):
        hal = 1.5*r+1.5
        if r > 2.0:                                                       # measure the halo, subtract it, keep the gas texture beneath
            Rs = np.arange(1.2*r+1, 9*r+30, max(1.0, 0.25*r)); xx = np.clip((x+Rs[:, None]*np.cos(th)).astype(int), 0, W-1); yy = np.clip((y+Rs[:, None]*np.sin(th)).astype(int), 0, H-1); q35 = np.percentile(rb[yy, xx], 35, axis=1); e = np.flatnonzero(q35 < 0.03); e = e[0] if len(e) else len(Rs)-1; R1 = Rs[e]
            pr = np.percentile(img[yy[:e+1], xx[:e+1]], 14, axis=1); pr = pr-pr[-1]; pr = np.maximum.accumulate(np.maximum(pr, 0)[::-1], 0)[::-1]; h = int(R1)+2; x0, y0, x1, y1 = max(int(x)-h, 0), max(int(y)-h, 0), min(int(x)+h+1, W), min(int(y)+h+1, H); gy, gx = np.mgrid[y0:y1, x0:x1]; d = np.hypot(gx-x, gy-y)
            img[y0:y1, x0:x1] -= np.dstack([np.interp(d, Rs[:e+1], pr[:, c], right=0) for c in range(3)]).astype(f32); far = R1; hal = halk*r+3; k2 = min(e+2, len(Rs)-1); ring = rb0[yy[k2], xx[k2]]
            if np.percentile(ring, 72)-np.percentile(ring, 20) < 0.035: hal = max(hal, R1*0.92)   # smooth sky: safe to fill completely
        else: far = hal
        cv2.circle(mask, (int(round(x)), int(round(y))), int(math.ceil(hal))+1, 1, -1)
        if r > 2.6:
            for a in ang:
                ca, sa = math.cos(math.radians(a)), -math.sin(math.radians(a)); d = np.arange(hal, 40*r+60); xx, yy = (x+d*ca).astype(int), (y+d*sa).astype(int); k = (xx >= 0) & (yy >= 0) & (xx < W) & (yy < H); v = rb[yy[k], xx[k]]; vs = np.convolve(v, np.ones(9)/9, "same") if len(v) > 9 else v; bad = np.flatnonzero(vs < spk[0]); e = d[k][bad[0]] if len(bad) else (d[k][-1] if k.any() else hal); wl = max(3, spk[1]*r); we = wl+spk[2]*e; px, py = -sa, ca
                cv2.fillConvexPoly(mask, np.array([(x+px*wl/2, y+py*wl/2), (x+e*ca+px*we/2, y+e*sa+py*we/2), (x+e*ca-px*we/2, y+e*sa-py*we/2), (x-px*wl/2, y-py*wl/2)]).round().astype(np.int32), 1); far = max(far, min(e, reach*r+16))
        size[i] = far
    mask |= xm; mask = cv2.dilate(mask, np.ones((3, 3), np.uint8)) > 0; img = np.clip(img, 0, 1); gas = fill(img, mask)
    grain = img-blur(img, 5); gas = np.where(mask[..., None], np.clip(gas+np.roll(np.where(mask[..., None], 0, grain), (57, 83), (0, 1))*0.8, 0, 1), img); diff = np.clip(src-gas, 0, 1)*(1-xm[..., None]); mx = diff.max(-1, keepdims=True); diff = mx+(diff-mx)*starsat; img = src
    lin = np.where(diff <= 0.04045, diff/12.92, ((diff+0.055)/1.055)**2.4); npatch = min(int((size >= minpatch).sum()), maxpatch); o = np.argsort(-size); A = np.zeros((atlas, atlas, 3), np.uint8); rect = np.zeros((len(ids), 4)); X = Y = 0; rowh = 0; kind = np.zeros(len(ids), int); flux = np.zeros((len(ids), 3)); placed = 0
    for j, i in enumerate(o):
        x, y = xy[i]; h = int(math.ceil(size[i]*1.04))+2
        if j < npatch:
            x0, y0 = int(round(x))-h, int(round(y))-h; p = np.zeros((2*h+1, 2*h+1, 3), f32); a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x0+2*h+1, W), min(y0+2*h+1, H); p[b0-y0:b1-y0, a0-x0:a1-x0] = diff[b0:b1, a0:a1]
            yy, xx = np.mgrid[-h:h+1, -h:h+1]; rr = np.hypot(xx, yy); hl = max(core[i]*5, 12); wd = np.clip((h-rr)/(0.12*h+1), 0, 1); w2 = np.zeros_like(rr); 
            for a in ang: ca, sa = math.cos(math.radians(a)), -math.sin(math.radians(a)); al = xx*ca+yy*sa; pr = np.abs(-xx*sa+yy*ca); w2 = np.maximum(w2, np.where(al > 0, np.exp(-(pr/(0.45*core[i]+2.0))**4), 0))
            w2 = np.maximum(w2, np.exp(-(rr/hl)**4)); p *= (wd*w2)[..., None]; s = min(1.0, pcap/(2*h+1)); 
            if s < 1: p = cv2.resize(p, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            ph, pw = p.shape[:2]
            if X+pw+2 > atlas: X = 0; Y += rowh+2; rowh = 0
            if Y+ph+2 <= atlas: A[Y:Y+ph, X:X+pw] = np.round(p*255); rect[i] = (X/atlas, Y/atlas, (X+pw)/atlas, (Y+ph)/atlas); X += pw+2; rowh = max(rowh, ph); kind[i] = 1; size[i] = h+0.5; placed += 1; continue
        h = min(h, 9); a0, b0, a1, b1 = max(int(x)-h, 0), max(int(y)-h, 0), min(int(x)+h+1, W), min(int(y)+h+1, H); flux[i] = lin[b0:b1, a0:a1].sum((0, 1))
    used = min(atlas, int(math.ceil((Y+rowh+2)/256))*256); A = A[:used]; rect[:, 1] *= atlas/used; rect[:, 3] *= atlas/used
    if verbose: print(f"  {len(ids)} stars lifted, {placed} as sprites (atlas {atlas}x{used}), spikes at {ang}, masked {mask.mean()*100:.1f}%", flush=True)
    tab = dict(uv=((xy+0.5)/[W, H]).astype(f32), size=(size/W).astype(f32), core=(core/W).astype(f32), kind=kind, rect=rect.astype(f32), flux=(flux/W/W*4e6).astype(f32)); return gas, tab, A, mask
def lift_small(img, thr=0.07, rmax=2.7, white=0.80, sig=1.0, halo=2.2, bigr=5.5, verbose=True):
    """Lift only the small stars, which come away cleanly. Large stars keep every original pixel, spikes included, and stay in the picture.
    Returns the picture without its small stars, a table of the small stars, and a list of the large ones (x, y, core radius in pixels)."""
    H, W = img.shape[:2]; L = img.max(-1); S = cv2.GaussianBlur(L, (0, 0), sig)-cv2.GaussianBlur(L, (0, 0), sig*3.2)
    core0 = cv2.morphologyEx((cv2.GaussianBlur(img.min(-1), (0, 0), 1.0) > white).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))); n, lab, st, ce = cv2.connectedComponentsWithStats(core0, connectivity=8); area = st[:, 4]; asp = np.maximum(st[:, 2], st[:, 3])/np.maximum(np.minimum(st[:, 2], st[:, 3]), 1); k = (np.arange(n) > 0) & (area > 18) & (asp < 3); big = np.c_[ce[k], np.sqrt(area[k]/math.pi)*1.1]
    rms = np.sqrt(blur(np.minimum(np.abs(S), 0.10)**2, 32)); m = (S > np.maximum(thr, 2.6*rms)).astype(np.uint8); n, lab, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8); area = st[:, 4]; bw, bh = st[:, 2], st[:, 3]; asp = np.maximum(bw, bh)/np.maximum(np.minimum(bw, bh), 1); dens = area/(bw*bh); r = np.sqrt(area/math.pi); rnd = (np.arange(n) > 0) & (area >= 3) & (asp < 1.8) & (dens > .5)
    b2 = rnd & (r > rmax); big = np.vstack([big, np.c_[ce[b2], r[b2]]]) if b2.any() else big; o = np.argsort(-big[:, 2]); big = big[o]; near = np.zeros((H, W), np.uint8); keep = []
    for j, (x, y, q) in enumerate(big):
        if near[min(int(y), H-1), min(int(x), W-1)] and q < 6: continue
        keep.append(j); cv2.circle(near, (int(x), int(y)), int(bigr*q+4), 1, -1)
    big = big[keep]; ids = np.flatnonzero(rnd & (r <= rmax)); xy = ce[ids]; ok = near[np.clip(xy[:, 1].astype(int), 0, H-1), np.clip(xy[:, 0].astype(int), 0, W-1)] == 0; xy, core = xy[ok], r[ids][ok]; mask = np.zeros((H, W), np.uint8)
    for (x, y), q in zip(xy, core): cv2.circle(mask, (int(round(x)), int(round(y))), int(math.ceil(halo*q+1.6)), 1, -1)
    mask = mask > 0; gas = fill(img, mask, 7); diff = np.clip(img-gas, 0, 1); lin = lambda a: np.where(a <= 0.04045, a/12.92, ((a+0.055)/1.055)**2.4); flux = np.zeros((len(xy), 3)); h = int(math.ceil(halo*rmax+2)); X, Y = np.round(xy).astype(int).T
    for i, (x, y, q) in enumerate(zip(X, Y, core)):
        e = int(math.ceil(halo*q+2)); a0, b0, a1, b1 = max(x-e, 0), max(y-e, 0), min(x+e+1, W), min(y+e+1, H); g = gas[b0:b1, a0:a1]; flux[i] = np.maximum(lin(img[b0:b1, a0:a1])-lin(g), 0).sum((0, 1))
    if verbose: print(f"  {len(xy)} small stars lifted, {len(big)} large ones left in place, touched {mask.mean()*100:.1f}%", flush=True)
    tab = dict(uv=((xy+0.5)/[W, H]).astype(f32), size=(halo*core/W).astype(f32), core=(core/W).astype(f32), kind=np.zeros(len(xy), int), rect=np.zeros((len(xy), 4), f32), flux=(flux/W/W*4e6).astype(f32)); return gas, tab, big.astype(f32)
def star_mask(shape, big, k, soft=0.35):
    """Soft discs round the large stars; k = radius in units of the star's core."""
    m = np.zeros(shape, f32)
    for x, y, r in big:
        R = k*r+4; e = int(R)+2; x0, y0, x1, y1 = max(int(x)-e, 0), max(int(y)-e, 0), min(int(x)+e+1, shape[1]), min(int(y)+e+1, shape[0])
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(f32); d = np.hypot(xx-x, yy-y)/R; q = np.clip((1-d)/soft, 0, 1); m[y0:y1, x0:x1] = np.maximum(m[y0:y1, x0:x1], q*q*(3-2*q))
    return m
def flatten(D, big, k, add=6., rim=.5):
    """Give every large star one single depth, so that it never bends as the view moves."""
    D = D.copy(); H, W = D.shape
    for x, y, r in big[::-1]:
        R = k*r+add; e = int(R*(1+rim))+2; xi, yi = int(np.clip(x, 0, W-1)), int(np.clip(y, 0, H-1)); x0, y0, x1, y1 = max(xi-e, 0), max(yi-e, 0), min(xi+e+1, W), min(yi+e+1, H)
        if x1 <= x0 or y1 <= y0 or not (0 <= x < W and 0 <= y < H): continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(f32); d = np.hypot(xx-x, yy-y)/R; w = np.clip((1+rim-d)/rim, 0, 1); w = w*w*(3-2*w); c = float(np.median(D[max(yi-4, 0):yi+5, max(xi-4, 0):xi+5])); D[y0:y1, x0:x1] += (c-D[y0:y1, x0:x1])*w
    return D
def front_stars(dist, big, k=5.5, reach=50, solid=None):
    """Large stars close to the edge of a front layer belong wholly to it; dist = pixels outside that layer. Returns their list."""
    H, W = dist.shape; return np.array([b for b in big if 0 <= b[0] < W and 0 <= b[1] < H and dist[int(b[1]), int(b[0])] < k*b[2]+4+reach], f32).reshape(-1, 3)
def pad_top(gas, tab, frac, dark=0.10, seed=3, clean=None):
    """Continue the sky above the frame (for the dome): smooth extension of the top rows, their texture mirrored, stars re-dealt."""
    H, W = gas.shape[:2]; p = int(H*frac); cl = gas if clean is None else clean; top = cl[:p][::-1]; m = np.zeros((H+p, W), bool); m[:p] = True; base = fill(np.vstack([np.zeros((p, W, 3), f32), cl]), m)[:p]; big = np.vstack([np.zeros((p, W, 3), f32), gas]); y = np.linspace(0, 1, p)[:, None, None]; f = dark+(1-dark)*y*y*(3-2*y)
    t = top-blur(top, 70); far = cv2.GaussianBlur(cv2.dilate((cv2.GaussianBlur(t.max(-1), (0, 0), 2) > .022).astype(np.uint8), np.ones((31, 31), np.uint8)).astype(f32), (0, 0), 12)[..., None]; top = blur(top, 70)+np.clip(t, -.05, .03)*(1-far)            # no mirrored star spikes
    q = int(.10*H); r = big[p:p+q]; b = blur(cl[:q], 70); w = (np.clip(1-np.arange(q)/q, 0, 1)**1.2)[:, None, None]*far[::-1][:q]; big[p:p+q] = r+(np.minimum(r, b+.012)-r)*w        # spikes that run off the picture fade out before its edge
    big[:p] = np.clip((base+(top-blur(top, 70))*np.clip(y*1.5, 0, 1))*f, 0, 1); rs = np.random.RandomState(seed); uv = tab["uv"]; k = np.flatnonzero((uv[:, 1] < frac) & (tab["size"] < 0.03)); v2 = (p-uv[k, 1]*H)/(H+p); u2 = (uv[k, 0]+0.37+0.02*rs.rand(len(k))) % 1.0
    out = {a: np.concatenate([b, b[k]]) for a, b in tab.items()}; out["uv"] = np.vstack([np.c_[uv[:, 0], (uv[:, 1]*H+p)/(H+p)], np.c_[u2, v2]]).astype(f32); return big, out, p
def clouds(h, w, seed=1, base=6, octaves=6, stretch=(1.0, 1.0), rough=0.55):
    """Soft fractal noise field, roughly -1..1."""
    rs = np.random.RandomState(seed); o = np.zeros((h, w), f32); a = 1.0
    for i in range(octaves): n = base*2**i; g = rs.randn(max(3, int(n*h/w*stretch[1])+3), max(3, int(n*stretch[0])+3)).astype(f32); o += a*cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); a *= rough
    return o/2.2
def guided(I, p, r, eps):
    b = lambda a: cv2.boxFilter(a, -1, (2*r+1, 2*r+1), borderType=cv2.BORDER_REPLICATE); mi, mp = b(I), b(p); a = (b(I*p)-mi*mp)/(b(I*I)-mi*mi+eps); q = mp-a*mi; return b(a)*I+b(q)
def bandpass(L, scales, weights): return sum(w*(blur(L, a)-blur(L, b)) for (a, b), w in zip(scales, weights))
def norm01(a, lo=1, hi=99): p, q = np.percentile(a[::8, ::8], [lo, hi]); return np.clip((a-p)/(q-p+1e-9), 0, 1)
def tame(D, slope, med=25, big=None, k=5.5):
    """Relief that a moving camera can look at from the side: details too small to have a depth of their own are dropped, and no slope is steeper than `slope` (depth per pixel).
    Without this, a small bright wisp stands up like a needle and turns into a long horn when seen obliquely."""
    a = cv2.medianBlur(np.round(np.clip(D, 0, 1)*65535).astype(np.uint16), 5); a = cv2.medianBlur((a >> 8).astype(np.uint8), med).astype(f32)/255 if med > 5 else a.astype(f32)/65535; a = cv2.GaussianBlur(a, (0, 0), 1.5); lo, hi = a.copy(), a.copy(); H, W = a.shape
    def shift(z, dx, dy): o = z; o = np.pad(o, ((max(dy, 0), max(-dy, 0)), (max(dx, 0), max(-dx, 0))), mode="edge"); return o[max(-dy, 0):max(-dy, 0)+H, max(-dx, 0):max(-dx, 0)+W]
    for n in (128, 64, 32, 16, 8, 4, 2, 1, 1):                                  # lowest and highest surface with that slope; the answer lies half-way between them
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1), (2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (1, -2), (-1, 2), (-1, -2)):
            c = slope*n*math.hypot(dx, dy); lo = np.minimum(lo, shift(lo, dx*n, dy*n)+c); hi = np.maximum(hi, shift(hi, dx*n, dy*n)-c)
    a = cv2.GaussianBlur((lo+hi)/2, (0, 0), 3.); return flatten(a, big, k, 1.5, 1.3) if big is not None and len(big) else a
def cached2(name, fn):
    import pickle; p = f"{fl.SCR}/tex/_small_{name}.pkl"
    if not os.path.exists(p): g, t, b = fn(); pickle.dump((np.round(g*65535).astype(np.uint16), t, b), open(p, "wb"), 4); return g, t, b
    g, t, b = pickle.load(open(p, "rb")); return g.astype(f32)/65535, t, b
def cached(name, fn):
    """Keep slow star separations on disk so depth work can be repeated quickly."""
    import pickle; p = f"{fl.SCR}/tex/_lift_{name}.pkl"
    if not os.path.exists(p): g, t, A, m = fn(); pickle.dump((np.round(g*65535).astype(np.uint16), t, A), open(p, "wb"), 4)
    g, t, A = pickle.load(open(p, "rb")); return g.astype(f32)/65535, t, A
def save(name, back=None, backD=None, front=None, alpha=None, frontD=None, stars=None, atlas=None, dw=2048, **extra):
    if atlas is None and stars is not None: atlas = np.zeros((64, 64, 3), np.uint8)
    u8 = lambda a: np.round(np.clip(a, 0, 1)*255).astype(np.uint8); d2 = lambda d: cv2.resize(np.dstack([d, d]).astype(f32), (dw, int(round(dw*d.shape[0]/d.shape[1]))), interpolation=cv2.INTER_AREA)
    if back is not None: fl.make_tex(name+"_b", u8(back), 0, force=True); fl.make_tex(name+"_bd", d2(backD), 2, force=True)
    if front is not None: fl.make_tex(name+"_f", np.dstack([u8(front), u8(alpha)]), 0, force=True); fl.make_tex(name+"_fd", d2(frontD), 2, force=True)
    if atlas is not None: fl.make_tex(name+"_s", atlas, 0, force=True); np.savez(f"{fl.TEXD}/{name}_s.npz", **stars, **extra)
