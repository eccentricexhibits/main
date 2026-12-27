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
// 'bundle' tells Embree that neighbouring rays run side by side (camera, Sun and mirror rays), which it traces much faster
inline void trace(uniform RTCScene sc, float3 O, float3 D, float tn, float tf, Hit &h, uniform bool bundle) {
  uniform RTCIntersectArguments ia; rtcInitIntersectArguments(&ia); ia.flags = bundle ? RTC_RAY_QUERY_FLAG_COHERENT : RTC_RAY_QUERY_FLAG_INCOHERENT;
  varying RTCRayHit r; r.ray.org_x=O.x; r.ray.org_y=O.y; r.ray.org_z=O.z; r.ray.dir_x=D.x; r.ray.dir_y=D.y; r.ray.dir_z=D.z; r.ray.tnear=tn; r.ray.tfar=tf; r.ray.time=0; r.ray.mask=-1; r.ray.flags=0; r.ray.id=0;
  r.hit.geomID=RTC_INVALID_GEOMETRY_ID; r.hit.instID[0]=RTC_INVALID_GEOMETRY_ID; rtcIntersectV(sc, &r, &ia);
  h.ok = r.hit.geomID != RTC_INVALID_GEOMETRY_ID; h.t = r.ray.tfar; h.gp = r.hit.primID; h.inst = r.hit.instID[0]; h.u = r.hit.u; h.v = r.hit.v;
}
inline bool occluded(uniform RTCScene sc, float3 O, float3 D, float tn, float tf) {
  uniform RTCOccludedArguments oa; rtcInitOccludedArguments(&oa); oa.flags = RTC_RAY_QUERY_FLAG_COHERENT;
  varying RTCRay r; r.org_x=O.x; r.org_y=O.y; r.org_z=O.z; r.dir_x=D.x; r.dir_y=D.y; r.dir_z=D.z; r.tnear=tn; r.tfar=tf; r.time=0; r.mask=-1; r.flags=0; r.id=0; rtcOccludedV(sc, &r, &oa); return r.tfar < 0;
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
      float nl = dot3(N,S); float k = max(nl,0.f)*w->sunI/PI; float rim = spow(1 - max(-dot3(N,d),0.f), 4.f);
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

struct float2_ { float x, y; };
inline unsigned int selu(bool c, unsigned int a, unsigned int b) { return (unsigned int)select(c, (int)a, (int)b); }
inline float gauss(float x) { return sexp(-x*x); }
inline float sqr7(float x) { return x*x; }
inline float seam(float d, float w, float fw) { float s = w + fw*0.7f; return gauss(d/s)*min(1.f, 1.3f*w/s); }   // a dark joint w wide, averaged over the pixel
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
  // procedural detail in rest-pose coordinates, faded out below pixel size
  float dist = h.t; float det = sat(1.5f - pix*dist*m.freq*1.2f);
  if (any(m.bump > 0)) {
    float f = m.freq; float3 q = po*f; float e = 0.02f; float amp = m.bump*det;
    cif (m.bump > 0) {
      // crumpled foil: every facet is a flat plate with its own tilt, at two sizes, plus a soft billow
      float3 tl = {0,0,0}; float cre = 1;
      for (uniform int oc = 0; oc < 2; oc++) {
        uniform float fs = oc == 0 ? 1.f : 2.9f; float3 r = q*fs + noise3(q.x*fs*1.7f, q.y*fs*1.7f, q.z*fs*1.7f)*0.35f; float3 fl0 = mk3(floor(r.x),floor(r.y),floor(r.z)), ff = r - fl0; float d1 = 9, d2 = 9, ws = 1e-6f; float3 bt = {0,0,0};
        for (uniform int cz = -1; cz <= 1; cz++) for (uniform int cy = -1; cy <= 1; cy++) for (uniform int cx = -1; cx <= 1; cx++) {
          unsigned int hh = hash3((int)fl0.x+cx, (int)fl0.y+cy, (int)fl0.z+cz + oc*131); float3 o = mk3((float)cx + ((hh & 255)/255.f), (float)cy + (((hh>>8) & 255)/255.f), (float)cz + (((hh>>16) & 255)/255.f)) - ff; float dd = dot3(o,o);
          unsigned int h2 = hh*2654435761u; float3 tt = mk3((h2 & 255)/127.5f-1.f, ((h2>>8) & 255)/127.5f-1.f, ((h2>>16) & 255)/127.5f-1.f);
          bool nr = dd < d1; d2 = select(nr, d1, min(d2,dd)); d1 = select(nr, dd, d1); float wt = sexp(-26.f*dd); bt = bt + tt*wt; ws += wt;
        }
        float ed = sqrt(d2) - sqrt(d1); tl = tl + bt*((oc == 0 ? 0.58f : 0.26f)/ws); cre = min(cre, sstep(0.f, 0.10f + pix*dist*f*fs*1.5f, ed)*0.035f + 0.965f);
      }
      float n0 = noise3(q.x*.5f,q.y*.5f,q.z*.5f); float3 bil = mk3(noise3(q.x*.5f+e,q.y*.5f,q.z*.5f)-n0, noise3(q.x*.5f,q.y*.5f+e,q.z*.5f)-n0, noise3(q.x*.5f,q.y*.5f,q.z*.5f+e)-n0)*(0.35f/e);
      float wd = sat(1.6f - pix*dist*f*7.f); if (any(wd > 0)) {                                    // fine wrinkles, only close up: narrow ridges running every which way
        float3 w1 = q*2.6f + tl*0.9f; float e2 = 0.05f; float a0 = noise3(w1.x,w1.y,w1.z), ax_ = noise3(w1.x+e2,w1.y,w1.z), ay_ = noise3(w1.x,w1.y+e2,w1.z), az_ = noise3(w1.x,w1.y,w1.z+e2); float rg = 1.f/(1.f + sqr7(a0*9.f)); float sg = select(a0 > 0, -1.f, 1.f)*rg;
        tl = tl + mk3(ax_-a0, ay_-a0, az_-a0)*(sg*wd*0.42f/e2*0.35f); }
      float3 gr = (tl + bil)*(amp*4.f); n = norm3(n - (gr - n*dot3(gr,n))); float r0 = cre;
      if (any(m.kind == 1)) { float ao = 1 - (1-r0)*det; col = col*select(m.kind == 1, ao, 1.f); }
    }
  }
  cif (m.kind == 3) { // solar cells: p0 = cell pitch, col2 = grid colour
    float px = select(abs(gn.x) > 0.7f, po.y, po.x), py = select(abs(gn.z) > 0.7f, po.y, po.z); 
    // grid lines averaged exactly over the pixel's footprint on the tilted panel, so they never shimmer
    int xj = 12*h.inst; float3 Do = mk3(g->xf[xj]*D.x+g->xf[xj+4]*D.y+g->xf[xj+8]*D.z, g->xf[xj+1]*D.x+g->xf[xj+5]*D.y+g->xf[xj+9]*D.z, g->xf[xj+2]*D.x+g->xf[xj+6]*D.y+g->xf[xj+10]*D.z); float cg = max(abs(dot3(gn,Do)), 0.06f); float3 Tg = (Do - gn*dot3(gn,Do))*(1.f/cg);
    float tx = select(abs(gn.x) > 0.7f, Tg.y, Tg.x), ty = select(abs(gn.z) > 0.7f, Tg.y, Tg.z); float ax = 1.35f*pix*dist/m.p0*sqrt(1+tx*tx), ay = 1.35f*pix*dist/(m.p0*0.55f)*sqrt(1+ty*ty);
    #define LINES(x,a,w) ((floor((x)+(w)+0.5f*(a))*2*(w) + min((x)+(w)+0.5f*(a)-floor((x)+(w)+0.5f*(a)), 2*(w)) - floor((x)+(w)-0.5f*(a))*2*(w) - min((x)+(w)-0.5f*(a)-floor((x)+(w)-0.5f*(a)), 2*(w)))/(a))
    float cx = sat(LINES(px/m.p0, ax, 0.050f)), cy = sat(LINES(py/(m.p0*0.55f), ay, 0.085f)); float ln = 1 - (1-cx)*(1-cy); col = col + (mk3(m.col2[0],m.col2[1],m.col2[2]) - col)*ln*0.75f; rough = rough + 0.25f*ln;
    unsigned int hh = hash3((int)floor(px/m.p0), (int)floor(py/(m.p0*0.55f)), 7); col = col*(0.86f + 0.28f*((hh & 255)/255.f));
  }
  cif (m.kind == 4) { // panelled hull: faint seams and tone variation, p0 = panel size
    float gx = po.x/m.p0, gy = po.y/m.p0, gz = po.z/m.p0; unsigned int hh = hash3((int)floor(gx),(int)floor(gy),(int)floor(gz)); col = col*(0.90f + 0.16f*((hh&255)/255.f));
  }
  if (any(m.kind == 7)) { cif (m.kind == 7) { // Shuttle skins in rest-pose metres. p0: 1 = quilted thermal blankets, 2 = foam of the external tank, 3 = painted booster casing; pad[1]: 1 = nose along +x and back along +z, 2 = nose along -z and back along +y
    int x7 = 12*h.inst; float3 X7 = mk3(g->xf[x7],g->xf[x7+4],g->xf[x7+8]); float fw = pix*h.t/sqrt(dot3(X7,X7)); bool ax = m.pad[1] == 1;
    float3 D7 = mk3(g->xf[x7]*D.x+g->xf[x7+4]*D.y+g->xf[x7+8]*D.z, g->xf[x7+1]*D.x+g->xf[x7+5]*D.y+g->xf[x7+9]*D.z, g->xf[x7+2]*D.x+g->xf[x7+6]*D.y+g->xf[x7+10]*D.z); float3 g7 = gn*select(dot3(gn,D7) > 0, -1.f, 1.f); n = sel3(dot3(n,g7) < 0, n*-1.f, n);   // outward is towards the viewer: mirrored parts of the model are inside out
    float3 q = sel3(ax, mk3(po.x, po.y, po.z), mk3(po.z, po.x, po.y)), g0 = sel3(ax, g7, mk3(g7.z, g7.x, g7.y)); float3 dn = {0,0,0}; float k = 1;   // q: along, across, up
    cif (m.p0 == 1) {
      float ln = 0;
      if (any(m.pad[1] == 2)) { cif (m.pad[1] == 2) {   // the launch model has no paint of its own: black tiles underneath, grey carbon leading edges, payload-bay doors, elevons
        float w7 = sstep(0.30f, 0.50f, -g0.z), ay = abs(q.y); col = col*(1-w7) + mk3(m.col2[0],m.col2[1],m.col2[2])*w7; bool wing = ay > 3.1f && q.z < 1.2f;
        float le = select(ay < 5.1f, 6.f + (ay-3.1f)*6.f, select(ay < 5.8f, 18.f + (ay-5.1f)*1.86f, select(ay < 10.2f, 19.3f + (ay-5.8f)*0.932f, select(ay < 12.3f, 23.4f + (ay-10.2f)*1.25f, 26.03f + (ay-12.3f)*2.4f))));
        float rc = select(wing, sstep(5.3f, 5.6f, ay)*(1 - sstep(0.34f, 0.39f + fw, q.x-le))*(1-w7), 0.f); col = col*(1-rc) + mk3(0.17f,0.17f,0.18f)*rc;
        bool bay = ay < 3.1f && q.z > 2.0f && q.x > 6.8f && q.x < 25.3f; float t = (q.x-6.9f)/4.575f; ln = select(bay, max(seam(q.y, 0.022f, fw), max(seam((t-round(t))*4.575f, 0.018f, fw), seam(q.z-2.35f, 0.022f, fw))), 0.f);
        ln = select(wing && ay > 4.35f && ay < 12.4f && w7 < 0.5f, max(seam(q.x-27.9f, 0.035f, fw), select(q.x > 27.9f, seam(ay-8.6f, 0.03f, fw), 0.f)), ln);
      } }
      float lum = 0.3f*col.x + 0.6f*col.y + 0.1f*col.z, on = sstep(0.12f, 0.45f, lum); float zc = select(ax, 0.2f, 2.2f), wr = select(ax, 3.7f, 3.15f), tz = select(ax, 3.75f, 4.75f); bool top = abs(q.y) > wr && q.z < zc + 0.6f, fin = !top && q.z > tz; float v = select(top, q.y, select(fin, q.z, atan2(q.z-zc, q.y)*2.7f)), sv = 0.8f/m.freq, su = 1.25f/m.freq; float rw = floor(v/sv); unsigned int h1 = hash3((int)rw, (int)select(top,3.f,select(fin,8.f,5.f)), 23); float uu = q.x/su + ((h1>>7)&255)/255.f, cl = floor(uu); unsigned int h2 = hash3((int)cl, (int)rw, (int)select(top,31.f,select(fin,57.f,43.f)));
      float fu = uu-cl, fv = v/sv-rw; float du = min(fu,1-fu)*su, dv = min(fv,1-fv)*sv, de = min(du,dv); float sm = (1 - sstep(0.003f, 0.009f + fw*0.9f, de))*sat(1.6f - fw/0.030f);
      float soil = fbm(q.x*0.35f, v*1.1f, 3.f, 4), fine = fbm(q.x*2.3f, v*5.f, 7.f, 3); k = 1 + on*((((h2&255)/127.5f-1)*0.022f + 0.12f*soil + 0.05f*fine*sat(1.6f-fw/0.03f)) - 0.17f*sm); k *= 1 - 0.55f*ln;
      float pl = on*sat(1.5f - fw/0.03f)*0.085f*(1 - sstep(0.f, 0.07f, de)); bool uc = du < dv; float qa = on*sat(1.7f - fw/0.0055f)*0.085f, tu = select(uc, select(fu<0.5f,-1.f,1.f)*pl, 0.f) + qa*sin(q.x*247.f), tv = select(uc, 0.f, select(fv<0.5f,-1.f,1.f)*pl) + qa*sin(v*247.f) + on*0.04f*fine*sat(1.6f-fw/0.03f);   // pillows between the seams, and one-inch stitching close up
      float3 dv3 = sel3(top, mk3(0,1,0), sel3(fin, mk3(0,0,1), norm3(mk3(0.f, -(q.z-zc), q.y+1e-4f)))); dn = mk3(tu,0,0) + dv3*tv; 
    }
    cif (m.p0 == 2) { // col2 = centre line (across, up) of the tank; freq > 0. The ribbed band is the intertank
      float ya = q.y - m.col2[0], za = q.z - m.col2[1]; float th = atan2(za, ya), r = sqrt(ya*ya+za*za); float band = sstep(-2.75f, -2.65f, q.x)*(1 - sstep(4.65f, 4.75f, q.x))*sstep(3.4f, 3.7f, r);
      float big = fbm(q.x*0.16f, th*1.6f, 1.f, 4), strk = fbm(q.x*0.10f, th*9.f, 5.f, 4), grit = fbm(q.x*3.1f, th*r*3.1f, 9.f, 3)*sat(1.6f - fw/0.12f); float ring = gauss(((q.x+2.70f)/(0.05f+fw)))*min(1.f,0.05f/(0.05f+fw)*1.4f) + gauss(((q.x-4.70f)/(0.05f+fw)))*min(1.f,0.05f/(0.05f+fw)*1.4f);
      k = 1 + 0.20f*big + 0.16f*strk + 0.12f*grit - 0.35f*ring - 0.05f*band; float rb = band*sat(1.6f - fw/0.10f); float3 tg = mk3(0.f, -sin(th), cos(th)); dn = tg*(0.55f*rb*cos(th*108.f)) + mk3(0.06f*grit, 0.f, 0.f); k *= 1 + 0.10f*rb*sin(th*108.f);
    }
    cif (m.p0 == 3) { // field joints every col2[1] metres from col2[0]
      float t = (q.x - m.col2[0])/m.col2[1]; float d0 = abs(t - round(t))*m.col2[1], t2 = t + 0.5f, d1 = abs(t2 - round(t2))*m.col2[1]; bool on3 = t > -0.3f && t < 3.4f; float wd = 0.045f + fw*0.8f, gn_ = min(1.f, 0.07f/wd);
      float jn = select(on3, gauss((d0/wd))*gn_ + 0.35f*gauss((d1/wd))*gn_, 0.f); float strk = fbm(q.x*0.12f, q.y*1.7f, q.z*1.7f, 4), grit = fbm(q.x*1.9f, q.y*1.9f, q.z*1.9f, 3); k = (1 + 0.10f*strk + 0.05f*grit*sat(1.6f-fw/0.12f) - 0.42f*jn)*(1 - 0.55f*sstep(0.96f,0.99f,-g0.x));
    }
    col = col*max(k, 0.05f); float3 d3 = sel3(ax, dn, mk3(dn.y, dn.z, dn.x)); n = norm3(n + d3 - n*dot3(d3, n));
  } }
  if (any(m.kind == 6)) { cif (m.kind == 6) { // limestone masonry. p0: mean height of a course; freq: age, 0 = plastered and kept, 1 = a thousand years of weather; pad[1]: 1 = stairs, one course to a step, 2 = plaster floor without joints
    float age = m.freq, ag = 0.35f + 0.65f*age; bool floor_ = m.pad[1] == 2;
    bool top = abs(gn.z) > 0.7f, stair = m.pad[1] == 1; float aa = pix*h.t, rr = sqrt(po.x*po.x+po.y*po.y); bool cyl = po.z > 8.0f && rr < 6.5f; int tp = select(top, 1, 0);
    float a = select(top, po.x, select(cyl, satan2(po.y,po.x)*5.5f, po.x*(-gn.y) + po.y*gn.x)), b = select(top, po.y, po.z);
    a += ag*(0.055f*noise3(po.x*0.9f+3.f, po.y*0.9f, po.z*1.3f) + 0.022f*noise3(po.x*3.1f, po.y*3.1f+5.f, po.z*3.1f)); b += ag* select(stair && !top, 0.f, 0.045f*noise3(po.x*0.7f, po.y*0.7f+9.f, po.z*0.9f) + 0.016f*noise3(po.x*2.7f+1.f, po.y*2.7f, po.z*2.7f));   // nothing is quite straight
    // courses go in pairs that share their height unequally; blocks have unequal lengths; some are two small stones
    float hh = select(top, m.p0*1.9f, m.p0), R = floor(b/(2*hh)); unsigned int hr = hash3((int)R, 17, tp); float sp = select(stair && !top, 0.5f, 0.37f + 0.26f*((hr&255)/255.f)), f2 = b/(2*hh) - R; bool upr = f2 > sp; float row = 2*R + select(upr, 1.f, 0.f), h0 = select(upr, 1-sp, sp)*2*hh, bv = select(upr, f2-sp, f2)*2*hh;
    unsigned int h1 = hash3((int)row, 5, tp); float len = select(stair && !top, 40.f, max(h0*(1.30f + 0.85f*((h1&255)/255.f)), 0.36f)), uu = a/len + ((h1>>8)&255)/32.f, c0 = floor(uu);
    float ja = c0 + 0.44f*((hash3((int)c0, (int)row, 41+tp)&255)/255.f - 0.5f), jb = c0 + 1 + 0.44f*((hash3((int)c0+1, (int)row, 41+tp)&255)/255.f - 0.5f); float cl = c0 + select(uu < ja, -1.f, select(uu > jb, 1.f, 0.f));
    float jl = cl + 0.44f*((hash3((int)cl, (int)row, 41+tp)&255)/255.f - 0.5f), jr = cl + 1 + 0.44f*((hash3((int)cl+1, (int)row, 41+tp)&255)/255.f - 0.5f); float dl = (uu-jl)*len, dr = (jr-uu)*len; unsigned int h2 = hash3((int)cl, (int)row, 91+tp);
    bool two = (h2 & 0x70000) == 0 && !stair && h0 > 0.26f; bool uh = two && bv > h0*0.5f; h0 = select(two, h0*0.5f, h0); bv = select(uh, bv-h0, bv); h2 = selu(uh, h2*2654435761u + 77u, h2);
    float r1 = (h2&255)/255.f, r2 = ((h2>>8)&255)/255.f, r3 = ((h2>>16)&255)/255.f, r4 = ((h2>>24)&255)/255.f;
    float hx = 0.5f*(dl+dr), hy = 0.5f*h0, px = 0.5f*(dl-dr), py = bv-hy, er = 0.003f + 0.020f*r3*r3*age, rd = min(0.014f + (0.016f + 0.055f*r4)*age, 0.7f*min(hx,hy)); float qx = abs(px)-(hx-er-rd), qy = abs(py)-(hy-er-rd), mx = max(qx,0.f), my = max(qy,0.f), ml = sqrt(mx*mx+my*my); float sd = rd - (ml + min(max(qx,qy),0.f));   // metres inside the worn outline of the stone
    float n1 = noise3(po.x*7.f, po.y*7.f, po.z*7.f), n2 = noise3(po.x*19.f, po.y*19.f, po.z*19.f)*sat(1.5f-aa/0.04f); sd += ag*(0.013f*n1 + 0.007f*n2); sd = select((stair && !top) || floor_, 0.5f, sd);
    float gapw = 0.012f + aa*0.8f, jn = (1 - sstep(-0.004f, gapw, sd))*min(1.f, 0.030f/gapw + 0.25f)*sat(1.7f - aa/0.11f);
    float2_ gd; gd.x = select(ml > 1e-4f, mx/max(ml,1e-4f), select(qx > qy, 1.f, 0.f))*select(px < 0, -1.f, 1.f); gd.y = select(ml > 1e-4f, my/max(ml,1e-4f), select(qx > qy, 0.f, 1.f))*select(py < 0, -1.f, 1.f); float be = (1 - sstep(0.f, 0.065f + aa, sd))*sat(1.5f - aa/0.10f)*0.60f;
    // where the facing has fallen, the rubble core shows
    float plas = (1-age)*sstep(-0.16f, 0.10f, fbm(po.x*0.37f+31.f, po.y*0.37f, po.z*0.45f, 4) + 0.05f*n1); jn *= 1 - 0.80f*plas;      // thin lime plaster over most of the joints
    float core = select(stair || cyl || top || floor_ || age < 0.6f, 0.f, sstep(0.20f, 0.27f, fbm(po.x*0.21f+11.f, po.y*0.21f, po.z*0.34f, 4) + 0.05f*n1)); float ctone = 1, cgap = 0, ctx = 0, cty = 0;
    if (any(core > 0)) { float ca = a/0.21f, cb = b/0.17f, fa = floor(ca), fb = floor(cb), d1 = 9, d2 = 9; unsigned int id = 0; for (uniform int y = -1; y <= 1; y++) for (uniform int x = -1; x <= 1; x++) { unsigned int hc = hash3((int)fa+x, (int)fb+y, 63); float ox = fa+x+(hc&255)/255.f-ca, oy = fb+y+((hc>>8)&255)/255.f-cb, dd = ox*ox+oy*oy; bool nr = dd < d1; d2 = select(nr, d1, min(d2,dd)); d1 = select(nr, dd, d1); id = selu(nr, hc, id); ctx = select(nr, -ox, ctx); cty = select(nr, -oy, cty); }
      cgap = (1 - sstep(0.02f, 0.16f + aa*5.f, sqrt(d2)-sqrt(d1)))*sat(1.6f - aa/0.08f); ctone = 0.52f + 0.45f*(((id>>16)&255)/255.f); }
    float wear = fbm(po.x*0.55f, po.y*0.55f, po.z*0.7f+5.f, 4), streak = select(top, 0.f, fbm(a*1.9f, b*0.20f, 9.f, 4)), big = fbm(po.x*0.13f+2.f, po.y*0.13f, po.z*0.3f, 3);
    float tone = 0.70f + 0.52f*r1 + 0.16f*(r2-0.5f)*r1; tone = select(floor_, 0.96f, tone*(1 - 0.85f*plas) + 1.02f*0.85f*plas); float foot = select(top || cyl || stair, 0.f, age)*( 1 - sstep(0.f, 0.42f, po.z/1.2f - floor(po.z/1.2f)));   // dirt gathers at the foot of each terrace
    float k = (tone*(1-core) + ctone*core)*(1 + ag*(0.50f*wear + 0.42f*streak + 0.10f*n1 + 0.13f*n2) + 0.40f*big)*(1 - 0.70f*(jn*(1-core) + cgap*core))*(1 - 0.24f*foot);
    float lich = sstep(0.10f, 0.34f, fbm(po.x*0.42f+4.f, po.y*0.42f, po.z*0.55f+1.f, 5) + 0.06f*(r2-0.5f)), crust = sstep(0.16f, 0.30f, fbm(po.x*1.7f, po.y*1.7f+8.f, po.z*1.7f, 4))*(1-lich), moss = sstep(0.12f, 0.36f, fbm(po.x*0.30f+20.f, po.y*0.30f, po.z*0.5f, 4) + select(top, 0.12f, 0.10f*foot));
    lich *= age*age; moss *= age; k = max(k, 0.06f)*(1 - 0.50f*lich)*(1 + 0.20f*crust); col = mk3(col.x*k*(1 + 0.07f*(r2-0.5f)), col.y*k, col.z*k*(1 - 0.12f*(r2-0.5f))); col = col*(1 - 0.55f*moss) + mk3(0.060f, 0.075f, 0.034f)*(0.55f*moss*min(k,1.2f));
    float e = 0.02f, fz = sat(1.5f - aa/0.05f), m0 = noise3(po.x*5.f, po.y*5.f, po.z*5.f); float3 rel = mk3(noise3(po.x*5.f+e*5, po.y*5.f, po.z*5.f)-m0, noise3(po.x*5.f, po.y*5.f+e*5, po.z*5.f)-m0, noise3(po.x*5.f, po.y*5.f, po.z*5.f+e*5)-m0)*(fz*0.026f/e);
    float fl7 = select(floor_, 0.f, (1 - 0.8f*plas)*ag); float tx = (r2-0.5f)*0.30f*fl7, ty = (r3-0.5f)*0.26f*fl7; be *= select(floor_, 0.f, 1 - 0.7f*plas); float3 tu = sel3(top, mk3(1,0,0), norm3(mk3(-gn.y, gn.x, 0.0001f))), tv = sel3(top, mk3(0,1,0), mk3(0,0,1)); n = norm3(n + tu*((tx + gd.x*be)*(1-core) + ctx*1.1f*core) + tv*((ty + gd.y*be)*(1-core) + cty*1.1f*core) - rel*(ag*(1 - 0.6f*plas)*select(floor_, 0.5f, 1.f)));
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
  float fr = spow(1-vh,5.f); float3 F = s.F0 + (mk3(1,1,1)-s.F0)*fr; float3 dif = s.col*((1-s.metal)/PI);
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
struct Acc { float cnt, cov, mm, sV, sT, sK, lo, hi, lum; float3 sum, sI, sS, sN; };
// One camera sample of the pixel: follow the ray, light what it hits, add it to the pixel's running sums.
static noinline void sample(const uniform Cam * uniform c, uniform RTCScene sc, const uniform Geo * uniform g, const uniform World * uniform w, const uniform Tex * uniform sky, const uniform Tex * uniform earth, int x, int y, int bay, float pix, uniform int i, Acc &A) {
      A.cnt += 1.f; float lm = 0;
      uniform float ii = i + 1.f; uniform float ax = 0.5f + ii*0.7548777f, ay = 0.5f + ii*0.5698403f; ax -= floor(ax); ay -= floor(ay); float sq_ = (float)(i*64 + bay);
      float3 d; float m; cam_ray(c, x+ax, y+ay, d, m); A.mm = m; Hit h; h.ok = false;
      cif (m > 0) {
        trace(sc, mk3(0,0,0), d, 1e-3f, 1e6f, h, true);
        cif (h.ok) {
          A.cov += 1.f; Surf s; surface(g,h,mk3(0,0,0),d,pix,s); float3 V = d*-1.f; float3 Po = s.P + s.Ng*max(1e-3f, h.t*2e-5f);
          float3 S = mk3(w->sun[0],w->sun[1],w->sun[2]); float3 T0,B0; basis(S,T0,B0); float b1 = 0.5f + sq_*0.7548777f, b2 = 0.5f + sq_*0.5698403f; b1 -= floor(b1); b2 -= floor(b2);
          float vis = 0; cif (w->sunI > 0 && dot3(s.Ng,S) > 0) { float rr = w->sunr*sqrt(b1); float ss,cc; sincos(TWOPI*b2,&ss,&cc); vis = select(occluded(sc,Po,norm3(S+T0*(rr*cc)+B0*(rr*ss)),1e-3f,1e4f),0.f,1.f); }
          float3 o = s.em, oi = {0,0,0}, os = {0,0,0}; if (vis > 0 || dot3(s.Ng,S) > 0) os = sunlit(w,s,V,1.f); os = mk3(min(os.x,16.f),min(os.y,16.f),min(os.z,16.f));
          bool lit = s.em.x > 0;      // a glowing surface needs no shadows: keep it smooth
          for (uniform int q = 0; q < w->nlamp; q++) for (uniform int e = 0; e < 4; e++) { // fires: inverse-square light with a soft shadow, four places on each flame
            float e1 = b1 + e*0.7549f, e2 = b2 + e*0.5698f; e1 -= floor(e1); e2 -= floor(e2); e1 = select(lit, 0.5f, e1); e2 = select(lit, 0.5f, e2);
            float3 L = mk3(w->lamps[q].pos[0],w->lamps[q].pos[1],w->lamps[q].pos[2]) + (T0*(e1-0.5f)+B0*(e2-0.5f))*(2*w->lamps[q].rad) - Po; float d2 = dot3(L,L); float dl = sqrt(d2); L = L*(1.f/dl); float nl = dot3(s.N,L);
            cif (nl > 0 && dot3(s.Ng,L) > 0 && w->lamps[q].col[0]*nl > d2*(PI*2.5e-3f)) { float v2 = select(!lit && occluded(sc,Po,L,1e-3f,dl*0.98f),0.f,1.f); float kk = 0.25f*nl*v2/(PI*(d2 + w->lamps[q].rad*w->lamps[q].rad)); o = o + mk3(s.col.x*w->lamps[q].col[0]*kk, s.col.y*w->lamps[q].col[1]*kk, s.col.z*w->lamps[q].col[2]*kk); } }
          float u1 = 0.17f + sq_*0.7548777f, u2 = 0.71f + sq_*0.5698403f; u1 -= floor(u1); u2 -= floor(u2);
          if (w->bounces == 0) { // cheap light: sky seen along the normal and the mirror direction, no extra rays
            float3 L1 = env(w,sky,earth,s.N,1.2f); float3 rd0 = d - s.N*(2*dot3(d,s.N)); float3 L2 = env(w,sky,earth,rd0,max(s.rough,0.15f)); float3 kd = s.col*(1-s.metal); o = o + mk3(kd.x*L1.x+s.F0.x*L2.x, kd.y*L1.y+s.F0.y*L2.y, kd.z*L1.z+s.F0.z*L2.z);
          } else {
          // diffuse bounce
          if (any(s.metal >= 0.55f)) { cif (s.metal >= 0.55f && s.metal < 0.995f) { float3 L = env(w,sky,earth,s.N,1.2f); float kk = (1-s.metal)*0.7f; o = o + mk3(s.col.x*L.x*kk, s.col.y*L.y*kk, s.col.z*L.z*kk); } }   // metals: the small diffuse part needs no ray
          cif (s.metal < 0.55f) {
            float3 T1,B1; basis(s.N,T1,B1); float r = sqrt(u1); float ss,cc; sincos(TWOPI*u2,&ss,&cc); float3 wd = norm3(T1*(r*cc)+B1*(r*ss)+s.N*sqrt(max(1-u1,0.f))); Hit h2; trace(sc,Po,wd,1e-3f,1e4f,h2,false); float3 L;
            cif (h2.ok) L = shade2(sc,g,w,sky,earth,h2,Po,wd,0.02f); else L = env(w,sky,earth,wd,0.5f);
            L = tame(L, 0.30f); float3 k = s.col*(1-s.metal); oi = oi + mk3(k.x*L.x,k.y*L.y,k.z*L.z);
          }
          // specular bounce (GGX half-vector sample)
          { float a = max(s.rough*s.rough,0.0004f); float q = sqrt((1-u2)/(1+(a*a-1)*u2)); q = min(q,1.f); float sq = sqrt(max(1-q*q,0.f)); float ss,cc; sincos(TWOPI*u1,&ss,&cc); float3 T1,B1; basis(s.N,T1,B1); float3 H = norm3(T1*(sq*cc)+B1*(sq*ss)+s.N*q); if (s.rough <= 0.13f) H = s.N;
            float3 rd = d - H*(2*dot3(d,H)); float nr = dot3(rd,s.Ng); rd = sel3(nr < 0.01f, norm3(rd + s.Ng*(0.02f-nr)), rd); float fr = spow(1-sat(dot3(V,H)),5.f)*(1-0.7f*s.rough); float3 F = s.F0 + (mk3(1,1,1)-s.F0)*fr;
            Hit h2; trace(sc,Po,rd,1e-3f,1e4f,h2,all(s.rough <= 0.13f)); float3 L; cif (h2.ok) L = shade2(sc,g,w,sky,earth,h2,Po,rd,pix+s.rough*0.2f); else L = env(w,sky,earth,rd,a*0.6f);
            L = tame(L, 0.16f); float3 lr = mk3(F.x*L.x,F.y*L.y,F.z*L.z); if (s.rough > 0.13f) oi = oi + lr; else o = o + lr; }   // sharp mirrors carry no noise and stay unfiltered
          }
          o = mk3(min(o.x,16.f),min(o.y,16.f),min(o.z,16.f)); oi = mk3(min(oi.x,16.f),min(oi.y,16.f),min(oi.z,16.f)); A.sum = A.sum + o; A.sI = A.sI + oi; A.sS = A.sS + os; A.sV += vis; A.sN = A.sN + s.N; A.sT += h.t; A.sK += 0.3f*(s.col.x+s.F0.x) + 0.6f*(s.col.y+s.F0.y) + 0.1f*(s.col.z+s.F0.z);
          float3 oa = o + os*vis; lm = 0.3f*oa.x + 0.6f*oa.y + 0.1f*oa.z; lm = lm/(1.f + 0.35f*lm);
        }
      }
      A.lo = min(A.lo, lm); A.hi = max(A.hi, lm); A.lum += lm;
}
inline int bayer(int x, int y) { int ix = x & 7, iy = y & 7, ex = ix ^ iy; return ((ex&1)<<5) | ((iy&1)<<4) | ((ex&2)<<2) | ((iy&2)<<1) | ((ex&4)>>1) | ((iy&4)>>2); }   // every 8x8 block shares one well-spread set of samples, so the filter sees almost no noise
export void mesh_tile(const uniform Cam * uniform c, uniform RTCScene sc, const uniform Geo * uniform g, const uniform World * uniform w, const uniform Tex * uniform sky, const uniform Tex * uniform earth,
                      uniform float R[], uniform float G[], uniform float B[], uniform float * uniform * uniform Q, uniform int x0, uniform int y0, uniform int x1, uniform int y1, uniform float expo) {
  // Q: per-pixel planes for the noise filter. 0-2 bounced light, 3-5 sunlight without shadow, 6 share of the Sun visible, 7-9 normal, 10 distance, 11 surface tone, 12 coverage
  uniform float S[22][256]; const uniform int tw = x1-x0, th = y1-y0;
  for (uniform int pass = 0; pass < 2; pass++) {
    // pass 0: smin samples everywhere. pass 1: more, wherever the pixel or one of its neighbours shows an edge
    foreach (y = 0 ... th, x = 0 ... tw) {
      int k = y*16 + x; Acc A; bool go = true;
      if (pass == 0) { A.cnt = 0; A.cov = 0; A.mm = 1; A.sV = 0; A.sT = 0; A.sK = 0; A.lo = 1e9f; A.hi = -1e9f; A.lum = 0; A.sum = mk3(0,0,0); A.sI = mk3(0,0,0); A.sS = mk3(0,0,0); A.sN = mk3(0,0,0); }
      else {
        #pragma ignore warning(perf)
        { A.cnt = S[0][k]; A.cov = S[1][k]; A.mm = S[2][k]; A.sV = S[3][k]; A.sT = S[4][k]; A.sK = S[5][k]; A.lo = S[6][k]; A.hi = S[7][k]; A.lum = S[8][k]; A.sum = mk3(S[9][k],S[10][k],S[11][k]); A.sI = mk3(S[12][k],S[13][k],S[14][k]); A.sS = mk3(S[15][k],S[16][k],S[17][k]); A.sN = mk3(S[18][k],S[19][k],S[20][k]); }
        go = (A.cov > 0 && A.cov < A.cnt) || (A.hi - A.lo) > 0.035f + 0.14f*(A.hi + A.lo); float l0 = A.lum, k0 = A.sK, t0 = A.sT, c0 = A.cov;
        for (uniform int j = -1; j <= 1; j++) for (uniform int i = -1; i <= 1; i++) { int xx = x+i, yy = y+j; if ((i != 0 || j != 0)) cif (xx >= 0 && yy >= 0 && xx < tw && yy < th && !go) { int q = yy*16 + xx;
          #pragma ignore warning(perf)
          { float l1 = S[8][q], k1 = S[5][q], t1 = S[4][q], c1 = S[1][q]; go = c1 != c0 || abs(l1-l0) > 0.03f + 0.16f*(l1+l0) || abs(k1-k0) > 0.05f + 0.10f*(k1+k0) || abs(t1-t0) > 0.02f*(t1+t0); } } }
      }
      cif (go) { float pix = cam_pix(c, x0+x+0.5f, y0+y+0.5f); int bay = bayer(x0+x, y0+y); uniform int i0 = pass == 0 ? 0 : w->smin, i1 = pass == 0 ? w->smin : w->spp; for (uniform int i = i0; i < i1; i++) sample(c, sc, g, w, sky, earth, x0+x, y0+y, bay, pix, i, A); }
      if (pass == 0) {
        #pragma ignore warning(perf)
        { S[0][k] = A.cnt; S[1][k] = A.cov; S[2][k] = A.mm; S[3][k] = A.sV; S[4][k] = A.sT; S[5][k] = A.sK; S[6][k] = A.lo; S[7][k] = A.hi; S[8][k] = A.lum; S[9][k] = A.sum.x; S[10][k] = A.sum.y; S[11][k] = A.sum.z; S[12][k] = A.sI.x; S[13][k] = A.sI.y; S[14][k] = A.sI.z; S[15][k] = A.sS.x; S[16][k] = A.sS.y; S[17][k] = A.sS.z; S[18][k] = A.sN.x; S[19][k] = A.sN.y; S[20][k] = A.sN.z; }
      } else {
        float ic = 1.f/max(A.cnt, 1.f), ih = 1.f/max(A.cov, 1.f), cov = A.cov*ic; float3 n = norm3(A.sN + mk3(1e-9f,0.f,0.f)); int o = (y0+y)*c->W + x0 + x;
        #pragma ignore warning(perf)
        { Q[0][o] = A.sI.x*ih; Q[1][o] = A.sI.y*ih; Q[2][o] = A.sI.z*ih; Q[3][o] = A.sS.x*ih; Q[4][o] = A.sS.y*ih; Q[5][o] = A.sS.z*ih; Q[6][o] = A.sV*ih; Q[7][o] = n.x; Q[8][o] = n.y; Q[9][o] = n.z; Q[10][o] = select(A.cov > 0, A.sT*ih, 0.f); Q[11][o] = A.sK*ih; Q[12][o] = cov*expo*A.mm; }
        cif (cov > 0) {
          #pragma ignore warning(perf)
          { R[o] = (R[o]*(1-cov) + A.sum.x*ic*expo)*A.mm; G[o] = (G[o]*(1-cov) + A.sum.y*ic*expo)*A.mm; B[o] = (B[o]*(1-cov) + A.sum.z*ic*expo)*A.mm; } }
      }
    }
  }
}

// Edge-aware noise filter (one a-trous step): averages bounced light and soft shadow over neighbours that lie on the same surface.
export void mesh_filter(const uniform int W, const uniform int H, uniform float * uniform * uniform Q, uniform float * uniform * uniform A, uniform float * uniform * uniform O, uniform int x0, uniform int y0, uniform int x1, uniform int y1, uniform int st, uniform bool shadow, uniform float pix) {
  uniform float * uniform T = Q[10]; uniform float lw = st == 1 ? 0.f : st == 2 ? 0.5f : st == 4 ? 2.f : 5.f;   // later, wider steps respect brightness edges more
  for (uniform int y = y0; y < y1; y++) foreach (x = x0 ... x1) {
    int o = y*W + x; float t = T[o]; float a0 = A[0][o], a1 = A[1][o], a2 = A[2][o], a3 = A[3][o];
    cif (t > 0) {
      float3 n = mk3(Q[7][o], Q[8][o], Q[9][o]); float k = Q[11][o]; float ws = 0.25f, r0 = a0*0.25f, r1 = a1*0.25f, r2 = a2*0.25f, r3 = a3*0.25f; float tol = 1.f/(t*(0.0008f + 14.f*pix*st)); float l0 = 0.3f*a0 + 0.6f*a1 + 0.1f*a2;
      for (uniform int j = -1; j <= 1; j++) { uniform int yy = y + j*st; if (yy < 0 || yy >= H) continue;
        for (uniform int i = -1; i <= 1; i++) { if (i == 0 && j == 0) continue; int xx = x + i*st; cif (xx >= 0 && xx < W) {
          int q = yy*W + xx; float tq = T[q]; float dx = Q[7][q]-n.x, dy = Q[8][q]-n.y, dz = Q[9][q]-n.z; float dt = (tq-t)*tol, dk = Q[11][q]-k; float e = (dx*dx+dy*dy+dz*dz)*70.f + dt*dt + dk*dk*220.f;
          float b0 = A[0][q], b1 = A[1][q], b2 = A[2][q], b3 = A[3][q]; float lq = 0.3f*b0 + 0.6f*b1 + 0.1f*b2; float dl = (lq-l0)/(0.03f + l0 + lq); e += dl*dl*lw;
          float w = select(tq > 0, 1.f/(1.f + e + e*e*0.6f), 0.f); w *= sstep(0.02f, 0.10f, w); w *= (i == 0 || j == 0) ? 0.125f : 0.0625f; ws += w; r0 += b0*w; r1 += b1*w; r2 += b2*w; r3 += b3*w; } } }
      float iw = 1.f/ws; a0 = r0*iw; a1 = r1*iw; a2 = r2*iw; if (shadow) a3 = r3*iw; }
    O[0][o] = a0; O[1][o] = a1; O[2][o] = a2; O[3][o] = a3;
  }
}
export void mesh_resolve(const uniform int W, uniform float * uniform * uniform Q, uniform float * uniform * uniform A, uniform float R[], uniform float G[], uniform float B[], uniform int x0, uniform int y0, uniform int x1, uniform int y1) {
  for (uniform int y = y0; y < y1; y++) foreach (x = x0 ... x1) { int o = y*W + x; float c = Q[12][o], v = A[3][o]; cif (c > 0) { R[o] += (A[0][o] + Q[3][o]*v)*c; G[o] += (A[1][o] + Q[4][o]*v)*c; B[o] += (A[2][o] + Q[5][o]*v)*c; } Q[10][o] = 0; Q[12][o] = 0; }
}
