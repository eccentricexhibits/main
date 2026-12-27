// Threaded C API over the ISPC kernels: rows/tiles in parallel, Embree scene management, point and sprite splatting, bloom.
#include <embree4/rtcore.h>
#include <omp.h>
#include <vector>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <algorithm>
#include <atomic>
#include <immintrin.h>
// Numbers too small to matter (below 1e-38) count as zero: working them out exactly took up to half of the time, without changing one pixel.
// The switch belongs to each thread; OpenMP's threads take it over from the thread that loads this library.
__attribute__((constructor)) static void tiny_is_zero() { _mm_setcsr(_mm_getcsr() | 0x8040); }
struct Cam { int W, H, proj, pad; float cx, cy, f, rad; float right[3], up[3], fwd[3]; };
struct Tex; struct Shell; struct Earth; struct Body; struct Grade; struct Geo; struct World;
struct Sprite { float c[3]; float ex[3]; float ey[3]; float u0,v0,u1,v1; float rgb[3]; float alpha; };
extern "C" {
void sky_rows(const Cam*, float*, float*, float*, const Tex*, const float*, float, float, int, int);
void earth_rows(const Cam*, float*, float*, float*, const Earth*, const Tex*, const Tex*, const Tex*, const Tex*, int, int);
void cloud_rows(const Cam*, const struct Cloud*, const uint32_t*, float*, float*, float*, int, int);
void transit_rows(const Cam*, const struct Transit*, float*, float*, float*, int, int);
void hole_rows(const Cam*, const struct Hole*, const Tex*, float*, float*, float*, int, int);
void body_rows(const Cam*, float*, float*, float*, const Body*, const Tex*, const Tex*, const Tex*, int, int);
void shell_rows(const Cam*, float*, float*, float*, const Shell*, const Tex*, const Tex*, int, int);
void wrap_rows(const Cam*, const struct Wrap*, const Tex*, float*, float*, float*, int, int);
void down2(const float*, float*, int, int, int, int); void blurh(const float*, float*, int, int, int, int); void blurv(const float*, float*, int, int, int, int);
void upadd(const float*, int, int, float*, int, int, float, float, int, int);
void to_rgb8(const Grade*, const float*, const float*, const float*, uint8_t*, int, int, int);
void to_yuv10(const Grade*, const float*, const float*, const float*, uint16_t*, uint16_t*, uint16_t*, float*, float*, int, int, int);
int mesh_probe(const Cam*, RTCScene, int, int, int, int, int);
void mesh_tile(const Cam*, RTCScene, const Geo*, const World*, const Tex*, const Tex*, float*, float*, float*, float**, int, int, int, int, float);
void mesh_filter(int, int, float**, float**, float**, int, int, int, int, int, bool, float);
void mesh_resolve(int, float**, float**, float*, float*, float*, int, int, int, int);
void sprite_rect(const Cam*, const Sprite*, const Tex*, float*, float*, float*, int, int, int, int, float, int);
}
#define ROWS(H, step) _Pragma("omp parallel for schedule(dynamic,1)") for (int y0 = 0; y0 < (H); y0 += (step))
static inline bool project(const Cam* c, float x, float y, float z, float& px, float& py, float& ang) {
  float a = c->right[0]*x+c->right[1]*y+c->right[2]*z, b = c->up[0]*x+c->up[1]*y+c->up[2]*z, w = c->fwd[0]*x+c->fwd[1]*y+c->fwd[2]*z;
  if (c->proj == 0) { if (w <= 1e-6f) return false; px = c->cx + c->f*a/w; py = c->cy - c->f*b/w; ang = 0; return true; }
  float s = std::sqrt(a*a+b*b); float th = std::atan2(s, w); ang = th; if (th > 1.62f) return false; float r = th/(float)M_PI_2*c->rad; float k = s > 1e-9f ? r/s : 0; px = c->cx + a*k; py = c->cy - b*k; return true;
}
extern "C" {
void fl_threads(int n) { omp_set_num_threads(n); }
void fl_clear(float* p, long n) { long bs = 1<<18;
#pragma omp parallel for
  for (long i = 0; i < n; i += bs) memset(p+i, 0, sizeof(float)*std::min(bs, n-i)); }
void fl_sky(const Cam* c, float* R, float* G, float* B, const Tex* T, const float* gain, float sat, float flo) { ROWS(c->H, 16) sky_rows(c,R,G,B,T,gain,sat,flo,y0,std::min(y0+16,c->H)); }
void fl_earth(const Cam* c, float* R, float* G, float* B, const Earth* E, const Tex* a, const Tex* b, const Tex* d, const Tex* e) { ROWS(c->H, 8) earth_rows(c,R,G,B,E,a,b,d,e,y0,std::min(y0+8,c->H)); }
void fl_cloud(const Cam* c, float* R, float* G, float* B, const struct Cloud* H, const uint32_t* V) { ROWS(c->H, 8) cloud_rows(c,H,V,R,G,B,y0,std::min(y0+8,c->H)); }
void fl_transit(const Cam* c, float* R, float* G, float* B, const struct Transit* S) { ROWS(c->H, 8) transit_rows(c,S,R,G,B,y0,std::min(y0+8,c->H)); }
void fl_hole(const Cam* c, float* R, float* G, float* B, const struct Hole* H, const Tex* sky) { ROWS(c->H, 8) hole_rows(c,H,sky,R,G,B,y0,std::min(y0+8,c->H)); }
void fl_body(const Cam* c, float* R, float* G, float* B, const Body* E, const Tex* a, const Tex* b, const Tex* d) { ROWS(c->H, 8) body_rows(c,R,G,B,E,a,b,d,y0,std::min(y0+8,c->H)); }

void fl_wrap(const Cam* c, float* R, float* G, float* B, const struct Wrap* S, const Tex* T) { ROWS(c->H, 8) wrap_rows(c,S,T,R,G,B,y0,std::min(y0+8,c->H)); }
void fl_shell(const Cam* c, float* R, float* G, float* B, const Shell* S, const Tex* T, const Tex* D) { ROWS(c->H, 8) shell_rows(c,R,G,B,S,T,D,y0,std::min(y0+8,c->H)); }

// Additive gaussian points. pos: camera-relative positions (or directions); sig: radius in pixels; core/halo split for bright stars.
void fl_points(const Cam* c, float* R, float* G, float* B, long n, const float* pos, const float* rgb, const float* sig, float halo, float gain) {
  std::vector<float> P(3*n); const int W = c->W, H = c->H;
#pragma omp parallel for schedule(static)
  for (long i = 0; i < n; i++) { float px, py, a; if (project(c, pos[3*i], pos[3*i+1], pos[3*i+2], px, py, a) && px > -40 && py > -40 && px < W+40 && py < H+40) { P[3*i] = px; P[3*i+1] = py; P[3*i+2] = 1; } else P[3*i+2] = 0; }
  const int bh = std::max(32, H/64); const int nb = (H + bh - 1)/bh;
#pragma omp parallel for schedule(dynamic,1)
  for (int b = 0; b < nb; b++) { int y0 = b*bh, y1 = std::min(H, y0+bh); float ex[256];
    for (long i = 0; i < n; i++) { if (P[3*i+2] == 0) continue; float py = P[3*i+1]; float s = sig[i]; int rad = std::min((int)std::ceil(s*3.2f), 120); if (py + rad < y0 || py - rad > y1) continue;
      float px = P[3*i]; int ix = (int)std::floor(px), iy = (int)std::floor(py); int xa = std::max(ix-rad, 0), xb = std::min(ix+rad, W-1); int ya = std::max(iy-rad, y0), yb = std::min(iy+rad, y1-1); if (xa > xb || ya > yb) continue;
      float k = 0.5f/(s*s), nrm = gain*k/(float)M_PI; float r = rgb[3*i]*nrm, g = rgb[3*i+1]*nrm, bl = rgb[3*i+2]*nrm; for (int x = xa; x <= xb; x++) { float d = x+0.5f-px; ex[x-xa] = std::exp(-d*d*k); }
      for (int y = ya; y <= yb; y++) { float d = y+0.5f-py; float e = std::exp(-d*d*k); float rr = r*e, gg = g*e, bb = bl*e; float* pr = R+(long)y*W, *pg = G+(long)y*W, *pb = B+(long)y*W; for (int x = xa; x <= xb; x++) { float q = ex[x-xa]; pr[x] += rr*q; pg[x] += gg*q; pb[x] += bb*q; } }
    } }
}
// Textured billboards evaluated exactly per pixel (correct on flat screens and on the dome).
void fl_sprites(const Cam* c, float* R, float* G, float* B, int n, const Sprite* S, const Tex* T, int texw, int soft, float minpx) {
  std::vector<int> bb(4*n); std::vector<float> fp(n); const int W = c->W, H = c->H;
#pragma omp parallel for schedule(dynamic,64)
  for (int i = 0; i < n; i++) { const Sprite& s = S[i]; float dist = std::sqrt(s.c[0]*s.c[0]+s.c[1]*s.c[1]+s.c[2]*s.c[2]); float ha = std::sqrt(s.ex[0]*s.ex[0]+s.ex[1]*s.ex[1]+s.ex[2]*s.ex[2]), hb = std::sqrt(s.ey[0]*s.ey[0]+s.ey[1]*s.ey[1]+s.ey[2]*s.ey[2]);
    float x0=1e9,y0=1e9,x1=-1e9,y1=-1e9; bool any = false, all = true; const int K = 8; for (int a = 0; a <= K; a++) for (int b = 0; b <= K; b++) { float u = 2.f*a/K-1, v = 2.f*b/K-1, px,py,th; if (project(c, s.c[0]+u*s.ex[0]+v*s.ey[0], s.c[1]+u*s.ex[1]+v*s.ey[1], s.c[2]+u*s.ex[2]+v*s.ey[2], px,py,th)) { any = true; x0=std::min(x0,px); x1=std::max(x1,px); y0=std::min(y0,py); y1=std::max(y1,py); } else all = false; }
    if (any && !all) { x0 = y0 = 0; x1 = W; y1 = H; }
    if (!any || std::max(x1-x0, y1-y0) < minpx) { bb[4*i] = 1; bb[4*i+2] = 0; continue; }
    float pad = 2; bb[4*i] = (int)std::floor(std::clamp(x0-pad, 0.f, (float)W)); bb[4*i+1] = (int)std::floor(std::clamp(y0-pad, 0.f, (float)H)); bb[4*i+2] = (int)std::ceil(std::clamp(x1+pad, 0.f, (float)W)); bb[4*i+3] = (int)std::ceil(std::clamp(y1+pad, 0.f, (float)H));
    float pix = c->proj ? (float)M_PI_2/c->rad : 1.f/c->f; float tx = std::fabs(s.u1-s.u0)*texw; fp[i] = tx*pix*dist/(2*std::max(ha, 1e-9f)); (void)hb; }
  const int bh = std::max(16, H/96); const int nb = (H+bh-1)/bh;
#pragma omp parallel for schedule(dynamic,1)
  for (int b = 0; b < nb; b++) { int ya = b*bh, yb = std::min(H, ya+bh); for (int i = 0; i < n; i++) { const int* q = &bb[4*i]; int y0 = std::max(q[1], ya), y1 = std::min(q[3], yb); if (q[0] >= q[2] || y0 >= y1) continue; sprite_rect(c, &S[i], T, R, G, B, q[0], y0, q[2], y1, fp[i], soft); } }
}

// ---- Embree scenes: each object is a rigid group, instanced with its own transform ----
struct Model { RTCDevice dev; RTCScene top; std::vector<RTCScene> sub; std::vector<RTCGeometry> inst; };
static RTCDevice g_dev = nullptr;
Model* fl_model(const float* V, int nv, const int* I, const int* pbase, int nobj, int dynamic) {
  if (!g_dev) g_dev = rtcNewDevice("threads=4"); Model* m = new Model; m->dev = g_dev; m->top = rtcNewScene(g_dev); rtcSetSceneBuildQuality(m->top, RTC_BUILD_QUALITY_HIGH);      // good search trees everywhere: building them costs milliseconds, tracing through poor ones costs seconds a frame
  for (int o = 0; o < nobj; o++) { RTCScene s = rtcNewScene(g_dev); rtcSetSceneBuildQuality(s, RTC_BUILD_QUALITY_HIGH); int np = pbase[o+1]-pbase[o];
    if (np > 0) { RTCGeometry g = rtcNewGeometry(g_dev, RTC_GEOMETRY_TYPE_TRIANGLE); rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, V, 0, 12, nv); rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, I + 3L*pbase[o], 0, 12, np); rtcCommitGeometry(g); rtcAttachGeometry(s, g); rtcReleaseGeometry(g); }
    rtcCommitScene(s); m->sub.push_back(s); RTCGeometry q = rtcNewGeometry(g_dev, RTC_GEOMETRY_TYPE_INSTANCE); rtcSetGeometryInstancedScene(q, s); rtcSetGeometryTimeStepCount(q, 1); rtcCommitGeometry(q); rtcAttachGeometryByID(m->top, q, o); m->inst.push_back(q); }
  rtcCommitScene(m->top); return m;
}
void fl_model_rebuild(Model* m, int o) { RTCGeometry g = rtcGetGeometry(m->sub[o], 0); rtcSetSceneBuildQuality(m->sub[o], RTC_BUILD_QUALITY_MEDIUM); rtcUpdateGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0); rtcCommitGeometry(g); rtcCommitScene(m->sub[o]); }
void fl_model_xf(Model* m, const float* xf, const int* vis) { for (size_t o = 0; o < m->inst.size(); o++) { rtcSetGeometryTransform(m->inst[o], 0, RTC_FORMAT_FLOAT3X4_ROW_MAJOR, xf + 12*o); if (vis[o]) rtcEnableGeometry(m->inst[o]); else rtcDisableGeometry(m->inst[o]); rtcCommitGeometry(m->inst[o]); } rtcCommitScene(m->top); }
static float* Qbuf[17]; static long Qn = 0;
long fl_model_draw(const Cam* c, Model* m, const Geo* g, const World* w, const Tex* sky, const Tex* earth, float* R, float* G, float* B, float expo) {
  const long npx = (long)c->W*c->H; if (npx > Qn) { for (auto& p : Qbuf) { free(p); p = (float*)calloc(npx, 4); } Qn = npx; } float** Q = Qbuf;
  const int T = 16; const int tw = (c->W+T-1)/T, th = (c->H+T-1)/T; std::vector<uint8_t> a(tw*th, 0), b(tw*th, 0);
#pragma omp parallel for schedule(dynamic,2)
  for (int y = 0; y < th; y++) for (int x = 0; x < tw; x++) a[y*tw+x] = mesh_probe(c, m->top, x*T, y*T, std::min(x*T+T, c->W), std::min(y*T+T, c->H), 2);
  std::vector<int> L; for (int y = 0; y < th; y++) for (int x = 0; x < tw; x++) { bool h = false; for (int j = -1; j <= 1 && !h; j++) for (int i = -1; i <= 1; i++) { int X = x+i, Y = y+j; if (X >= 0 && Y >= 0 && X < tw && Y < th && a[Y*tw+X]) { h = true; break; } } if (h) L.push_back(y*tw+x); }
#pragma omp parallel for schedule(dynamic,4)
  for (size_t i = 0; i < L.size(); i++) { int x = L[i]%tw, y = L[i]/tw; mesh_tile(c, m->top, g, w, sky, earth, R, G, B, Q, x*T, y*T, std::min(x*T+T, c->W), std::min(y*T+T, c->H), expo); }
  // smooth the bounced light and the soft shadows, then add them to the picture
  float* A[4] = {Q[0], Q[1], Q[2], Q[6]}; float* D[4] = {Q[13], Q[14], Q[15], Q[16]}; const float pix = c->proj ? (float)M_PI_2/c->rad : 1.f/c->f;
  for (int k = 0; k < 4; k++) {
#pragma omp parallel for schedule(dynamic,8)
    for (size_t i = 0; i < L.size(); i++) { int x = L[i]%tw, y = L[i]/tw; mesh_filter(c->W, c->H, Q, A, D, x*T, y*T, std::min(x*T+T, c->W), std::min(y*T+T, c->H), 1<<k, k < 2, pix); }
    std::swap_ranges(A, A+4, D); }
#pragma omp parallel for schedule(dynamic,8)
  for (size_t i = 0; i < L.size(); i++) { int x = L[i]%tw, y = L[i]/tw; mesh_resolve(c->W, Q, A, R, G, B, x*T, y*T, std::min(x*T+T, c->W), std::min(y*T+T, c->H)); }
  return (long)L.size()*T*T;
}
RTCScene fl_model_scene(Model* m) { return m->top; }

