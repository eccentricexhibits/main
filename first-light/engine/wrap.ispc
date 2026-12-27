#include "common.isph"
// ---- A flat picture wrapped round the viewer. Stereographic: round things stay round, and there is no horizon where the picture stops ----
struct Wrap { float ax[3], ku, ay[3], kv, az[3], u0, v0, gain, alpha, turn, c0, c1; int tile, pad; };
export void wrap_rows(const uniform Cam * uniform c, const uniform Wrap * uniform S, const uniform Tex * uniform T, uniform float R[], uniform float G[], uniform float B[], uniform int y0, uniform int y1) {
  uniform float3 X = umk3(S->ax[0],S->ax[1],S->ax[2]), Y = umk3(S->ay[0],S->ay[1],S->ay[2]), Z = umk3(S->az[0],S->az[1],S->az[2]);
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... c->W) {
    float3 d; float m; cam_ray(c, x+0.5f, y+0.5f, d, m);
    float z = dot3(d,(float3)Z), f = m*sstep(S->c0, S->c1, z);
    cif (f > 0) {
      float q = 2.f/max(1.f+z, 1e-3f), s = dot3(d,(float3)X)*q, t = dot3(d,(float3)Y)*q, k = 1.f+0.25f*(s*s+t*t);
      float u = S->u0+s*S->ku, v = S->v0-t*S->kv;
      if (S->tile) { // past its real edges the same field again, every other row turned round and moved along
        float j = floor(v); v -= j; u += j*S->turn; bool odd = (((int)j) & 1) != 0; u = select(odd, 1.f-u, u); v = select(odd, 1.f-v, v); u -= floor(u); }
      cif (u > 0 && u < 1 && v > 0 && v < 1) {
        RGBA p = tex_tri(T, u, v, cam_pix(c, x+0.5f, y+0.5f)*k*S->ku*T->w); float a = 1.f-f*S->alpha*p.a, g = f*S->gain; uniform int o = y*c->W;
        R[o+x] = R[o+x]*a+p.r*g; G[o+x] = G[o+x]*a+p.g*g; B[o+x] = B[o+x]*a+p.b*g;
      }
    }
  }
}
