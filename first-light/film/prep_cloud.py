"""A tiling block of cloud noise: billows (inverted cell noise), soft gradient noise and their mixtures, 128 cubed."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
import numpy as np, fl
from scipy.spatial import cKDTree
N = 128; g = (np.stack(np.meshgrid(*[np.arange(N)]*3, indexing="ij"), -1).reshape(-1, 3)+.5)/N; rs = np.random.RandomState(4)
def cells(f):
    p = (np.stack(np.meshgrid(*[np.arange(f)]*3, indexing="ij"), -1).reshape(-1, 3)+rs.rand(f**3, 3))/f; d, _ = cKDTree(p, boxsize=1.0).query(g, workers=2); return np.clip(1-d*f/1.05, 0, 1).reshape(N, N, N)
def soft(f, oct=5):
    o = np.zeros((N, N, N)); k = np.fft.fftfreq(N)*N; K = np.sqrt(sum(a*a for a in np.meshgrid(k, k, k, indexing="ij"))); K[0, 0, 0] = 1; F = np.fft.fftn(rs.randn(N, N, N))*np.where(K < f*.6, 0, 1)*K**-2.35*np.exp(-(K/(f*2**oct))**2); F[0, 0, 0] = 0; o = np.fft.ifftn(F).real; return np.clip(o/o.std()*.19+.5, 0, 1)
w4, w8, w14, w22, w36 = (cells(f) for f in (4, 8, 14, 22, 36)); wl = w4*.60+w8*.27+w14*.13; wd = w8*.45+w14*.0+w22*.35+w36*.20; p = soft(3); pw = np.clip((p-(1-wl)*.55)/(1-(1-wl)*.55), 0, 1); st = lambda a: np.clip((a-np.percentile(a, .5))/(np.percentile(a, 99.5)-np.percentile(a, .5)), 0, 1)
u = lambda a: np.round(st(a)*255).astype(np.uint32); V = u(pw) | (u(wl) << 8) | (u(wd) << 16) | (u(soft(2, 4)) << 24); np.save(fl.TEXD+"/cloud3d.npy", V.astype(np.uint32)); print("cloud block", V.shape)
