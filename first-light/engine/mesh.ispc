#include "common.isph"
#include "embree4/rtcore.isph"
// Spacecraft renderer: Embree ray tracing, GGX metals, crinkled foil, one bounce of environment light.
struct Mat { float col[3]; float metal; float rough, bump, freq, emis; float col2[3]; float p0; int kind; int pad[3]; };
struct Lobe { float dir[3]; float sharp; float col[3]; float pad; };
struct Lamp { float pos[3]; float rad; float col[3]; float pad; };   // small warm light, e.g. a fire: position relative to the camera
struct World {
  float sun[3]; float sunI; float sunc[3]; float sunr;       // direction, irradiance, colour, angular radius
  float Ec[3]; float Er; float EM[9]; float Eon, Eamb, skyk; // Earth centre relative to craft (km), radius, rotation
  float skyM[9]; float fill[3]; float pad;
  int nlobe, frame, spp, bounces; Lobe lobes[6]; int nlamp, smin, padl[2]; Lamp lamps[4];
};
struct Geo { const float * uniform V; const float * uniform N; const float * uniform P0; const int * uniform I; const int * uniform mid; const int * uniform pbase; const float * uniform xf; const Mat * uniform mats; const float * uniform UV; const uniform Tex * uniform * uniform texs; };

struct Hit { bool ok; float t; int gp; int inst; float u, v; };
inline void trace(uniform RTCScene sc, float3 O, float3 D, float tn, float tf, Hit &h) {
  varying RTCRayHit r; r.ray.org_x=O.x; r.ray.org_y=O.y; r.ray.org_z=O.z; r.ray.dir_x=D.x; r.ray.dir_y=D.y; r.ray.dir_z=D.z; r.ray.tnear=tn; r.ray.tfar=tf; r.ray.time=0; r.ray.mask=-1; r.ray.flags=0; r.ray.id=0;
  r.hit.geomID=RTC_INVALID_GEOMETRY_ID; r.hit.instID[0]=RTC_INVALID_GEOMETRY_ID; rtcIntersectV(sc, &r);
  h.ok = r.hit.geomID != RTC_INVALID_GEOMETRY_ID; h.t = r.ray.tfar; h.gp = r.hit.primID; h.inst = r.hit.instID[0]; h.u = r.hit.u; h.v = r.hit.v;
}
inline bool occluded(uniform RTCScene sc, float3 O, float3 D, float tn, float tf) {
  varying RTCRay r; r.org_x=O.x; r.org_y=O.y; r.org_z=O.z; r.dir_x=D.x; r.dir_y=D.y; r.dir_z=D.z; r.tnear=tn; r.tfar=tf; r.time=0; r.mask=-1; r.flags=0; r.id=0; rtcOccludedV(sc, &r); return r.tfar < 0;
}
struct UV2 { float a, b; };
struct Surf { float3 P, N, Ng, col, F0, em; float rough, metal; };

