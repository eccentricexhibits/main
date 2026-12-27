#include "common.isph"
// A planet crossing its star: boiling, limb-darkened surface, corona, and starlight filtered through the planet's air.
struct Transit { float C[3]; float as; float ax[3]; float ap; float ay[3]; float t; float P[3]; float H; float col[3]; float I; float tau[3]; float corona; float scat[3]; float gran; float night[3]; float spots; float dim; float fwdw; float pad[2]; };
struct Cell { float edge, lit; };
inline float wave(float p) { p -= floor(p); p = 2.f*p-1.f; return 4.f*p*(1.f-abs(p)); } // a cheap sine, p in turns
static noinline Cell cells(float x, float y, float z, uniform float t) { // convection cells: distance to the wall between the two nearest of many slowly wandering centres, and how brightly the nearest one glows just now
  float fx = floor(x), fy = floor(y), fz = floor(z); int ix = (int)fx, iy = (int)fy, iz = (int)fz; x -= fx; y -= fy; z -= fz; float f1 = 9.f, f2 = 9.f, b = 0.f;
  for (uniform int k = -1; k <= 1; k++) for (uniform int j = -1; j <= 1; j++) for (uniform int i = -1; i <= 1; i++) {
    unsigned int h = hash3(ix+i, iy+j, iz+k); float r0 = (float)(int)(h & 1023)*(1.f/1024.f), r1 = (float)(int)((h>>10) & 1023)*(1.f/1024.f), r2 = (float)(int)((h>>20) & 1023)*(1.f/1024.f);
    float dx = i + .5f + .40f*wave(r0 + t*.031f) - x, dy = j + .5f + .40f*wave(r1 + t*.027f) - y, dz = k + .5f + .40f*wave(r2 - t*.029f) - z; float d = dx*dx + dy*dy + dz*dz; float l = wave(r0 + r1*7.f + t*(.05f+.05f*r2));
    b = select(d < f1, l, b); f2 = select(d < f1, f1, min(f2, d)); f1 = min(f1, d);
  }
  Cell c; c.edge = sqrt(f2) - sqrt(f1); c.lit = b; return c;
}
static noinline float granules(float x, float y, float z, uniform float t, float fine) { // hot gas wells up in bright cells and sinks again in the narrow dark lanes between them; fine: how much of the smallest pattern the pixels can still show
  float n = noise3(x*13.f, y*13.f, z*13.f+t*.05f), wx = noise3(x*31.f, y*31.f, z*31.f+t*.10f), wy = noise3(x*31.f+7.7f, y*31.f, z*31.f-t*.10f); x += wx*.011f; y += wy*.011f;
  Cell a = cells(x*86.f, y*86.f, z*86.f, t), b = cells(x*197.f+3.3f, y*197.f, z*197.f, t*1.5f); float la = 1.f-sstep(-.06f, .46f, a.edge), lb = 1.f-sstep(-.04f, .40f, b.edge);
  return .14f + .17f*n + .20f*a.lit*(1.f-la) - .44f*la*(1.f+.4f*n) + fine*(.05f*b.lit*(1.f-lb) - .07f*lb + .02f);
}
export void transit_rows(const uniform Cam * uniform c, const uniform Transit * uniform S, uniform float R[], uniform float G[], uniform float B[], uniform int y0, uniform int y1) {
  uniform float3 C = umk3(S->C[0],S->C[1],S->C[2]), X = umk3(S->ax[0],S->ax[1],S->ax[2]), Y = umk3(S->ay[0],S->ay[1],S->ay[2]), P = umk3(S->P[0],S->P[1],S->P[2]);
  uniform float is = 1.f/sin(S->as), ip = 1.f/(2.f*sin(S->ap*0.5f));
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... c->W) {
    float3 d; float m; cam_ray(c, x+0.5f, y+0.5f, d, m);
    cif (m > 0) {
      uniform int o = y*c->W; float pix = cam_pix(c, x+0.5f, y+0.5f); float cz = dot3(d,(float3)C), sx = dot3(d,(float3)X)*is, sy = dot3(d,(float3)Y)*is; float r = sqrt(sx*sx+sy*sy); r = select(cz > 0, r, 9.f);
      float3 e = mk3(d.x-P.x, d.y-P.y, d.z-P.z); float rp = sqrt(dot3(e,e))*ip; float h = max(rp-1.f, 0.f)/S->H; float pc = sat((rp-1.f)/(pix*ip)+0.5f); // planet coverage
      float3 star = {0,0,0}; float cov = sat((1.f-r)/(pix*is)+0.5f);
      cif (cov > 0) {
        float rr = min(r, .9995f); float mu = sqrt(1.f-rr*rr); float q = 1.f-mu; float g = granules(sx, sy, mu, S->t, sat(1.6f-pix*is*197.f*.9f))*S->gran*(.35f+.65f*mu); float w = noise3(sx*2.6f+4.3f, sy*3.4f, mu*2.6f+S->t*.012f)+.45f*noise3(sx*7.f, sy*7.f+2.2f, mu*7.f); float ed = w + .035f*noise3(sx*60.f, sy*60.f, mu*60.f); float pen = sstep(.585f, .625f, ed)*S->spots, umb = sstep(.675f, .715f, ed)*S->spots; g *= 1.f-.75f*pen; float sp = .40f*pen*(1.f+.5f*noise3(sx*90.f, sy*90.f, mu*90.f)) + .50f*umb; float fac = sstep(.18f, .55f, w)*(1.f-mu)*.35f;
        float3 l = mk3(1.f-.34f*q-.20f*q*q, 1.f-.50f*q-.26f*q*q, 1.f-.66f*q-.28f*q*q); float v = max(1.f+g+fac-sp, .04f); float tc = v-1.f; star = mk3(S->col[0]*l.x*max(1.f+.72f*tc, .05f), S->col[1]*l.y*max(1.f+1.02f*tc, .035f), S->col[2]*l.z*max(1.f+1.45f*tc, .03f))*(S->I*cov); // hotter gas is whiter, cooler gas redder
      }
      cif (cov < 1.f) { // corona and scattered light outside the disc
        float a = max(acos(clamp(cz,-1.f,1.f))/S->as - 1.f, 0.f); float ir = rsqrt(max(sx*sx+sy*sy,1e-6f)); float n = fbm(sx*ir*2.2f+1.3f, sy*ir*2.2f, a*.5f-S->t*.012f, 4); float ray = max(1.f+1.9f*n, .1f); float k = (sexp(-a*8.f)*.24f*ray + sexp(-a*2.6f)*.055f*(.45f+.55f*ray) + sexp(-a*40.f)*.55f)*S->corona*(1.f-cov);
        star = star + mk3(S->col[0]*.95f, S->col[1]*1.02f, S->col[2]*1.15f)*(k*S->I);
      }
      float3 T = mk3(sexp(-S->tau[0]*sexp(-h)), sexp(-S->tau[1]*sexp(-h)), sexp(-S->tau[2]*sexp(-h)));
      float bk = sexp(-max(acos(clamp(cz,-1.f,1.f))/S->as-1.f,0.f)*S->fwdw)*S->I; float3 sc = mk3(S->scat[0]*(1.f-T.x), S->scat[1]*(1.f-T.y), S->scat[2]*(1.f-T.z))*(bk*sexp(-h*.55f)*(1.f-.55f*cov));
      R[o+x] = m*((R[o+x]*(1.f-cov)*S->dim + star.x)*T.x*pc + sc.x*pc + S->night[0]*(1.f-pc)); G[o+x] = m*((G[o+x]*(1.f-cov)*S->dim + star.y)*T.y*pc + sc.y*pc + S->night[1]*(1.f-pc)); B[o+x] = m*((B[o+x]*(1.f-cov)*S->dim + star.z)*T.z*pc + sc.z*pc + S->night[2]*(1.f-pc));
    }
  }
}
