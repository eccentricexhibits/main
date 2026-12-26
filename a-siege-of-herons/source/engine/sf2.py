"""Minimal SoundFont 2 reader: turns a preset into a list of playable zones."""
import struct
import numpy as np

_PH = np.dtype([('name','S20'),('preset','<u2'),('bank','<u2'),('bag','<u2'),('lib','<u4'),('genre','<u4'),('morph','<u4')])
_BAG = np.dtype([('gen','<u2'),('mod','<u2')])
_GEN = np.dtype([('op','<u2'),('amt','<i2')])
_INST = np.dtype([('name','S20'),('bag','<u2')])
_SH = np.dtype([('name','S20'),('start','<u4'),('end','<u4'),('ls','<u4'),('le','<u4'),('rate','<u4'),('root','u1'),('corr','i1'),('link','<u2'),('type','<u2')])

# generator defaults (only the ones we use)
_DEF = {8:13500, 9:0, 17:0, 33:-12000, 34:-12000, 35:-12000, 36:-12000, 37:0, 38:-12000, 39:0, 40:0,
        48:0, 51:0, 52:0, 54:0, 56:100, 57:0, 58:-1, 0:0,1:0,2:0,3:0,4:0,12:0,45:0,50:0}

def tc(x):  # timecents -> seconds
    return 2.0 ** (x / 1200.0)

class SF2:
    def __init__(self, path):
        self.path = path
        with open(path, 'rb') as f:
            f.read(12)
            chunks = {}
            while True:
                h = f.read(8)
                if len(h) < 8: break
                cid, sz = h[:4], struct.unpack('<I', h[4:])[0]
                if cid == b'LIST':
                    typ = f.read(4); end = f.tell() + sz - 4
                    while f.tell() < end:
                        c, s = struct.unpack('<4sI', f.read(8))
                        chunks[c] = (f.tell(), s)
                        f.seek(s + (s & 1), 1)
                else:
                    f.seek(sz + (sz & 1), 1)
            def arr(c, dt):
                off, s = chunks[c]; f.seek(off); return np.frombuffer(f.read(s), dtype=dt)
            self.phdr, self.pbag, self.pgen = arr(b'phdr', _PH), arr(b'pbag', _BAG), arr(b'pgen', _GEN)
            self.inst, self.ibag, self.igen = arr(b'inst', _INST), arr(b'ibag', _BAG), arr(b'igen', _GEN)
            self.shdr = arr(b'shdr', _SH)
            off, s = chunks[b'smpl']
        self.smpl = np.memmap(path, dtype='<i2', mode='r', offset=off, shape=(s // 2,))
        self._cache = {}

    @staticmethod
    def _bag_gens(bag, gen, i):
        g = gen[bag['gen'][i]:bag['gen'][i + 1]]
        return {int(o): int(a) for o, a in zip(g['op'], g['amt'])}

    @staticmethod
    def _rng(g, op):
        if op not in g: return (0, 127)
        v = g[op] & 0xffff
        return (v & 255, v >> 8)

    def zones(self, bank, prog):
        key = (bank, prog)
        if key in self._cache: return self._cache[key]
        idx = [i for i in range(len(self.phdr) - 1) if self.phdr['bank'][i] == bank and self.phdr['preset'][i] == prog]
        if not idx: raise KeyError(f'no preset {bank}:{prog} in {self.path}')
        p = idx[0]; out = []
        pglob = {}
        for pb in range(self.phdr['bag'][p], self.phdr['bag'][p + 1]):
            pg = self._bag_gens(self.pbag, self.pgen, pb)
            if 41 not in pg:
                pglob = pg; continue
            pz = {**pglob, **pg}
            pk, pv = self._rng(pz, 43), self._rng(pz, 44)
            ii = pz[41] & 0xffff
            iglob = {}
            for ib in range(self.inst['bag'][ii], self.inst['bag'][ii + 1]):
                ig = self._bag_gens(self.ibag, self.igen, ib)
                if 53 not in ig:
                    iglob = ig; continue
                iz = {**iglob, **ig}
                ik, iv = self._rng(iz, 43), self._rng(iz, 44)
                kl, kh = max(pk[0], ik[0]), min(pk[1], ik[1])
                vl, vh = max(pv[0], iv[0]), min(pv[1], iv[1])
                if kl > kh or vl > vh: continue
                g = {}
                for op, d in _DEF.items():
                    v = iz.get(op, d)
                    if op in pz and op not in (54, 57, 58, 0, 1, 2, 3, 4, 12, 45, 50): v += pz[op]
                    g[op] = v
                s = self.shdr[iz[53] & 0xffff]
                root = g[58] if g[58] >= 0 else int(s['root'])
                out.append(dict(
                    key=(kl, kh), vel=(vl, vh), name=s['name'].split(b'\0')[0].decode('latin1'),
                    start=int(s['start']) + g[0] + 32768 * g[4], end=int(s['end']) + g[1] + 32768 * g[12],
                    ls=int(s['ls']) + g[2] + 32768 * g[45], le=int(s['le']) + g[3] + 32768 * g[50],
                    rate=int(s['rate']), root=root, tune=g[51] * 100 + g[52] + int(s['corr']), scale=g[56] / 100.0,
                    atten=g[48], pan=g[17] / 1000.0, loop=(g[54] & 1) == 1, excl=g[57], stype=int(s['type']) & 0x7fff,
                    delay=tc(g[33]), attack=tc(g[34]), hold=tc(g[35]), decay=tc(g[36]), sustain=g[37] / 10.0,
                    release=tc(g[38]), k2hold=g[39], k2decay=g[40], fc=g[8], q=g[9]))
        self._cache[key] = out
        return out

    def pick(self, bank, prog, key, vel):
        return [z for z in self.zones(bank, prog) if z['key'][0] <= key <= z['key'][1] and z['vel'][0] <= vel <= z['vel'][1]]

    def data(self, z):
        return np.asarray(self.smpl[z['start']:z['end']], dtype=np.float32) / 32768.0

if __name__ == '__main__':
    import sys
    sf = SF2(sys.argv[1]); bank, prog = int(sys.argv[2]), int(sys.argv[3])
    d = {}
    for z in sf.zones(bank, prog): d.setdefault(z['key'], []).append(z)
    for k in sorted(d):
        zs = d[k]; vs = sorted({z['vel'] for z in zs})
        z = zs[0]
        print(k, 'layers', len(vs), 'ex:', z['name'], f"{(z['end']-z['start'])/z['rate']:.2f}s", 'rate', z['rate'], 'root', z['root'], 'loop', z['loop'], 'type', z['stype'], 'excl', z['excl'], 'atten', z['atten'], 'rel %.2f' % z['release'], 'pan', sorted({y['pan'] for y in zs}))