// Bloom: energy-preserving blur pyramid. weights per level; amount = fraction of light scattered.
long fl_bad = 0;        // counted since the program started
long fl_nbad() { return fl_bad; }
void fl_bloom(float** P, int W, int H, int lev, const float* wt, float amount, float thresh) { /* one bad pixel would spread through the glow: replace non-finite and impossibly bright values (over a million) by black, using the bit pattern so fast math cannot skip the test */ long nbad = 0;
  for (int ch = 0; ch < 3; ch++) { unsigned* q = (unsigned*)P[ch]; const long n = (long)W*H;
_Pragma("omp parallel for reduction(+:nbad)")
    for (long i = 0; i < n; i++) { bool b = (q[i] & 0x7fffffffu) > 0x49742400u; nbad += b; q[i] = b ? 0u : q[i]; } }
  fl_bad += nbad;
  for (int ch = 0; ch < 3; ch++) { std::vector<std::vector<float>> S(lev+1); std::vector<int> ws(lev+1), hs(lev+1); ws[0] = W; hs[0] = H; const float* src = P[ch];
    for (int l = 1; l <= lev; l++) { ws[l] = ws[l-1]/2; hs[l] = hs[l-1]/2; S[l].resize((size_t)ws[l]*hs[l]); std::vector<float> t((size_t)ws[l]*hs[l]); const float* s = l == 1 ? src : S[l-1].data();
      ROWS(hs[l], 16) down2(s, S[l].data(), ws[l-1], hs[l-1], y0, std::min(y0+16, hs[l]));
      if (l == 1 && thresh > 0) { float* q = S[1].data(); long n = (long)ws[1]*hs[1];
#pragma omp parallel for simd
        for (long i = 0; i < n; i++) { float v = q[i]; q[i] = v*v/(v+thresh); } }
      ROWS(hs[l], 16) blurh(S[l].data(), t.data(), ws[l], hs[l], y0, std::min(y0+16, hs[l])); ROWS(hs[l], 16) blurv(t.data(), S[l].data(), ws[l], hs[l], y0, std::min(y0+16, hs[l])); }
    for (int l = lev-1; l >= 1; l--) { float g = wt[l]/std::max(wt[l-1], 1e-9f); ROWS(hs[l], 16) upadd(S[l+1].data(), ws[l+1], hs[l+1], S[l].data(), ws[l], hs[l], g, 1.f, y0, std::min(y0+16, hs[l])); }
    ROWS(H, 16) upadd(S[1].data(), ws[1], hs[1], P[ch], W, H, amount*wt[0], 1.f, y0, std::min(y0+16, H)); }
}
void fl_rgb8(const Grade* g, const float* R, const float* G, const float* B, uint8_t* o, int W, int H) { ROWS(H, 16) to_rgb8(g,R,G,B,o,W,y0,std::min(y0+16,H)); }
void fl_yuv10(const Grade* g, const float* R, const float* G, const float* B, uint16_t* Y, uint16_t* U, uint16_t* V, int W, int H) {
#pragma omp parallel
  { std::vector<float> tu(2*W+32), tv(2*W+32);
#pragma omp for schedule(dynamic,1)
    for (int y0 = 0; y0 < H; y0 += 16) to_yuv10(g,R,G,B,Y,U,V,tu.data(),tv.data(),W,y0,std::min(y0+16,H)); } }
// dissolve as the eye sees it: mixes square roots of the light, so that neither picture lingers or snaps off at the ends
void fl_mix(float* a, const float* b, float w, float e, long n){
  #pragma omp parallel for simd schedule(static)
  for (long i=0;i<n;i++){ float x=(1-w)*sqrtf(a[i]>0?a[i]:0.f)+w*sqrtf(b[i]>0?b[i]*e:0.f); a[i]=x*x; } }
void fl_axpy(float* d, const float* s, float a, float b, long n) { // d = d*a + s*b
#pragma omp parallel for simd
  for (long i = 0; i < n; i++) d[i] = d[i]*a + s[i]*b; }
}