static noinline float3 env(const uniform World * uniform w, const uniform Tex * uniform sky, const uniform Tex * uniform earth, float3 d, float blur) {
  float3 o = {w->fill[0], w->fill[1], w->fill[2]};
  float ecov = 0;
  if (w->Eon > 0) {
    uniform float3 C = umk3(w->Ec[0],w->Ec[1],w->Ec[2]); float b = dot3(d,C); float dd = dot3(C,C) - b*b; float r2 = w->Er*w->Er;
    float lim = sqrt(max(dd,0.f)) - w->Er; float soft = max(blur*b*0.6f, 12.f); ecov = select(b > 0, sat(0.5f - lim/soft), 0.f);
    float3 S = mk3(w->sun[0],w->sun[1],w->sun[2]); float e2 = 0; float3 ec = {0,0,0};
    cif (ecov > 0) {
      float t = b - sqrt(max(r2 - dd, 0.f)); float3 N = norm3(d*t - (float3)C);
      float3 q = mk3(w->EM[0]*N.x+w->EM[1]*N.y+w->EM[2]*N.z, w->EM[3]*N.x+w->EM[4]*N.y+w->EM[5]*N.z, w->EM[6]*N.x+w->EM[7]*N.y+w->EM[8]*N.z);
      float u = satan2(q.y,q.x)/TWOPI + 0.5f, v = 0.5f - asin(clamp(q.z,-1.f,1.f))/PI; float fp = max(blur*t/w->Er, 0.004f)*earth->w/TWOPI; RGBA c = tex_tri(earth, u, v, fp);
      float nl = dot3(N,S); float k = max(nl,0.f)*w->sunI/PI; float rim = pow(1 - max(-dot3(N,d),0.f), 4.f);
      ec = mk3(c.r*k*sstep(-0.05f,0.35f,nl) + 0.010f*k, c.g*k*sstep(-0.05f,0.25f,nl)*0.98f + 0.022f*k, c.b*k*1.05f + 0.05f*k); ec = ec + mk3(0.06f,0.13f,0.27f)*(rim*k*1.1f + 0.012f*w->sunI*sstep(-0.12f,0.2f,nl)); ec = ec*w->Eamb;
    }
    // atmosphere glow at the horizon
    float hal = select(b > 0, sexp(-max(lim,0.f)/max(9.f, soft*0.5f)), 0.f)*(1-ecov); float3 PT = norm3(d*b - (float3)C); float g = sat(dot3(PT,S)+0.15f)*w->sunI*0.05f*w->Eamb; o = o + mk3(0.25f,0.5f,1.f)*(hal*g);
    o = o*(1-ecov) + ec*ecov;
  }
  if (w->skyk > 0) cif (ecov < 1) {
    float3 q = mk3(w->skyM[0]*d.x+w->skyM[1]*d.y+w->skyM[2]*d.z, w->skyM[3]*d.x+w->skyM[4]*d.y+w->skyM[5]*d.z, w->skyM[6]*d.x+w->skyM[7]*d.y+w->skyM[8]*d.z);
    float u = 0.5f - satan2(q.y,q.x)/TWOPI; u -= floor(u); float v = 0.5f - asin(clamp(q.z,-1.f,1.f))/PI; RGBA c = tex_tri(sky,u,v,max(blur,0.002f)*sky->w/TWOPI);
    o = o + mk3(c.r,c.g,c.b)*(w->skyk*(1-ecov));
  }
  for (uniform int i = 0; i < w->nlobe; i++) { float c = d.x*w->lobes[i].dir[0]+d.y*w->lobes[i].dir[1]+d.z*w->lobes[i].dir[2]; uniform float s0 = w->lobes[i].sharp; float s = s0/(1.f+s0*blur*blur); float k = sexp(s*(c-1.f))*(s/s0)*(1-ecov); o = o + mk3(w->lobes[i].col[0],w->lobes[i].col[1],w->lobes[i].col[2])*k; }
  return o;
}

