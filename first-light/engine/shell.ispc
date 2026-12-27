#include "common.isph"
// ---- Nebula relief: an image laid conformally (stereographically) on a sphere round the scene and displaced in depth ----
struct Shell { float C[3], R0, ax[3], ku, ay[3], kv, az[3], relief, gain[3], alpha, u0, v0, edge, dmid, soft, sat_, floor_, fog, fogc[3], gam; int steps, over, pad[2]; };
struct UV { float u, v, r, k; };
inline UV shell_uv(const uniform Shell * uniform S, float3 p) { // local point -> image coordinates; k = image scale per radian
  float r = sqrt(dot3(p,p)); float q = 1.f/max(r + p.z, 1e-4f*r); float s = p.x*q, t = p.y*q; UV o; o.u = S->u0 + s*S->ku; o.v = S->v0 - t*S->kv; o.r = r; o.k = 0.5f*(1.f + s*s + t*t); return o; }
export void shell_rows(const uniform Cam * uniform c, uniform float R[], uniform float G[], uniform float B[], const uniform Shell * uniform S, const uniform Tex * uniform T, const uniform Tex * uniform D, uniform int y0, uniform int y1) {
  uniform float3 C = umk3(S->C[0],S->C[1],S->C[2]), X = umk3(S->ax[0],S->ax[1],S->ax[2]), Y = umk3(S->ay[0],S->ay[1],S->ay[2]), Z = umk3(S->az[0],S->az[1],S->az[2]);
  uniform float3 O = umk3(-dot3(C,X), -dot3(C,Y), -dot3(C,Z)); uniform float oo = dot3(O,O);
  uniform float Ro = S->R0*(1.f + S->relief*S->dmid), Ri = S->R0*(1.f - S->relief*(1.f - S->dmid)); uniform float asp = S->ku;
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... c->W) {
    float3 d; float m; cam_ray(c, x+0.5f, y+0.5f, d, m);
    cif (m > 0) {
      float3 l = mk3(dot3(d,(float3)X), dot3(d,(float3)Y), dot3(d,(float3)Z)); float b = dot3(l,(float3)O);
      float t1 = -b + sqrt(max(b*b - oo + Ro*Ro, 0.f)); float di = b*b - oo + Ri*Ri; float t0 = select(di > 0, max(-b + sqrt(max(di,0.f)), 0.f), 0.f); if (oo > Ri*Ri) t0 = 0;
      float pix = cam_pix(c, x+0.5f, y+0.5f);
      UV e = shell_uv(S, (float3)O + l*t1); // quick reject far outside the image
      cif (e.u > -0.15f && e.u < 1.15f && e.v > -0.15f && e.v < 1.15f) {
        float dl = clamp(log(max(pix*e.k*S->ku*D->w, 1e-3f))*1.442695f, 0.f, (uniform float)(D->nlev-1)); uniform int lev = 0; 
        float tp = t0, fpv = -1.f, th = t1; bool done = false; uniform float N = S->steps;
        for (uniform int i = 0; i <= S->steps; i++) {
          float t = t0 + (t1-t0)*(i/N); UV q = shell_uv(S, (float3)O + l*t); RGBA h = tex_bilin(D, q.u, q.v, 0); float f = q.r - (Ro - (Ro-Ri)*h.r);
          bool hit = !done && f >= 0; if (hit) { th = select(i == 0, t, tp + (t-tp)*sat(fpv/(fpv - f + 1e-9f))); done = true; }
          if (!done) { tp = t; fpv = f; }
          if (all(done)) break;
        }
        // two secant refinements
        for (uniform int k = 0; k < 2; k++) { UV q = shell_uv(S, (float3)O + l*th); RGBA h = tex_bilin(D, q.u, q.v, 0); float f = q.r - (Ro - (Ro-Ri)*h.r); th = clamp(th - f*0.7f, t0, t1); }
        UV q = shell_uv(S, (float3)O + l*th); float fp = pix*(th/max(q.r,1e-6f))*q.k*S->ku*T->w;
        RGBA s = tex_tri(T, q.u, q.v, fp);
        float eu = 2*q.u-1, ev = 2*q.v-1; eu *= eu; ev *= ev; float bx = 0.5f*(1 - sqrt(sqrt(eu*eu + ev*ev))); if (S->edge > 0.03f) bx += S->edge*0.38f*fbm(q.u*5.f, q.v*5.f, 3.7f, 4); /* rounded, cloud-like border */ float a = s.a*S->alpha*sstep(0.f, max(S->edge,1e-4f), bx)*m;
        float lu = 0.2126f*s.r+0.7152f*s.g+0.0722f*s.b; float r = max(lu+(s.r-lu)*S->sat_-S->floor_,0.f), g = max(lu+(s.g-lu)*S->sat_-S->floor_,0.f), bb = max(lu+(s.b-lu)*S->sat_-S->floor_,0.f);
        if (S->gam != 1.f) { float k = pow(max(lu,1e-5f), S->gam-1.f); r *= k; g *= k; bb *= k; }
        r *= S->gain[0]; g *= S->gain[1]; bb *= S->gain[2];
        if (S->fog > 0) { float fg = 1.f - sexp(-S->fog*max(th/S->R0 - 0.15f, 0.f)); r += (S->fogc[0]-r)*fg; g += (S->fogc[1]-g)*fg; bb += (S->fogc[2]-bb)*fg; }
        uniform int o = y*c->W; if (S->over) { R[o+x] = R[o+x]*(1-a) + r*a; G[o+x] = G[o+x]*(1-a) + g*a; B[o+x] = B[o+x]*(1-a) + bb*a; } else { R[o+x] += r*a; G[o+x] += g*a; B[o+x] += bb*a; }
      }
    }
  }
}
