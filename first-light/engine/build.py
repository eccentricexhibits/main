#!/usr/bin/env python3
"""Compile the renderer (ISPC kernels + C++/Embree) into one shared library."""
import re, subprocess, sys, os, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get("FL_BUILD", (os.environ.get("FL_WORK") or os.path.join(os.path.dirname(HERE), "work")) + "/build"); os.makedirs(OUT, exist_ok=True)
TYPE = re.compile(r'((?:static\s+|const\s+|uniform\s+|varying\s+)*(?:float3|float|unsigned int(?:32|16|8)?|int|bool|RGBA)\s+)(?=[A-Za-z_])')
def split_decls(src):
    """ISPC forbids `float a = 1, b = a;` -- rewrite as separate declarations."""
    out, i, n, start = [], 0, len(src), True
    while i < n:
        if src.startswith("//", i): j = src.find("\n", i); j = n if j < 0 else j; out.append(src[i:j]); i = j; continue
        if src[i] == "#" and start: j = src.find("\n", i); j = n if j < 0 else j; out.append(src[i:j]); i = j; continue
        if start:
            m = TYPE.match(src, i)
            if m:
                j, d, parts, last = m.end(), 0, [], m.end(); ok = False
                while j < n:
                    c = src[j]
                    if c in "([{": 
                        if c == "{" and "=" not in src[last:j]: break
                        d += 1
                    elif c in ")]}":
                        d -= 1
                        if d < 0: break
                    elif c == "," and d == 0: parts.append(src[last:j]); last = j+1
                    elif c == ";" and d == 0: parts.append(src[last:j]); ok = True; break
                    j += 1
                if ok and len(parts) > 1 and any("=" in p for p in parts):
                    out.append(" ".join(m.group(1) + p.strip() + ";" for p in parts)); i = j+1; continue
        c = src[i]
        if c in ";{}": start = True
        elif c == ")" : start = True
        elif not c.isspace(): start = False
        out.append(c); i += 1
    return "".join(out)
def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True); return p.returncode, p.stdout + p.stderr
def main():
    want = sys.argv[1:]
    for f in os.listdir(HERE):
        if f.endswith((".ispc", ".isph")): 
            s = split_decls(open(os.path.join(HERE, f)).read()); p = os.path.join(OUT, f)
            if not os.path.exists(p) or open(p).read() != s: open(p, "w").write(s)
    ks = [f[:-5] for f in os.listdir(HERE) if f.endswith(".ispc")]; hdr = os.path.getmtime(os.path.join(OUT, "common.isph")); jobs = []
    for k in ks:
        o = os.path.join(OUT, k + ".o"); s = os.path.join(OUT, k + ".ispc")
        if want or not os.path.exists(o) or os.path.getmtime(o) < max(os.path.getmtime(s), hdr):
            jobs.append((k, ["ispc", "--target=avx512spr-x16", "--math-lib=fast", "--opt=fast-math", "--pic", "-O2", "--wno-perf", "--woff", "-I", "/usr/include", s, "-o", o, "-h", os.path.join(OUT, k + "_ispc.h")]))
    bad = False
    with cf.ThreadPoolExecutor(4) as ex:
        for (k, _), (rc, log) in zip(jobs, ex.map(lambda j: run(j[1]), jobs)):
            if rc: bad = True; print("==", k, "FAILED\n", log[:3500])
            elif "Warning" in log: print("==", k, log[:600])
    if bad: sys.exit(1)
    cpp = os.path.join(HERE, "core.cpp")
    if os.path.exists(cpp):
        rc, log = run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-std=c++20", "-I", OUT, cpp] + [os.path.join(OUT, k + ".o") for k in ks] + ["-o", os.path.join(OUT, "libfl.so"), "-lembree4"])
        if rc: print(log[:4000]); sys.exit(1)
    print("built", ", ".join(k for k, _ in jobs) or "nothing new")
main()