static noinline void surface(const uniform Geo * uniform g, const Hit &h, float3 O, float3 D, float pix, Surf &s) {
  int gp = g->pbase[h.inst] + h.gp; int a = g->I[3*gp], b = g->I[3*gp+1], c = g->I[3*gp+2]; float wu = h.u, wv = h.v, ww = 1-wu-wv;
  float3 A = mk3(g->V[3*a],g->V[3*a+1],g->V[3*a+2]), B = mk3(g->V[3*b],g->V[3*b+1],g->V[3*b+2]), C = mk3(g->V[3*c],g->V[3*c+1],g->V[3*c+2]);
  float3 n = norm3(mk3(g->N[3*a]*ww+g->N[3*b]*wu+g->N[3*c]*wv, g->N[3*a+1]*ww+g->N[3*b+1]*wu+g->N[3*c+1]*wv, g->N[3*a+2]*ww+g->N[3*b+2]*wu+g->N[3*c+2]*wv));
  float3 gn = norm3(cross3(B-A, C-A)); float3 po = mk3(g->P0[3*a]*ww+g->P0[3*b]*wu+g->P0[3*c]*wv, g->P0[3*a+1]*ww+g->P0[3*b+1]*wu+g->P0[3*c+1]*wv, g->P0[3*a+2]*ww+g->P0[3*b+2]*wu+g->P0[3*c+2]*wv);
  int mi = g->mid[gp]; Mat m = g->mats[mi]; float3 col = mk3(m.col[0],m.col[1],m.col[2]); float rough = m.rough, metal = m.metal;
  if (g->UV != NULL && any(m.pad[0] > 0)) { cif (m.pad[0] > 0) {   // image textures: footprint from the triangle's own texel density
    float u0 = g->UV[2*a], v0 = g->UV[2*a+1], du1 = g->UV[2*b]-u0, dv1 = g->UV[2*b+1]-v0, du2 = g->UV[2*c]-u0, dv2 = g->UV[2*c+1]-v0; float tu = u0+du1*wu+du2*wv, tv = v0+dv1*wu+dv2*wv; tu -= floor(tu); tv -= floor(tv);
    float den = sqrt(abs(du1*dv2-du2*dv1)/max(sqrt(dot3(cross3(B-A,C-A),cross3(B-A,C-A))), 1e-9f)); int ti = m.pad[0];
    foreach_unique (k in ti) { const uniform Tex * uniform T = g->texs[k-1]; RGBA q = tex_tri(T, tu, tv, pix*h.t*den*T->w); col = mk3(q.r*m.col[0], q.g*m.col[1], q.b*m.col[2]); }
  } }
  if (any(m.kind == 5)) { cif (m.kind == 5) {   // orbiter skin: white blankets above, black tiles where the rest-pose normal points to the belly (-y), with a fine tile grid
    float3 rn = norm3(cross3(mk3(g->P0[3*b]-g->P0[3*a],g->P0[3*b+1]-g->P0[3*a+1],g->P0[3*b+2]-g->P0[3*a+2]), mk3(g->P0[3*c]-g->P0[3*a],g->P0[3*c+1]-g->P0[3*a+1],g->P0[3*c+2]-g->P0[3*a+2]))); float w5 = sstep(0.35f, 0.55f, m.p0*rn.y); col = col*(1-w5) + mk3(m.col2[0],m.col2[1],m.col2[2])*w5;
  } }
  // procedural detail in rest-pose coordinates, faded out below pixel size
  float dist = h.t; float det = sat(1.5f - pix*dist*m.freq*1.2f);
  if (any(m.bump > 0)) {
    float f = m.freq; float3 q = po*f; float e = 0.02f; float amp = m.bump*det;
    cif (m.bump > 0) {
      // crumpled foil: every facet is a flat plate with its own tilt, at two sizes, plus a soft billow
      float3 tl = {0,0,0}; float cre = 1;
      for (uniform int oc = 0; oc < 2; oc++) {
        uniform float fs = oc == 0 ? 1.f : 2.9f; float3 r = q*fs + noise3(q.x*fs*1.7f, q.y*fs*1.7f, q.z*fs*1.7f)*0.35f; float3 fl0 = mk3(floor(r.x),floor(r.y),floor(r.z)), ff = r - fl0; float d1 = 9, d2 = 9; float3 bt = {0,0,0};
        for (uniform int cz = -1; cz <= 1; cz++) for (uniform int cy = -1; cy <= 1; cy++) for (uniform int cx = -1; cx <= 1; cx++) {
          unsigned int hh = hash3((int)fl0.x+cx, (int)fl0.y+cy, (int)fl0.z+cz + oc*131); float3 o = mk3((float)cx + ((hh & 255)/255.f), (float)cy + (((hh>>8) & 255)/255.f), (float)cz + (((hh>>16) & 255)/255.f)) - ff; float dd = dot3(o,o);
          unsigned int h2 = hh*2654435761u; float3 tt = mk3((h2 & 255)/127.5f-1.f, ((h2>>8) & 255)/127.5f-1.f, ((h2>>16) & 255)/127.5f-1.f);
          bool nr = dd < d1; d2 = select(nr, d1, min(d2,dd)); d1 = select(nr, dd, d1); bt = sel3(nr, tt, bt);
        }
        float ed = sqrt(d2) - sqrt(d1); tl = tl + bt*(oc == 0 ? 0.55f : 0.30f); cre = min(cre, sstep(0.f, 0.07f + pix*dist*f*fs*1.5f, ed)*0.10f + 0.90f);
      }
      float n0 = noise3(q.x*.5f,q.y*.5f,q.z*.5f); float3 bil = mk3(noise3(q.x*.5f+e,q.y*.5f,q.z*.5f)-n0, noise3(q.x*.5f,q.y*.5f+e,q.z*.5f)-n0, noise3(q.x*.5f,q.y*.5f,q.z*.5f+e)-n0)*(0.35f/e);
      float3 gr = (tl + bil)*(amp*4.f); n = norm3(n - (gr - n*dot3(gr,n))); float r0 = cre;
      if (any(m.kind == 1)) { float ao = 1 - (1-r0)*det; col = col*select(m.kind == 1, ao, 1.f); }
    }
  }
  cif (m.kind == 3) { // solar cells: p0 = cell pitch, col2 = grid colour
    float px = select(abs(gn.x) > 0.7f, po.y, po.x), py = select(abs(gn.z) > 0.7f, po.y, po.z); float gx = px/m.p0, gy = py/(m.p0*0.55f); gx = abs(gx - floor(gx) - 0.5f); gy = abs(gy - floor(gy) - 0.5f);
    float w = 0.035f; float aa = pix*dist/m.p0; float ln = max(sstep(0.5f-w-aa, 0.5f-w+aa, gx), sstep(0.5f-w*1.8f-aa*1.8f, 0.5f-w*1.8f+aa*1.8f, gy)); ln *= sat(1.6f - aa*3.f) ; col = col + (mk3(m.col2[0],m.col2[1],m.col2[2]) - col)*ln*0.75f; rough = rough + 0.25f*ln;
    unsigned int hh = hash3((int)floor(px/m.p0), (int)floor(py/(m.p0*0.55f)), 7); col = col*(0.86f + 0.28f*((hh & 255)/255.f));
  }
  cif (m.kind == 4) { // panelled hull: faint seams and tone variation, p0 = panel size
    float gx = po.x/m.p0, gy = po.y/m.p0, gz = po.z/m.p0; unsigned int hh = hash3((int)floor(gx),(int)floor(gy),(int)floor(gz)); col = col*(0.90f + 0.16f*((hh&255)/255.f));
  }
  if (any(m.kind == 6)) { cif (m.kind == 6) { // coursed limestone: rows of cut blocks with worn joints, each stone its own tone and tilt
    bool top = abs(gn.z) > 0.7f; float rr = sqrt(po.x*po.x+po.y*po.y); bool cyl = po.z > 8.0f && rr < 6.5f; UV2 uv; uv.a = select(top, po.x, select(cyl, satan2(po.y,po.x)*5.5f, po.x*(-gn.y) + po.y*gn.x)); uv.b = select(top, po.y, po.z);
    float hh = select(top, m.p0*2.0f, m.p0); float rw = floor(uv.b/hh); float fv = uv.b/hh - rw; unsigned int h1 = hash3((int)rw, 17, (int)select(top,1.f,0.f)); float len = hh*(1.55f + 0.9f*((h1&255)/255.f)); float uu = uv.a/len + ((h1>>8)&255)/255.f; float cl = floor(uu); float fu = uu - cl; unsigned int h2 = hash3((int)cl, (int)rw, 91);
    float du = min(fu, 1-fu)*len, dv = min(fv, 1-fv)*hh; float wob = 0.012f*noise3(uv.a*7.f, uv.b*7.f, 2.f); float aa = pix*h.t; float jd = min(du,dv) + wob; float jn = 1 - sstep(0.004f, 0.034f + aa*0.8f, jd); jn *= sat(1.5f - aa/0.10f);
    float tone = 0.80f + 0.40f*((h2&255)/255.f); float wear = fbm(uv.a*0.9f, uv.b*0.9f, 5.f, 4), streak = fbm(uv.a*1.6f, uv.b*0.16f, 9.f, 3); float g2 = sat(1.4f - aa/0.05f)*noise3(uv.a*21.f, uv.b*21.f, 3.f);
    float k = tone*(1 + 0.42f*wear + 0.30f*streak + 0.12f*g2)*(1 - 0.72f*jn); col = mk3(col.x*k*(1+0.05f*((h2>>8&255)/127.5f-1)), col.y*k, col.z*k*(1-0.07f*((h2>>8&255)/127.5f-1))); float lich = sstep(0.18f, 0.42f, fbm(uv.a*0.35f+4.f, uv.b*0.5f, 1.f, 4)); col = col*(1 - 0.45f*lich);
    float tx = ((h2>>16&255)/127.5f-1)*0.13f, tz = ((h2>>24&255)/127.5f-1)*0.13f; float be = sat(1.5f - aa/0.10f)*0.55f*(1 - sstep(0.f, 0.075f, min(du,dv))); float sx = select(fu < 0.5f, -1.f, 1.f), sz = select(fv < 0.5f, -1.f, 1.f); bool uc = du < dv; float3 tu = sel3(top, mk3(1,0,0), norm3(mk3(-gn.y, gn.x, 0.0001f))), tv = sel3(top, mk3(0,1,0), mk3(0,0,1));
    n = norm3(n + tu*(tx + select(uc, sx*be, 0.f) + 0.10f*g2) + tv*(tz + select(uc, 0.f, sz*be)));
  } }
  // to world
  int xi = 12*h.inst; float3 X = mk3(g->xf[xi],g->xf[xi+4],g->xf[xi+8]), Y = mk3(g->xf[xi+1],g->xf[xi+5],g->xf[xi+9]), Z = mk3(g->xf[xi+2],g->xf[xi+6],g->xf[xi+10]);
  n = norm3(X*n.x+Y*n.y+Z*n.z); gn = norm3(X*gn.x+Y*gn.y+Z*gn.z); 
  float fl = select(dot3(gn,D) > 0, -1.f, 1.f); gn = gn*fl; n = sel3(dot3(n,gn) < 0, n*-1.f, n);
  float nd = dot3(n,D); n = sel3(nd > -0.02f, norm3(n - D*(nd+0.03f)), n);
  s.P = O + D*h.t; s.N = n; s.Ng = gn; s.col = col; s.rough = rough; s.metal = metal; s.F0 = mix3(mk3(0.045f,0.045f,0.045f), col, metal); s.em = col*m.emis;
}
inline void basis(float3 n, float3 &t, float3 &b) { float s = select(n.z >= 0, 1.f, -1.f); float a = -1.f/(s+n.z); float c = n.x*n.y*a; t = mk3(1+s*n.x*n.x*a, s*c, -s*n.x); b = mk3(c, s+n.y*n.y*a, -n.y); }

