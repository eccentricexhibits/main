#include "common.isph"
// Black hole: light paths bent by a Schwarzschild hole (units of its horizon radius), with a glowing, turbulent disc and the lensed sky behind.
struct Hole { float C[3]; float time; float n[3]; float r0; float ax[3]; float r1; float ay[3]; float dens; float gain[3]; float bright; float sky, floor, sat, dopp; int steps; int pad[3]; };
static noinline float swirl(float lr, float ph, uniform float t, uniform float k) { // filaments sheared by orbital motion; two overlapping generations hide the winding
  float o = 0; uniform float P = 26.f;
  for (uniform int i = 0; i < 2; i++) { uniform float s = t/P + 0.5f*i, fl = s - floor(s), sd = floor(s)*17.3f + 5.1f*i; float w = 1 - abs(2*fl-1); float a = ph - (fl-0.5f)*P*0.95f*sexp(-1.5f*lr*1.0f)*3.2f; o += w*fbm(cos(a)*3.1f*k, sin(a)*3.1f*k, lr*9.f*k + sd, 4); }
  return o;
}
export void hole_rows(const uniform Cam * uniform c, const uniform Hole * uniform H, const uniform Tex * uniform sky, uniform float R[], uniform float G[], uniform float B[], uniform int y0, uniform int y1) {
  uniform float3 C = umk3(H->C[0],H->C[1],H->C[2]), N = umk3(H->n[0],H->n[1],H->n[2]), X = umk3(H->ax[0],H->ax[1],H->ax[2]), Y = umk3(H->ay[0],H->ay[1],H->ay[2]);
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... c->W) {
    float3 d; float m; cam_ray(c, x+0.5f, y+0.5f, d, m);
    cif (m > 0) {
      float3 p = mk3(-C.x,-C.y,-C.z), v = d; float3 hv = cross3(p, v); float h2 = dot3(hv,hv); float T = 1; float3 col = {0,0,0}; bool dead = false; float side = dot3(p,(float3)N);
      for (uniform int i = 0; i < H->steps; i++) {
        float r2 = dot3(p,p); float r = sqrt(r2); cif (!dead) {
          cif (r < 1.0f) { dead = true; T = 0; }
          else cif (r > 70.f && dot3(p,v) > 0) dead = true;
          else {
            float jit = i == 0 ? 0.6f+0.4f*ign((float)x,(float)y,0.f) : 1.f; float dl = r*(0.045f + 0.075f*sat((r-3.f)*0.12f))*jit; float3 a = p*(-1.5f*h2/(r2*r2*r)); v = v + a*dl; float3 q = p + v*dl; float s2 = dot3(q,(float3)N);
            cif (side*s2 < 0) { // through the plane of the disc
              float f = side/(side-s2); float3 e = p + (q-p)*f; float rr = sqrt(dot3(e,e));
              cif (rr > H->r0 && rr < H->r1) {
                float ex = dot3(e,(float3)X), ey = dot3(e,(float3)Y); float ph = satan2(ey,ex), lr = log(rr); float n1 = swirl(lr, ph, H->time, 1.f), n2 = swirl(lr+3.7f, ph, H->time, 2.7f); float g = sat(0.55f + 0.62f*n1 + 0.30f*n2); g = g*g*(1.25f);
                float edge = sstep(H->r0, H->r0*1.25f, rr)*sstep(H->r1, H->r1*0.45f, rr); float al = sat(H->dens*edge*(0.25f+g));
                float be = sqrt(0.5f/max(rr-1.f,0.5f)); float3 tv = norm3(cross3((float3)N,e)); float ct = -dot3(tv, norm3(v)); float dop = sqrt(max(1-be*be,0.02f))/(1 - be*ct); dop = 1 + (dop-1)*H->dopp; float grv = sqrt(max(1-1.f/rr, 0.f)); float z = dop*grv;
                float tK = pow(H->r0*1.3f/rr, 0.75f)*z; float3 bb = mk3(sat(0.25f+1.35f*tK), sat(1.25f*tK*tK+0.10f*tK), sat(1.10f*tK*tK*tK*tK)); float I = H->bright*pow(H->r0/rr, 1.65f)*z*z*z*(0.20f+1.7f*g);
                col = col + bb*(I*al*T); T *= 1-al;
              } }
            p = q; side = s2;
          } }
      }
      float3 w = norm3(v); float ra = satan2(w.y,w.x), dec = asin(clamp(w.z,-1.f,1.f)); float u = 0.5f - ra/TWOPI; u -= floor(u); RGBA t = tex_tri(sky, u, 0.5f-dec/PI, cam_pix(c,x+0.5f,y+0.5f)*sky->w/TWOPI*1.4f); float l = 0.2126f*t.r+0.7152f*t.g+0.0722f*t.b; T = select(sqrt(dot3(p,p)) < 1.05f, 0.f, T);
      uniform int o = y*c->W; R[o+x] += m*(col.x*H->gain[0] + T*H->sky*max(l+(t.r-l)*H->sat-H->floor,0.f)); G[o+x] += m*(col.y*H->gain[1] + T*H->sky*max(l+(t.g-l)*H->sat-H->floor,0.f)); B[o+x] += m*(col.z*H->gain[2] + T*H->sky*max(l+(t.b-l)*H->sat-H->floor,0.f));
    }
  }
}
