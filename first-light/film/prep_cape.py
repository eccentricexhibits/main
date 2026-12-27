"""Launch region: Florida's Space Coast at 30 m (Harmonized Landsat Sentinel-2, 27 Feb 2023), ocean evened out beyond the swath. Works in strips to stay small in memory."""
from prep_misc import *
import cv2
def cape(tag="S30_2023-02-27", N=4, T=2048):
    H = W = N*T; tile = lambda i, j: cv2.imread(f"{A}hls/cape/{tag}_{i}_{j}.png", cv2.IMREAD_UNCHANGED)[..., 2::-1]; LUT = lin(np.arange(256, dtype=np.uint8)); s = LUT[np.vstack([np.hstack([cv2.resize(tile(i, j), (256, 256), interpolation=cv2.INTER_AREA) for j in range(N)]) for i in range(N)])]
    water = ((s[..., 2] > s[..., 0]*1.35) | (s.max(-1) < .004)).astype(f32); yy, xx = np.mgrid[0:1024, 0:1024]/1024.; coast = np.interp(yy, [0, .10, .25, .40, .47, .53, .55, .62, .75, 1.0], [.305, .335, .40, .49, .555, .60, .575, .57, .60, .67]); water *= np.clip((xx-coast+.02)/.02, 0, 1); water = cv2.GaussianBlur(cv2.morphologyEx(water.astype(f32), cv2.MORPH_CLOSE, np.ones((9, 9))), (0, 0), 1.5); out = np.empty((H, W, 3), np.uint8); base = np.array([.0085, .028, .058], f32); ok = cv2.morphologyEx((s.max(-1) > 0).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)); ok[:, 860:] = 0; fd = np.clip(cv2.distanceTransform(ok, cv2.DIST_L2, 5)/70., 0, 1).astype(f32); fd = fd*fd*(3-2*fd)
    for i in range(N):
        for j in range(N):
            for h in range(2):
                y0, x0 = i*T+h*T//2, j*T; L = LUT[tile(i, j)[h*T//2:(h+1)*T//2]]; my, mx = np.mgrid[y0:y0+T//2, x0:x0+T].astype(f32); w = cv2.remap(water.astype(f32), (mx+.5)/8-.5, (my+.5)/8-.5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., None]; kk = cv2.remap(fd, (mx+.5)/8-.5, (my+.5)/8-.5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., None]; sea = base+kk*np.dstack([L[..., 0]*.55+L[..., 1]*.03, L[..., 1]*.62, L[..., 2]*.52]); c = np.clip((L.min(-1)-.18)/.2, 0, 1)[..., None]; sea = sea*(1-c)+L*c; out[y0:y0+T//2, x0:x0+T] = srgb8(L*(1-w)+sea*w)
    cv2.imwrite(fl.SCR+"/thumbs/reg_cape.jpg", cv2.resize(out, (900, 900), interpolation=cv2.INTER_AREA)[..., ::-1]); fl.make_tex("reg_cape", out, 0, force=True)
cape()