inline float3 sunlit(const uniform World * uniform w, const Surf &s, float3 V, float vis) {
  float3 S = mk3(w->sun[0],w->sun[1],w->sun[2]); float nl = max(dot3(s.N,S),0.f); float3 H = norm3(S+V); float nh = max(dot3(s.N,H),0.f), nv = max(dot3(s.N,V),0.02f), vh = max(dot3(V,H),0.f);
  float a = max(s.rough*s.rough, 0.004f); float a2 = a*a; float d = nh*nh*(a2-1)+1; float D_ = a2/(PI*d*d); float k = a*0.5f; float Gv = 1.f/((nl*(1-k)+k)*(nv*(1-k)+k)*4.f);
  float fr = pow(1-vh,5.f); float3 F = s.F0 + (mk3(1,1,1)-s.F0)*fr; float3 dif = s.col*((1-s.metal)/PI);
  float3 o = (dif + F*(min(D_*Gv, 400.f)))*(nl*w->sunI*vis); return mk3(o.x*w->sunc[0],o.y*w->sunc[1],o.z*w->sunc[2]);
}
static noinline float3 shade2(uniform RTCScene sc, const uniform Geo * uniform g, const uniform World * uniform w, const uniform Tex * uniform sky, const uniform Tex * uniform earth, const Hit &h, float3 O, float3 D, float pix) {
  // cheap shading for surfaces seen in reflections or lighting other surfaces
  Surf s; surface(g,h,O,D,pix,s); float r0_ = s.rough; s.rough = max(s.rough, 0.55f); float3 S = mk3(w->sun[0],w->sun[1],w->sun[2]); float vis = 0; cif (dot3(s.Ng,S) > 0) vis = select(occluded(sc, s.P + s.Ng*2e-3f, S, 1e-3f, 1e4f), 0.f, 1.f);
  float3 o = sunlit(w,s,D*-1.f,vis); float3 e = env(w,sky,earth,s.N,1.2f); float3 R = D - s.N*(2*dot3(D,s.N)); float3 er = env(w,sky,earth,R,max(r0_,0.15f)*1.2f);
  float3 dif = s.col*(1-s.metal); return o + mk3(dif.x*e.x,dif.y*e.y,dif.z*e.z)*0.6f + mk3(s.F0.x*er.x,s.F0.y*er.y,s.F0.z*er.z)*0.6f + s.em;
}

