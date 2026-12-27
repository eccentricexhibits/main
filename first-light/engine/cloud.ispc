#include "common.isph"
// A sea of cloud seen from just above: ray-marched density built from a tiling 3-D noise block, lit by the Sun, the sky and one moving fire.
struct Cloud { float P[3]; float t; float sun[3]; float sunI; float z0, z1, cover, dens; float glow[3]; float glowR; float glowc[3]; float haze; float skyz[3]; float scale; float skyh[3]; float dscale; float amb[3]; float erode; float sea[3]; int steps; int n; float maxd, wscale, bright; };
struct F4 { float a, b, c, d; };
static noinline F4 vol(const uniform unsigned int32 * uniform V, uniform int n, float x, float y, float z) {
  x = (x - floor(x))*n; y = (y - floor(y))*n; z = (z - floor(z))*n; int ix = min((int)x, n-1), iy = min((int)y, n-1), iz = min((int)z, n-1); float fx = x-ix, fy = y-iy, fz = z-iz; int jx = select(ix+1 >= n, 0, ix+1), jy = select(iy+1 >= n, 0, iy+1), jz = select(iz+1 >= n, 0, iz+1);
  int n2 = n*n; unsigned int32 q[8]; q[0] = V[iz*n2+iy*n+ix]; q[1] = V[iz*n2+iy*n+jx]; q[2] = V[iz*n2+jy*n+ix]; q[3] = V[iz*n2+jy*n+jx]; q[4] = V[jz*n2+iy*n+ix]; q[5] = V[jz*n2+iy*n+jx]; q[6] = V[jz*n2+jy*n+ix]; q[7] = V[jz*n2+jy*n+jx];
  float w[8]; w[0] = (1-fx)*(1-fy)*(1-fz); w[1] = fx*(1-fy)*(1-fz); w[2] = (1-fx)*fy*(1-fz); w[3] = fx*fy*(1-fz); w[4] = (1-fx)*(1-fy)*fz; w[5] = fx*(1-fy)*fz; w[6] = (1-fx)*fy*fz; w[7] = fx*fy*fz; F4 o; o.a = 0; o.b = 0; o.c = 0; o.d = 0;
  for (uniform int i = 0; i < 8; i++) { o.a += w[i]*(q[i] & 255); o.b += w[i]*((q[i]>>8) & 255); o.c += w[i]*((q[i]>>16) & 255); o.d += w[i]*(q[i]>>24); }
  o.a *= 1.f/255.f; o.b *= 1.f/255.f; o.c *= 1.f/255.f; o.d *= 1.f/255.f; return o;
}
static noinline float density(const uniform Cloud * uniform c, const uniform unsigned int32 * uniform V, float3 p, bool fine) {
  float h = (p.z - c->z0)/(c->z1 - c->z0); float o = 0;
  cif (h > 0 && h < 1) {
    F4 w = vol(V, c->n, p.x/c->wscale, p.y/c->wscale, 0.37f); float top = 0.40f + 0.62f*sstep(0.30f, 0.70f, w.d); float g = sstep(0.f, 0.12f, h)*(1 - sstep(top*0.50f, top, h)); F4 b = vol(V, c->n, p.x/c->scale, p.y/c->scale, (p.z + 25.f*c->t)/c->scale); float s = b.a*0.62f + b.b*0.38f; float d = sat((s*g - (1-c->cover))/c->cover);
    cif (d > 0) { cif (fine) { F4 e = vol(V, c->n, p.x/c->dscale, p.y/c->dscale, p.z/c->dscale + c->t*0.012f); F4 e2 = vol(V, c->n, p.x/(c->dscale*0.27f), p.y/(c->dscale*0.27f), p.z/(c->dscale*0.27f)); float er = 0.68f*(1-e.c) + 0.32f*(1-e2.c); d = sat(d - c->erode*er*(1.15f-d)); } o = d; }
  }
  return o*c->dens;
}
inline float hg(float c, uniform float g) { float k = 1 + g*g - 2*g*c; return (1-g*g)/(4*PI*k*sqrt(k)); }
export void cloud_rows(const uniform Cam * uniform cam, const uniform Cloud * uniform c, const uniform unsigned int32 * uniform V, uniform float R[], uniform float G[], uniform float B[], uniform int y0, uniform int y1) {
  uniform float3 S = umk3(c->sun[0],c->sun[1],c->sun[2]); uniform float ls[6] = {14.f, 40.f, 85.f, 170.f, 330.f, 620.f};
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... cam->W) {
    float3 d; float m; cam_ray(cam, x+0.5f, y+0.5f, d, m);
    cif (m > 0) {
      float mu = dot3(d,(float3)S); float k = sexp(-max(d.z,0.f)*5.2f), k2 = sexp(-max(d.z,0.f)*16.f); float gl = sexp(6.f*(mu-1))*0.13f + sexp(70.f*(mu-1))*0.42f + sexp(900.f*(mu-1))*2.2f + sexp(12000.f*(mu-1))*30.f; float3 SH = mk3(c->skyh[0],c->skyh[1],c->skyh[2]); float3 hz = SH*1.18f + mk3(1.f,0.86f,0.66f)*gl; float3 sky = mk3(c->skyz[0],c->skyz[1],c->skyz[2])*(1-k) + SH*(k + 0.18f*k2) + mk3(1.f,0.86f,0.66f)*(gl*(0.4f+0.6f*k)); float3 col = {0,0,0}; float T = 1; float tz = select(abs(d.z) < 1e-4f, 1e-4f, d.z); float ta = (c->z1 - c->P[2])/tz, tb = (c->z0 - c->P[2])/tz; float t0 = max(min(ta,tb), 0.f), t1 = min(max(ta,tb), c->maxd); bool hit = t1 > t0; float ph = 0.62f*hg(mu, 0.55f) + 0.38f*hg(mu, -0.18f) + 0.018f; float md = 0, mw = 0;
      cif (hit) {
        float t = t0 + ign((float)x,(float)y,0.f)*max(9.f, 0.010f*t0);
        for (uniform int i = 0; i < c->steps; i++) {
          cif (t < t1 && T > 0.012f) {
            float dt = max(9.f, 0.0105f*t); float3 p = mk3(c->P[0]+d.x*t, c->P[1]+d.y*t, c->P[2]+d.z*t); float r = density(c, V, p, t < 9000.f);
            cif (r > 0.0005f) {
              float tau = 0, prev = 0; for (uniform int j = 0; j < 6; j++) { float3 q = p + (float3)S*ls[j]; tau += density(c, V, q, false)*(ls[j]-prev); prev = ls[j]; }
              float be = 0.60f*sexp(-tau) + 0.27f*sexp(-0.28f*tau) + 0.13f*sexp(-0.07f*tau); float pw = 1 - 0.55f*sexp(-r*160.f); float h = sat((p.z-c->z0)/(c->z1-c->z0)); float3 L = mk3(1.f,0.955f,0.885f)*(c->sunI*be*pw*ph*4.f); L = L + mk3(c->amb[0],c->amb[1],c->amb[2])*(0.30f + 0.80f*h*h);
              float gx = p.x-c->glow[0], gy = p.y-c->glow[1], gz = p.z-c->glow[2]; float gd = sqrt(gx*gx+gy*gy+gz*gz); float gk = sexp(-gd/(c->glowR*1.7f))/(1 + gd*gd/(c->glowR*c->glowR*0.16f)); L = L + mk3(c->glowc[0],c->glowc[1],c->glowc[2])*gk;
              float a = 1 - sexp(-r*dt); float f = T*a; col = col + L*f; md += t*f; mw += f; T *= 1-a;
            }
            t += dt*(1 + 1.2f*select(r > 0.0005f, 0.f, 1.f));
          } }
      }
      float far = select(mw > 0, md/max(mw,1e-4f), c->maxd); float fog = 1 - sexp(-far/c->haze); fog = max(fog, sstep(0.55f, 1.f, far/c->maxd)); col = col*(1-fog) + hz*((1-T)*fog);
      float3 bg = sky; cif (d.z < 0) { float tg = -c->P[2]/min(d.z,-1e-4f); float f2 = 1 - sexp(-tg/(c->haze*0.32f)); bg = mk3(c->sea[0],c->sea[1],c->sea[2])*(1-f2) + hz*f2; }
      uniform int o = y*cam->W; R[o+x] = m*c->bright*(col.x + T*bg.x); G[o+x] = m*c->bright*(col.y + T*bg.y); B[o+x] = m*c->bright*(col.z + T*bg.z);
    }
  }
}
