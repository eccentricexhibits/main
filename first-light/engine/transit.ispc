#include "common.isph"
// A planet crossing its star: boiling, limb-darkened surface, corona, and starlight filtered through the planet's air.
struct Transit { float C[3]; float as; float ax[3]; float ap; float ay[3]; float t; float P[3]; float H; float col[3]; float I; float tau[3]; float corona; float scat[3]; float gran; float night[3]; float spots; float dim; float fwdw; float pad[2]; };
static noinline float granules(float x, float y, float z, uniform float t) { // bright cells between narrow dark lanes, slowly turning over
  float wx = noise3(x*9.f, y*9.f, z*9.f+t*.10f), wy = noise3(x*9.f+7.7f, y*9.f, z*9.f-t*.10f); x += wx*.030f; y += wy*.030f;
  float a = noise3(x*34.f, y*34.f, z*34.f+t*.32f), b = noise3(x*71.f+3.1f, y*71.f, z*71.f-t*.45f), c = noise3(x*150.f, y*150.f+1.7f, z*150.f+t*.6f);
  float lanes = sexp(-abs(a)*7.5f)*.55f + sexp(-abs(b)*6.5f)*.40f; return a*.30f + b*.22f + c*.16f - lanes*.55f + .22f;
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
        float rr = min(r, .9995f); float mu = sqrt(1.f-rr*rr); float q = 1.f-mu; float g = granules(sx*1.05f, sy*1.05f, mu, S->t)*S->gran*(.35f+.65f*mu); float w = noise3(sx*2.6f+4.3f, sy*3.4f, mu*2.6f+S->t*.012f)+.45f*noise3(sx*7.f, sy*7.f+2.2f, mu*7.f); float sp = sstep(.60f, .74f, w)*S->spots; float fac = sstep(.18f, .55f, w)*(1.f-mu)*.35f;
        float3 l = mk3(1.f-.34f*q-.20f*q*q, 1.f-.50f*q-.26f*q*q, 1.f-.66f*q-.28f*q*q); float v = max(1.f+g+fac-.75f*sp, .04f); star = mk3(S->col[0]*l.x*v, S->col[1]*l.y*v*(1.f+.10f*g), S->col[2]*l.z*v*(1.f+.22f*g))*(S->I*cov);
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
