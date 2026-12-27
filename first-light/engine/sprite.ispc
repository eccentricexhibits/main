#include "common.isph"
struct Sprite { float c[3]; float ex[3]; float ey[3]; float u0,v0,u1,v1; float rgb[3]; float alpha; }; // centre + half-axes (world, camera-relative), atlas rect, tint; alpha 0 = additive
export void sprite_rect(const uniform Cam * uniform c, const uniform Sprite * uniform s, const uniform Tex * uniform T, uniform float R[], uniform float G[], uniform float B[], uniform int x0, uniform int y0, uniform int x1, uniform int y1, uniform float fp, uniform int soft) {
  uniform float3 C = umk3(s->c[0],s->c[1],s->c[2]), X = umk3(s->ex[0],s->ex[1],s->ex[2]), Y = umk3(s->ey[0],s->ey[1],s->ey[2]);
  uniform float3 N = umk3(X.y*Y.z-X.z*Y.y, X.z*Y.x-X.x*Y.z, X.x*Y.y-X.y*Y.x); uniform float cn = dot3(C,N); uniform float ix = 1.f/dot3(X,X), iy = 1.f/dot3(Y,Y);
  for (uniform int y = y0; y < y1; y++) foreach (x = x0 ... x1) {
    float3 d; float m; cam_ray(c, x+0.5f, y+0.5f, d, m); float t = cn / dot3(d,(float3)N);
    cif (m > 0 && t > 0) { float3 P = d*t - (float3)C; float a = dot3(P,(float3)X)*ix, b = dot3(P,(float3)Y)*iy;
      cif (abs(a) < 1 && abs(b) < 1) {
        float u = s->u0 + (s->u1-s->u0)*(a*0.5f+0.5f), v = s->v0 + (s->v1-s->v0)*(0.5f-b*0.5f); RGBA q = tex_tri(T,u,v,fp); float w = 1; if (soft) w = sat((1-abs(a))*8.f)*sat((1-abs(b))*8.f);
        uniform int o = y*c->W; float al = q.a*s->alpha*w; w *= m;
        R[o+x] = R[o+x]*(1-al) + q.r*s->rgb[0]*w; G[o+x] = G[o+x]*(1-al) + q.g*s->rgb[1]*w; B[o+x] = B[o+x]*(1-al) + q.b*s->rgb[2]*w;
      } }
  }
}