// indirect light is compressed softly: removes sparkle without darkening the scene
inline float3 tame(float3 L, uniform float k) { float m = max(L.x,max(L.y,L.z)); return L*(1.f/(1.f + m*k)); }
// Which 16x16 tiles contain geometry?
export uniform int mesh_probe(const uniform Cam * uniform c, uniform RTCScene sc, uniform int x0, uniform int y0, uniform int x1, uniform int y1, uniform int step) {
  uniform int hitc = 0; const uniform float org[3] = {0,0,0};
  for (uniform int y = y0; y < y1; y += step) { 
    foreach (i = 0 ... (x1-x0+step-1)/step) { float3 d; float m; cam_ray(c, x0+i*step+0.5f, y+0.5f, d, m); cif (m > 0) { if (occluded(sc, mk3(0,0,0), d, 1e-3f, 1e6f)) hitc += 1; } }
    if (hitc > 0) return 1; }
  return 0;
}
task void dummy_task() {}
export void mesh_tile(const uniform Cam * uniform c, uniform RTCScene sc, const uniform Geo * uniform g, const uniform World * uniform w, const uniform Tex * uniform sky, const uniform Tex * uniform earth,
                      uniform float R[], uniform float G[], uniform float B[], uniform int x0, uniform int y0, uniform int x1, uniform int y1, uniform float expo) {
  foreach (y = y0 ... y1, x = x0 ... x1) {   // adaptive: every pixel gets smin samples; edges and uneven pixels go on up to spp
    float cov = 0; float3 sum = {0,0,0}; float cnt = 0, lo = 1e9f, hi = -1e9f; bool more = true; unsigned int sd = ((unsigned int)x*73856093u) ^ ((unsigned int)y*19349663u) ^ ((unsigned int)w->frame*83492791u) | 1; xs(sd); xs(sd); xs(sd);
    float c1 = rnd(sd), c2 = rnd(sd), c3 = rnd(sd), c4 = rnd(sd), c5 = rnd(sd), c6 = rnd(sd); float mm = 1;
    float pix = cam_pix(c, x+0.5f, y+0.5f);
    for (uniform int i = 0; i < w->spp; i++) { if (i >= w->smin) { more = more && ((cov > 0 && cov < cnt) || (hi - lo) > 0.035f + 0.14f*(hi + lo)); if (!any(more)) break; } cif (more) { cnt += 1.f; float lm = 0;
      // R2 low-discrepancy sequence, decorrelated per pixel
      uniform float ii = i + 0.5f; float ax = c1 + ii*0.7548777f, ay = c2 + ii*0.5698403f; ax -= floor(ax); ay -= floor(ay);
      float3 d; float m; cam_ray(c, x+ax, y+ay, d, m); mm = m; Hit h; h.ok = false;
      cif (m > 0) {
        trace(sc, mk3(0,0,0), d, 1e-3f, 1e6f, h);
        cif (h.ok) {
          cov += 1.f; Surf s; surface(g,h,mk3(0,0,0),d,pix,s); float3 V = d*-1.f; float3 Po = s.P + s.Ng*max(1e-3f, h.t*2e-5f);
          float3 S = mk3(w->sun[0],w->sun[1],w->sun[2]); float3 T0,B0; basis(S,T0,B0); float b1 = c3 + ii*0.8191725f, b2 = c4 + ii*0.6710436f; b1 -= floor(b1); b2 -= floor(b2);
          float vis = 0; cif (w->sunI > 0 && dot3(s.Ng,S) > 0 && dot3(s.N,S) > 0) { float rr = w->sunr*sqrt(b1); float ss,cc; sincos(TWOPI*b2,&ss,&cc); vis = select(occluded(sc,Po,norm3(S+T0*(rr*cc)+B0*(rr*ss)),1e-3f,1e4f),0.f,1.f); }
          float3 o = sunlit(w,s,V,vis) + s.em;
          for (uniform int q = 0; q < w->nlamp; q++) { // fires: inverse-square light with a soft shadow
            float3 L = mk3(w->lamps[q].pos[0],w->lamps[q].pos[1],w->lamps[q].pos[2]) + (T0*(b1-0.5f)+B0*(b2-0.5f))*(2*w->lamps[q].rad) - Po; float d2 = dot3(L,L); float dl = sqrt(d2); L = L*(1.f/dl); float nl = dot3(s.N,L);
            cif (nl > 0 && dot3(s.Ng,L) > 0) { float v2 = select(occluded(sc,Po,L,1e-3f,dl*0.98f),0.f,1.f); float kk = nl*v2/(PI*(d2 + w->lamps[q].rad*w->lamps[q].rad)); o = o + mk3(s.col.x*w->lamps[q].col[0]*kk, s.col.y*w->lamps[q].col[1]*kk, s.col.z*w->lamps[q].col[2]*kk); } }
          float u1 = c5 + ii*0.5497005f, u2 = c6 + ii*0.8812715f; u1 -= floor(u1); u2 -= floor(u2);
          if (w->bounces == 0) { // cheap light: sky seen along the normal and the mirror direction, no extra rays
            float3 L1 = env(w,sky,earth,s.N,1.2f); float3 rd0 = d - s.N*(2*dot3(d,s.N)); float3 L2 = env(w,sky,earth,rd0,max(s.rough,0.15f)); float3 kd = s.col*(1-s.metal); o = o + mk3(kd.x*L1.x+s.F0.x*L2.x, kd.y*L1.y+s.F0.y*L2.y, kd.z*L1.z+s.F0.z*L2.z);
          } else {
          // diffuse bounce
          if (any(s.metal >= 0.55f)) { cif (s.metal >= 0.55f && s.metal < 0.995f) { float3 L = env(w,sky,earth,s.N,1.2f); float kk = (1-s.metal)*0.7f; o = o + mk3(s.col.x*L.x*kk, s.col.y*L.y*kk, s.col.z*L.z*kk); } }   // metals: the small diffuse part needs no ray
          cif (s.metal < 0.55f) {
            float3 T1,B1; basis(s.N,T1,B1); float r = sqrt(u1); float ss,cc; sincos(TWOPI*u2,&ss,&cc); float3 wd = norm3(T1*(r*cc)+B1*(r*ss)+s.N*sqrt(max(1-u1,0.f))); Hit h2; trace(sc,Po,wd,1e-3f,1e4f,h2); float3 L;
            cif (h2.ok) L = shade2(sc,g,w,sky,earth,h2,Po,wd,0.02f); else L = env(w,sky,earth,wd,0.5f);
            L = tame(L, 0.30f); float3 k = s.col*(1-s.metal); o = o + mk3(k.x*L.x,k.y*L.y,k.z*L.z);
          }
          // specular bounce (GGX half-vector sample)
          { float a = max(s.rough*s.rough,0.0004f); float q = sqrt((1-u2)/(1+(a*a-1)*u2)); q = min(q,1.f); float sq = sqrt(max(1-q*q,0.f)); float ss,cc; sincos(TWOPI*u1,&ss,&cc); float3 T1,B1; basis(s.N,T1,B1); float3 H = norm3(T1*(sq*cc)+B1*(sq*ss)+s.N*q);
            float3 rd = d - H*(2*dot3(d,H)); float nr = dot3(rd,s.Ng); rd = sel3(nr < 0.01f, norm3(rd + s.Ng*(0.02f-nr)), rd); float fr = pow(1-sat(dot3(V,H)),5.f)*(1-0.7f*s.rough); float3 F = s.F0 + (mk3(1,1,1)-s.F0)*fr;
            Hit h2; trace(sc,Po,rd,1e-3f,1e4f,h2); float3 L; cif (h2.ok) L = shade2(sc,g,w,sky,earth,h2,Po,rd,pix+s.rough*0.2f); else L = env(w,sky,earth,rd,a*0.6f);
            L = tame(L, 0.16f); o = o + mk3(F.x*L.x,F.y*L.y,F.z*L.z); }
          }
          o = mk3(min(o.x,16.f),min(o.y,16.f),min(o.z,16.f)); sum = sum + o; lm = (0.3f*o.x + 0.6f*o.y + 0.1f*o.z); lm = lm/(1.f + 0.35f*lm);
        }
      }
      lo = min(lo, lm); hi = max(hi, lm); }
    }
    { float ic = 1.f/max(cnt, 1.f); cov *= ic; sum = sum*ic; }
    cif (cov > 0) { int o = y*c->W + x; 
      #pragma ignore warning(perf)
      R[o] = (R[o]*(1-cov) + sum.x*expo)*mm;
      #pragma ignore warning(perf)
      G[o] = (G[o]*(1-cov) + sum.y*expo)*mm;
      #pragma ignore warning(perf)
      B[o] = (B[o]*(1-cov) + sum.z*expo)*mm; }
  }
}
