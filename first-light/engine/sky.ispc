#include "common.isph"
// ---- panorama (equatorial J2000, RA increasing to the left, centred on RA 0h) ----
export void sky_rows(const uniform Cam * uniform c, uniform float R[], uniform float G[], uniform float B[], const uniform Tex * uniform T,
                     const uniform float gain[3], uniform float sat_, uniform float floor_, uniform int y0, uniform int y1) {
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... c->W) {
    float3 d; float m; cam_ray(c, x+0.5f, y+0.5f, d, m);
    cif (m > 0) {
      float ra = satan2(d.y, d.x), dec = asin(clamp(d.z,-1.f,1.f)); float u = 0.5f - ra/TWOPI; u -= floor(u); float v = 0.5f - dec/PI;
      float fp = cam_pix(c, x+0.5f, y+0.5f) * T->w / TWOPI;
      RGBA t = tex_tri(T, u, v, fp); float l = 0.2126f*t.r+0.7152f*t.g+0.0722f*t.b;
      float r = max(l+(t.r-l)*sat_-floor_,0.f), g = max(l+(t.g-l)*sat_-floor_,0.f), b = max(l+(t.b-l)*sat_-floor_,0.f);
      uniform int o = y*c->W; R[o+x] += r*gain[0]*m; G[o+x] += g*gain[1]*m; B[o+x] += b*gain[2]*m;
    }
  }
}
