"""Build every nebula used in the film."""
from neb import *
def show(name, *ims, h=520):
    o = []
    for a in ims: a = np.dstack([a]*3) if a.ndim == 2 else a; o.append(cv2.resize(np.clip(a, 0, 1), (int(a.shape[1]*h/a.shape[0]), h), interpolation=cv2.INTER_AREA))
    cv2.imwrite(f"{fl.SCR}/thumbs/n_{name}.jpg", (np.hstack(o)[..., ::-1]*255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 85])
def cliffs():
    a = load("cliffs_webb.tif", 7680); gas, tab, A, mk = lift_stars(a, thr=0.085, maxpatch=520, extra=[(0.7835, -0.004, 26, 0.30)]); H, W = gas.shape[:2]; g = blur(gas, 6)
    warm = g[..., 0]*1.0-g[..., 2]*0.92; w = np.clip((warm+0.02)/0.10, 0, 1); y = np.arange(H)[:, None]/H; seed = blur(w, 14); below = np.maximum.accumulate(np.where(y > 0.14, seed, 0)*(seed > 0.55), 0) > 0.55; prior = np.interp(np.arange(W)/W, [0, .05, .13, .19, .22, .26, .35, .45, .55, .62, .7, .8, .9, 1], [.2, .22, .3, .27, .35, .45, .40, .36, .42, .44, .42, .36, .33, .2]); below = np.where(y < prior[None]-0.055, 0, below.astype(f32)); w = np.where(y < prior[None]-0.055, 0, w); m = np.clip(np.maximum(w*(blur(below, 30) > 0.12), blur(below, 3)), 0, 1); m[int(H*0.62):] = 1
    m = np.clip((blur(m, 2.0)-0.35)/0.4, 0, 1); L = gas.max(-1); solid = m > 0.5; ridge = np.argmax(solid, 0).astype(f32); ridge = cv2.GaussianBlur(ridge[None], (0, 0), 90)[0]; ramp = np.clip((np.arange(H)[:, None]-ridge[None])/(H-ridge[None]), 0, 1)
    bump = bandpass(L, [(3, 14), (12, 60), (50, 260)], [0.35, 0.8, 1.0]); D = np.clip(0.30+0.55*ramp**0.8+0.75*bump, 0.02, 1); Df = fill(np.where(solid, D, 0), ~solid); back = fill(gas, m > 0.02); bd = np.clip(0.10+0.25*bandpass(back.max(-1), [(40, 200)], [1.0]), 0, 1)
    save("cliffs", back, bd, gas, m, blur(Df.astype(f32), 2.5), tab, A); show("cliffs", a, gas, back, m, Df)
if __name__ == "__main__":
    for k in sys.argv[1:]: print(k, flush=True); globals()[k]()
