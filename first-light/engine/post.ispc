#include "common.isph"
// 2x2 box downsample of one plane
export void down2(const uniform float s[], uniform float d[], uniform int W, uniform int H, uniform int y0, uniform int y1) {
  uniform int w = W/2;
  for (uniform int y = y0; y < y1; y++) { uniform int o0 = 2*y*W, o1 = o0 + W; foreach (x = 0 ... w) d[y*w+x] = 0.25f*(s[o0+2*x]+s[o0+2*x+1]+s[o1+2*x]+s[o1+2*x+1]); }
}
// separable 9-tap gaussian
export void blurh(const uniform float s[], uniform float d[], uniform int W, uniform int H, uniform int y0, uniform int y1) {
  static const uniform float k[5] = {0.2270270f, 0.1945946f, 0.1216216f, 0.0540541f, 0.0162162f};
  for (uniform int y = y0; y < y1; y++) { const uniform float * uniform q = s + y*W; foreach (x = 0 ... W) { float v = q[x]*k[0]; for (uniform int i=1;i<5;i++) v += k[i]*(q[max(x-i,0)] + q[min(x+i,W-1)]); d[y*W+x] = v; } }
}
export void blurv(const uniform float s[], uniform float d[], uniform int W, uniform int H, uniform int y0, uniform int y1) {
  static const uniform float k[5] = {0.2270270f, 0.1945946f, 0.1216216f, 0.0540541f, 0.0162162f};
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... W) { float v = s[y*W+x]*k[0]; for (uniform int i=1;i<5;i++) v += k[i]*(s[max(y-i,0)*W+x] + s[min(y+i,H-1)*W+x]); d[y*W+x] = v; }
}
// d (W,H) += g * bilinear upsample of s (w,h)
export void upadd(const uniform float s[], uniform int w, uniform int h, uniform float d[], uniform int W, uniform int H, uniform float g, uniform float keep, uniform int y0, uniform int y1) {
  for (uniform int y = y0; y < y1; y++) { uniform float fy = (y+0.5f)*h/H - 0.5f; uniform int iy = (uniform int)floor(fy); uniform float ty = fy-iy; uniform int a = clamp(iy,0,h-1)*w, b = clamp(iy+1,0,h-1)*w;
    foreach (x = 0 ... W) { float fx = (x+0.5f)*w/W - 0.5f; int ix = (int)floor(fx); float tx = fx-ix; int x0 = clamp(ix,0,w-1), x1 = clamp(ix+1,0,w-1);
      float v = (s[a+x0]*(1-tx)+s[a+x1]*tx)*(1-ty) + (s[b+x0]*(1-tx)+s[b+x1]*tx)*ty; d[y*W+x] = d[y*W+x]*keep + v*g; } }
}
struct Grade { float expo, knee, maxw, sat_, gamma_, lift, vign, grain, fade, tint[3], frame, bits; int proj; float cx, cy, rad; };
inline float shoulder(float x, uniform float k, uniform float w) { // identity below the knee, then a smooth roll-off reaching 1.0 at w
  float t = max(x - k, 0.f); uniform float s = 1.f - k; float y = k + s*(1.f - sexp(-t/s*1.0f)); return select(x < k, x, y);
}
inline float lin2srgb(float c) { c = max(c, 0.f); return select(c < 0.0031308f, 12.92f*c, 1.055f*pow(c, 0.41666667f) - 0.055f); }
inline void grade_px(const uniform Grade * uniform g, float x, float y, float r, float gg, float b, float &or_, float &og, float &ob) {
  float dx = x-g->cx, dy = y-g->cy; float v = 1; if (g->proj == 0) { float q = (dx*dx+dy*dy)/(g->rad*g->rad); v = 1.f - g->vign*q*q; }
  r *= g->expo*v*g->tint[0]*g->fade; gg *= g->expo*v*g->tint[1]*g->fade; b *= g->expo*v*g->tint[2]*g->fade;
  float l = 0.2126f*r+0.7152f*gg+0.0722f*b; r = max(l+(r-l)*g->sat_,0.f); gg = max(l+(gg-l)*g->sat_,0.f); b = max(l+(b-l)*g->sat_,0.f);
  // highlights desaturate gently towards white, as on film
  float mx = max(r,max(gg,b)); float hd = sstep(1.0f, 6.0f, mx)*0.65f; r += (mx-r)*hd; gg += (mx-gg)*hd; b += (mx-b)*hd;
  r = shoulder(r,g->knee,g->maxw); gg = shoulder(gg,g->knee,g->maxw); b = shoulder(b,g->knee,g->maxw);
  r = lin2srgb(r); gg = lin2srgb(gg); b = lin2srgb(b);
  unsigned int s = (unsigned int)((int)x*1973 + (int)y*9277 + (int)(g->frame*26699.f)) | 1; xs(s); xs(s); float n1 = rnd(s), n2 = rnd(s), n3 = rnd(s); float tri = n1+n2-1.f;
  float lm = 0.3f*r+0.6f*gg+0.1f*b; float gr = tri*g->grain*(0.35f + 0.65f*sstep(0.f,0.25f,lm)*(1-0.6f*lm)); 
  float di = 1.f/g->bits; or_ = r + gr + tri*di; og = gg + gr + (n2+n3-1.f)*di; ob = b + gr + (n3+n1-1.f)*di;
  float mk = 1; if (g->proj == 1) mk = sat(g->rad - sqrt(dx*dx+dy*dy) + 0.5f); 
  or_ = sat(or_)*mk; og = sat(og)*mk; ob = sat(ob)*mk;
}
export void to_rgb8(const uniform Grade * uniform g, const uniform float R[], const uniform float G[], const uniform float B[], uniform unsigned int8 out[], uniform int W, uniform int y0, uniform int y1) {
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... W) { float r,gg,b; int i = y*W+x; grade_px(g, x+0.5f, y+0.5f, R[i],G[i],B[i], r,gg,b);
    #pragma ignore warning(perf)
    out[3*i] = (unsigned int8)(int)(r*255.f+0.5f);
    #pragma ignore warning(perf)
    out[3*i+1] = (unsigned int8)(int)(gg*255.f+0.5f);
    #pragma ignore warning(perf)
    out[3*i+2] = (unsigned int8)(int)(b*255.f+0.5f); }
}
// BT.709 limited-range 10-bit 4:2:0, two rows at a time. rows y0,y1 are even
export void to_yuv10(const uniform Grade * uniform g, const uniform float R[], const uniform float G[], const uniform float B[], uniform unsigned int16 Y[], uniform unsigned int16 U[], uniform unsigned int16 V[], uniform float tu[], uniform float tv[], uniform int W, uniform int y0, uniform int y1) {
  for (uniform int y = y0; y < y1; y += 2) {
    for (uniform int k = 0; k < 2; k++) foreach (x = 0 ... W) { float r,gg,b; int i = (y+k)*W+x; grade_px(g, x+0.5f, y+k+0.5f, R[i],G[i],B[i], r,gg,b);
      float l = 0.2126f*r+0.7152f*gg+0.0722f*b; Y[i] = (unsigned int16)(int)(64.5f + 876.f*l); tu[k*W+x] = (b-l)*(1.f/1.8556f); tv[k*W+x] = (r-l)*(1.f/1.5748f); }
    uniform int cw = W/2; foreach (x = 0 ... cw) { float u = 0.25f*(tu[2*x]+tu[2*x+1]+tu[W+2*x]+tu[W+2*x+1]), v = 0.25f*(tv[2*x]+tv[2*x+1]+tv[W+2*x]+tv[W+2*x+1]);
      U[(y/2)*cw+x] = (unsigned int16)(int)(512.5f+896.f*u); V[(y/2)*cw+x] = (unsigned int16)(int)(512.5f+896.f*v); }
  }
}
