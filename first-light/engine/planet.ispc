#include "common.isph"
// ---- Earth with physically based single-scattering atmosphere (km units, camera at origin) ----
struct Earth {
  float C[3]; float pad0;      // planet centre relative to camera
  float M[9];                  // world -> Earth-fixed rotation (rows)
  float sun[3];
  float sunI, expo, night, airglow, amb;
  float lon0, lon1, lat0, lat1;   // region covered by the hi-res texture (radians)
  float glint, cloudk, mie, hazek;
  float moon[3]; float moonI;
  int steps, has_night, has_cloud, has_region;
  float cloud_rot, bump; float veil, pad1;
  float r2[4];   // lon0, lat0, lon1, lat1 of a second, wider region (has_region == 3; its texture travels in the night slot)
};
#define RG 6371.f
#define RT 6471.f
// average of a texture along a stretched footprint (du, dv): city lights seen almost edge-on stay calm
static noinline RGBA tex_long(const uniform Tex * uniform T, float u, float v, float du, float dv, float wid) {
  RGBA o = {0,0,0,0}; for (uniform int i = 0; i < 8; i++) { uniform float k = (i+0.5f)/8 - 0.5f; RGBA q = tex_tri(T, u+du*k, v+dv*k, wid); o.r += q.r*0.125f; o.g += q.g*0.125f; o.b += q.b*0.125f; o.a += q.a*0.125f; } return o; }
inline float chap(float X, float h, float c) { // Schueler's Chapman-function approximation
  float s = sqrt(X + h);
  float up = s/(s*max(c,0.f)+1.f)*sexp(-h);
  float x0 = sqrt(max(1.f-c*c,0.f))*(X+h);
  float dn = 2.f*sqrt(x0)*sexp(min(X-x0, 20.f)) - s/(1.f - s*min(c,0.f))*sexp(-h);
  return select(c >= 0, up, dn);
}
static const uniform float BR[3] = {5.802e-3f, 13.558e-3f, 33.1e-3f};
static const uniform float BO[3] = {0.650e-3f, 1.881e-3f, 0.085e-3f};
static noinline void sun_trans(float h, float cs, uniform float mie, float &tr, float &tg, float &tb) {
  float r = RG + h; float sn2 = max(1.f - cs*cs, 0.f);
  float odr = 8.f*chap(RG/8.f, h/8.f, cs), odm = 1.2f*chap(RG/1.2f, h/1.2f, cs)*mie;
  float q = r/(RG+25.f); float mf = rsqrt(max(1.f - q*q*sn2, 0.004f)); float oz = 15.f*select(h < 25.f, mf, select(cs < 0, 2.f*mf, 0.f));
  // geometric shadow of the solid Earth, with a soft edge for the solar disc
  float b = r*sqrt(sn2) - RG; float lit = select(cs >= 0, 1.f, sstep(-6.f, 6.f, b));
  tr = lit*sexp(-min(BR[0]*odr + 4.4e-3f*odm + BO[0]*oz, 60.f)); tg = lit*sexp(-min(BR[1]*odr + 4.4e-3f*odm + BO[1]*oz, 60.f)); tb = lit*sexp(-min(BR[2]*odr + 4.4e-3f*odm + BO[2]*oz, 60.f));
}
export void earth_rows(const uniform Cam * uniform c, uniform float R[], uniform float G[], uniform float B[], const uniform Earth * uniform E,
                       const uniform Tex * uniform day, const uniform Tex * uniform region, const uniform Tex * uniform cloud, const uniform Tex * uniform nite,
                       uniform int y0, uniform int y1) {
  uniform float3 C = umk3(E->C[0],E->C[1],E->C[2]); uniform float c2 = dot3(C,C); uniform float3 S = umk3(E->sun[0],E->sun[1],E->sun[2]); uniform float3 MS = umk3(E->moon[0],E->moon[1],E->moon[2]);
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... c->W) {
    float3 d; float m; cam_ray(c, x+0.5f, y+0.5f, d, m);
    float b = dot3(d, C); float dd = c2 - b*b;   // squared closest approach
    cif (m > 0 && dd < (RT+30.f)*(RT+30.f) && (b > 0 || c2 < RT*RT)) {
      float pix = cam_pix(c, x+0.5f, y+0.5f);
      float cr=0, cg=0, cb=0; // surface colour
      float disc = RG*RG - dd; float ta = sqrt(max((RT*RT) - dd, 0.f)); float t0 = max(b - ta, 0.f), t1 = b + ta;
      float near = b - sqrt(max(disc, 0.f)); 
      // antialiased solid edge
      float edge = sat((RG - sqrt(max(dd,0.f))) / max(pix*b, 1e-3f) + 0.5f);
      bool hit = edge > 0.f && near > 0; float mu0 = 0;
      cif (hit) {
        t1 = select(disc > 0, near, b);
        float3 P = d*t1 - (float3)C; float3 N = norm3(P);
        float3 q = mk3(E->M[0]*N.x+E->M[1]*N.y+E->M[2]*N.z, E->M[3]*N.x+E->M[4]*N.y+E->M[5]*N.z, E->M[6]*N.x+E->M[7]*N.y+E->M[8]*N.z);
        float lon = satan2(q.y, q.x), lat = asin(clamp(q.z,-1.f,1.f));
        float mu = max(-dot3(N,d), 0.02f); mu0 = mu; float foot = pix*t1/RG;             // radians on the ground
        float aniso = foot/sqrt(mu);                                       // compromise between blur and shimmer
        float rin = 0; RGBA s = {0,0,0,0};
        if (E->has_region == 1 || E->has_region == 3) {
          float ru = (lon - E->lon0)/(E->lon1 - E->lon0), rv = (E->lat1 - lat)/(E->lat1 - E->lat0);
          rin = sstep(0.f, 0.03f, ru)*sstep(0.f, 0.03f, 1-ru)*sstep(0.f, 0.03f, rv)*sstep(0.f, 0.03f, 1-rv);
          cif (rin > 0) s = tex_tri(region, ru, rv, aniso*region->w/(E->lon1 - E->lon0));
        }
        float uu = lon/TWOPI + 0.5f, vv = 0.5f - lat/PI; float cl = 0;
        cif (rin < 1) {
          RGBA g = tex_tri(day, uu, vv, aniso*day->w/TWOPI);
          if (E->has_region == 3) { float ru = (lon - E->r2[0])/(E->r2[2] - E->r2[0]), rv = (E->r2[3] - lat)/(E->r2[3] - E->r2[1]); float rk = sstep(0.f, 0.04f, ru)*sstep(0.f, 0.04f, 1-ru)*sstep(0.f, 0.04f, rv)*sstep(0.f, 0.04f, 1-rv); cif (rk > 0) { RGBA h = tex_tri(nite, ru, rv, aniso*nite->w/(E->r2[2] - E->r2[0])); g.r += (h.r-g.r)*rk; g.g += (h.g-g.g)*rk; g.b += (h.b-g.b)*rk; } }
          if (E->has_cloud) { float cu = uu + E->cloud_rot; cu -= floor(cu); RGBA k = tex_tri(cloud, cu, vv, aniso*cloud->w/TWOPI); cl = sat(k.r*E->cloudk);
             // cheap cloud shadow
             g.r = g.r*(1-cl) + cl*0.88f; g.g = g.g*(1-cl) + cl*0.90f; g.b = g.b*(1-cl) + cl*0.93f; }
          s.r = g.r + (s.r-g.r)*rin; s.g = g.g + (s.g-g.g)*rin; s.b = g.b + (s.b-g.b)*rin; s.a = g.a + (s.a-g.a)*rin;
        }
        float lum = 0.3f*s.r+0.6f*s.g+0.1f*s.b; float mn = min(s.r,min(s.g,s.b)); float whit = sstep(0.10f, 0.45f, mn); cl = max(cl, whit);
        float cs = dot3(N,S); float str,stg,stb; sun_trans(0.f, cs, E->mie, str,stg,stb);
        float nd = max(cs, 0.f); 
        // soft relief on clouds, taken from the local brightness gradient towards the sun
        float day_k = E->sunI*nd/PI; float skyamb = E->sunI*0.045f*sstep(-0.12f, 0.35f, cs);
        cr = s.r*(day_k*str + skyamb*0.55f); cg = s.g*(day_k*stg + skyamb*0.85f); cb = s.b*(day_k*stb + skyamb*1.35f);
        // sun glint on open water
        float3 H = norm3((float3)S - d); float nh = max(dot3(N,H),0.f); float water = (1-cl)*sstep(0.02f,-0.015f, s.r - s.b*0.85f);
        float a2 = 0.022f; float den = nh*nh*(a2-1)+1; float D = a2/(PI*den*den); float F = 0.02f + 0.98f*spow(1-max(dot3(H,(float3)S),0.f),5.f);
        float gl = E->glint*E->sunI*water*D*F*0.25f/max(mu,0.12f)*sstep(0.f,0.08f,cs); cr += gl*str; cg += gl*stg; cb += gl*stb;
        // moonlight
        float ml = E->moonI*max(dot3(N,(float3)MS),0.f)/PI; cr += s.r*ml*0.80f; cg += s.g*ml*0.92f; cb += s.b*ml*1.15f;
        if (E->has_night) {
          float m2 = max(mu, 0.05f), Lf = foot/m2; float3 tw = norm3(d - N*dot3(d,N)); float3 tq = mk3(E->M[0]*tw.x+E->M[1]*tw.y+E->M[2]*tw.z, E->M[3]*tw.x+E->M[4]*tw.y+E->M[5]*tw.z, E->M[6]*tw.x+E->M[7]*tw.y+E->M[8]*tw.z);
          float sl, cl2, sb, cb_; sincos(lon, &sl, &cl2); sincos(lat, &sb, &cb_); float dlo = Lf*(tq.y*cl2 - tq.x*sl)/max(cb_, 0.1f), dla = Lf*(tq.z*cb_ - sb*(tq.x*cl2+tq.y*sl)); float wd = max(foot, Lf*0.125f)*1.15f;
          RGBA nl = tex_long(nite, uu, vv, dlo/TWOPI, -dla/PI, wd*nite->w/TWOPI);
          if (E->has_region == 2) { float ru = (lon - E->lon0)/(E->lon1 - E->lon0), rv = (E->lat1 - lat)/(E->lat1 - E->lat0); float rk = sstep(0.f, 0.03f, ru)*sstep(0.f, 0.03f, 1-ru)*sstep(0.f, 0.03f, rv)*sstep(0.f, 0.03f, 1-rv);
            cif (rk > 0) { RGBA q2 = tex_long(region, ru, rv, dlo/(E->lon1 - E->lon0), -dla/(E->lat1 - E->lat0), wd*region->w/(E->lon1 - E->lon0)); nl.r += (q2.r-nl.r)*rk; nl.g += (q2.g-nl.g)*rk; nl.b += (q2.b-nl.b)*rk; } } float nk = E->night*sstep(0.02f,-0.16f, cs)*(1 - 0.0f*cl); cr += nl.r*nk; cg += nl.g*nk; cb += nl.b*nk; }
      }
      // atmosphere: single scattering along the view ray
      float ir=0, ig=0, ib=0, odr=0, odm=0, odz=0; float ct = dot3(d,(float3)S); float pr = 3.f/(16.f*PI)*(1+ct*ct);
      float gm=0.78f, g2=gm*gm; float pmm = 3.f/(8.f*PI)*((1-g2)*(1+ct*ct))/((2+g2)*pow(max(1+g2-2*gm*ct,1e-4f),1.5f));
      float len = max(t1 - t0, 0.f); float jit = ign((float)x, (float)y, 0.f);
      cif (dd < RT*RT) {
        for (uniform int i = 0; i < E->steps; i++) {
          uniform float ns = E->steps; float a0 = i/ns, a1 = (i+1)/ns;
          // limb rays: cluster samples round the tangent point; ground rays: cluster near the ground
          float f0 = select(hit, 1-(1-a0)*(1-a0), 0.5f+0.5f*(2*a0-1)*abs(2*a0-1)), f1 = select(hit, 1-(1-a1)*(1-a1), 0.5f+0.5f*(2*a1-1)*abs(2*a1-1));
          float dt = (f1-f0)*len; float t = t0 + (f0 + (f1-f0)*(0.3f+0.4f*jit))*len;
          float3 P = d*t - (float3)C; float r = sqrt(dot3(P,P)); float h = max(r - RG, 0.f); float cs = dot3(P,(float3)S)/r;
          float rr = sexp(-h/8.f), rm = sexp(-h/1.2f)*E->mie, rz = max(0.f, 1-abs(h-25.f)/15.f);
          float dr = rr*dt, dm = rm*dt, dz = rz*dt; odr += dr*0.5f; odm += dm*0.5f; odz += dz*0.5f;
          float tr,tg,tb; sun_trans(h, cs, E->mie, tr,tg,tb);
          float vr = sexp(-(BR[0]*odr + 4.4e-3f*odm + BO[0]*odz)), vg = sexp(-(BR[1]*odr + 4.4e-3f*odm + BO[1]*odz)), vb = sexp(-(BR[2]*odr + 4.4e-3f*odm + BO[2]*odz));
          float mi = 4.0e-3f*dm*pmm; float ms = 0.060f*sstep(-0.10f, 0.45f, cs), mm = 4.0e-3f*dm*ms*0.8f;   // light scattered more than once keeps its blue: whitens the daylight horizon
          ir += tr*vr*(BR[0]*dr*pr + mi) + vr*(BR[0]*dr*ms*0.62f + mm*0.70f); ig += tg*vg*(BR[1]*dr*pr + mi) + vg*(BR[1]*dr*ms*0.88f + mm*0.90f); ib += tb*vb*(BR[2]*dr*pr + mi) + vb*(BR[2]*dr*ms*1.25f + mm*1.15f);
          odr += dr*0.5f; odm += dm*0.5f; odz += dz*0.5f;
        }
        // cheap multiple-scattering lift
        ir *= E->sunI*1.12f; ig *= E->sunI*1.10f; ib *= E->sunI*1.06f;
      }
      float vr = sexp(-(BR[0]*odr + 4.4e-3f*odm + BO[0]*odz)), vg = sexp(-(BR[1]*odr + 4.4e-3f*odm + BO[1]*odz)), vb = sexp(-(BR[2]*odr + 4.4e-3f*odm + BO[2]*odz));
      uniform int o = y*c->W; float bgr = R[o+x], bgg = G[o+x], bgb = B[o+x];
      // night airglow: thin emitting shells (green 557.7 nm at 96 km, faint red-orange below 90 km)
      float ag = 0, ao = 0;
      if (E->airglow > 0) {
        float p = sqrt(max(dd,0.f)); float3 PT = d*b - (float3)C; float nt = sstep(0.03f,-0.20f, dot3(PT,(float3)S)/max(p,1.f)); float two = select(hit,1.f,2.f);
        #define SHELL(h1,h0) ((sqrt(max((RG+h1)*(RG+h1)-dd,0.f)) - sqrt(max((RG+h0)*(RG+h0)-dd,0.f)))*two)
        float path = 0.30f*SHELL(88.f,82.f) + 0.75f*SHELL(94.f,88.f) + 0.62f*SHELL(98.f,94.f) + 0.34f*SHELL(103.f,98.f) + 0.14f*SHELL(110.f,103.f);   // soft-edged layer
        float q = path/520.f; ag = path*E->airglow*nt*1e-3f*(0.12f + 1.25f*q*sqrt(max(q,0.f)));      // seen edge-on it is a bright, thin line; looking down through it, almost nothing
        ao = SHELL(88.f,80.f)*E->airglow*nt*0.10e-3f;
      }
      if (E->veil > 0) { float k = select(hit, 1.f - (1.f - E->veil)*sstep(0.04f, 0.42f, mu0), 1.f); ir *= k; ig *= k; ib *= k; vr = pow(max(vr,1e-4f), k); vg = pow(max(vg,1e-4f), k); vb = pow(max(vb,1e-4f), k); }   // a clearer day: less haze between the camera and the ground
      float e = select(hit, edge, 0.f);
      float sr = bgr*(1-e) + cr*e*E->expo, sg = bgg*(1-e) + cg*e*E->expo, sb = bgb*(1-e) + cb*e*E->expo;
      R[o+x] = m*(sr*vr + ir*E->expo + ag*0.42f + ao*1.0f); G[o+x] = m*(sg*vg + ig*E->expo + ag*1.0f + ao*0.55f); B[o+x] = m*(sb*vb + ib*E->expo + ag*0.45f + ao*0.18f);
    }
  }
}

// ---- airless bodies, gas giants, rings (arbitrary units, camera at origin) ----
struct Body {
  float C[3]; float radius, flat, minn, limb, expo;   // flat = polar/equatorial radius
  float M[9]; float sun[3]; float sunI;
  float amb[3]; float bump;
  float ring0, ring1, ringI, ringT;                   // ring inner/outer radius, brightness, opacity scale
  int has_norm, has_ring, flow, pad;
  float rotu, time, haze, hazew; float hazec[3]; float term;
};
inline float jet(float lat) { // zonal wind profile (Jupiter-like, normalised): alternating jets, fastest at the equator
  float a = lat*57.2958f; return sexp(-(a*a)/50.f) + 0.55f*sexp(-(a-23.f)*(a-23.f)/8.f) - 0.35f*sexp(-(a-17.f)*(a-17.f)/8.f) - 0.45f*sexp(-(a+19.f)*(a+19.f)/9.f) + 0.35f*sexp(-(a+27.f)*(a+27.f)/10.f) + 0.12f*sin(a*0.45f)*sstep(28.f,36.f,abs(a));
}
export void body_rows(const uniform Cam * uniform c, uniform float R[], uniform float G[], uniform float B[], const uniform Body * uniform Q,
                      const uniform Tex * uniform T, const uniform Tex * uniform NT, const uniform Tex * uniform RTx, uniform int y0, uniform int y1) {
  uniform float3 C = umk3(Q->C[0],Q->C[1],Q->C[2]); uniform float3 S = umk3(Q->sun[0],Q->sun[1],Q->sun[2]); uniform float iq = 1.f/Q->flat; uniform float r2 = Q->radius*Q->radius;
  // body frame: centre, sun
  uniform float3 Cb = umk3(dot3(umk3(Q->M[0],Q->M[1],Q->M[2]),C), dot3(umk3(Q->M[3],Q->M[4],Q->M[5]),C), dot3(umk3(Q->M[6],Q->M[7],Q->M[8]),C)*iq);
  uniform float3 Sb0 = umk3(dot3(umk3(Q->M[0],Q->M[1],Q->M[2]),S), dot3(umk3(Q->M[3],Q->M[4],Q->M[5]),S), dot3(umk3(Q->M[6],Q->M[7],Q->M[8]),S));
  uniform float3 Sq = umk3(Sb0.x, Sb0.y, Sb0.z*iq);
  uniform float cb2 = dot3(Cb,Cb);
  for (uniform int y = y0; y < y1; y++) foreach (x = 0 ... c->W) {
    float3 d; float m; cam_ray(c, x+0.5f, y+0.5f, d, m);
    cif (m > 0) {
      float pix = cam_pix(c, x+0.5f, y+0.5f);
      float3 db = mk3(Q->M[0]*d.x+Q->M[1]*d.y+Q->M[2]*d.z, Q->M[3]*d.x+Q->M[4]*d.y+Q->M[5]*d.z, Q->M[6]*d.x+Q->M[7]*d.y+Q->M[8]*d.z);
      float3 dq = mk3(db.x, db.y, db.z*iq); float a = dot3(dq,dq), b = dot3(dq,(float3)Cb); float tca = b/a; float3 cl = dq*tca - (float3)Cb; float dd = dot3(cl,cl);
      uniform int o = y*c->W; float r=R[o+x], g=G[o+x], bl=B[o+x]; float tb = 1e30f; float edge = 0;
      // haze glow just outside the limb
      float dist = sqrt(dd);
      cif (b > 0) edge = sat((Q->radius - dist)/max(pix*tca,1e-6f*Q->radius) + 0.5f);
      cif (edge > 0) {
        float th = sqrt(max(r2 - dd,0.f)/a); tb = tca - th; float3 P = dq*tb - (float3)Cb; // scaled body space
        float3 pu = P*(1.f/Q->radius); float lon = satan2(pu.y,pu.x), lat = asin(clamp(pu.z,-1.f,1.f)); // planetographic difference ignored
        float3 N = norm3(mk3(P.x,P.y,P.z*iq));
        float uu = lon/TWOPI + 0.5f + Q->rotu, vv = 0.5f - lat/PI; if (Q->flow) uu += jet(lat)*Q->time; uu -= floor(uu);
        float mu = max(-dot3(N,db),0.f); float fp = pix*tb/Q->radius/sqrt(max(mu,0.05f))*T->w/TWOPI/max(cos(lat),0.15f);
        RGBA s;
        if (Q->flow) { // advected small-scale detail so the cloud deck stays crisp close up
          float3 w = pu*38.f; float n1 = noise3(w.x+Q->time*30.f, w.y, w.z*2.2f), n2 = noise3(w.x*2.7f+9.f, w.y*2.7f+Q->time*50.f, w.z*6.f);
          float ua = uu + 0.0006f*n1 + 0.0003f*n2; ua -= floor(ua); s = tex_tri(T, ua, sat(vv + 0.0005f*n2), fp); float k = 1 + 0.10f*n2 + 0.06f*noise3(w.x*7.f,w.y*7.f,w.z*20.f); s.r*=k; s.g*=k; s.b*=k;
        } else s = tex_tri(T, uu, vv, fp);
        if (Q->has_norm) { // slope map: east and north gradients
          RGBA n = tex_tri(NT, uu, vv, fp*NT->w/T->w); float gx = (n.r-0.5f)*Q->bump, gy = (n.g-0.5f)*Q->bump;
          float3 east = mk3(-sin(lon), cos(lon), 0), north = cross3(N, east); N = norm3(N - east*gx - north*gy);
        }
        float nl = dot3(N,(float3)Sb0); float geo = dot3(norm3(mk3(P.x,P.y,P.z*iq)),(float3)Sb0); 
        float k = sat(nl)*sstep(-0.02f, Q->term, geo); if (Q->minn > 0) k = spow(sat(nl), Q->minn)*spow(max(mu,1e-3f), Q->minn-1.f)*sstep(-0.05f,0.12f,geo)*sat(nl*20+1);
        float sh = 1;
        if (Q->has_ring) { // ring shadow on the globe
          float3 Pb = mk3(P.x,P.y,P.z*Q->flat); float ts = -Pb.z/select(abs(Sb0.z)<1e-5f,1e-5f,Sb0.z); float rx = Pb.x+Sb0.x*ts, ry = Pb.y+Sb0.y*ts; float rr = sqrt(rx*rx+ry*ry);
          float ru = (rr-Q->ring0)/(Q->ring1-Q->ring0); cif (ts > 0 && ru > 0 && ru < 1) { RGBA q = tex_bilin(RTx, ru, 0.5f, 2); sh = 1 - 0.92f*sat(q.a*Q->ringT); }
        }
        float lk = 1 - Q->limb*(1-mu)*(1-mu); k *= Q->sunI*sh*lk;
        float hz = Q->haze*spow(sat(1-mu)+1e-6f, 3.f)*sat(geo*1.5f+0.1f)*Q->sunI*sh;
        float rr = s.r*(k + Q->amb[0]) + hz*Q->hazec[0], gg = s.g*(k + Q->amb[1]) + hz*Q->hazec[1], bb = s.b*(k + Q->amb[2]) + hz*Q->hazec[2];
        r = r*(1-edge) + rr*edge*Q->expo; g = g*(1-edge) + gg*edge*Q->expo; bl = bl*(1-edge) + bb*edge*Q->expo;
      }
      if (Q->haze > 0) cif (b > 0 && edge < 1) { float alt = (dist - Q->radius)/Q->radius; float3 PT = norm3(cl); float geo = dot3(PT,(float3)Sb0); float hz = Q->haze*sexp(-max(alt,0.f)/Q->hazew)*sat(geo+0.25f)*Q->sunI*Q->expo*(1-edge); r += hz*Q->hazec[0]; g += hz*Q->hazec[1]; bl += hz*Q->hazec[2]; }
      if (Q->has_ring) {
        uniform float3 Cr = umk3(Cb.x,Cb.y,Cb.z*Q->flat); float t = Cr.z/select(abs(db.z)<1e-6f,1e-6f,db.z);
        cif (t > 0 && (t < tb || edge < 1)) {
          float3 P = db*t - (float3)Cr; float rr = sqrt(P.x*P.x+P.y*P.y); float ru = (rr-Q->ring0)/(Q->ring1-Q->ring0);
          cif (ru > 0 && ru < 1) {
            float cosr = abs(db.z); float fp = pix*t/max(cosr,0.02f)*abs((P.x*db.x+P.y*db.y)/max(rr,1e-6f)) + pix*t; fp = fp/(Q->ring1-Q->ring0)*RTx->w;
            float l = clamp(log(max(fp,1e-3f))*1.442695f, 0.f, (uniform float)(RTx->nlev-1)); int l0=(int)l; float lt=l-l0; RGBA q0=tex_bilin(RTx,ru,0.5f,l0), q1=tex_bilin(RTx,ru,0.5f,min(l0+1,RTx->nlev-1));
            RGBA q; q.r=q0.r+(q1.r-q0.r)*lt; q.g=q0.g+(q1.g-q0.g)*lt; q.b=q0.b+(q1.b-q0.b)*lt; q.a=q0.a+(q1.a-q0.a)*lt;
            // planet's shadow on the rings
            float3 pq = mk3(P.x,P.y,P.z*iq); float bs = dot3(pq,(float3)Sq), as_ = dot3((float3)Sq,(float3)Sq); float3 ca = pq - (float3)Sq*(bs/as_); float ds = sqrt(dot3(ca,ca)); float sh = select(bs < 0, sstep(-0.004f,0.012f,(ds-Q->radius)/Q->radius), 1.f);
            float al = 1 - pow(max(1 - sat(q.a*Q->ringT), 1e-3f), min(0.55f/max(cosr,0.03f), 6.f)); al = sat(al);
            bool lit = (Sb0.z > 0) != (db.z > 0); float br = Q->ringI*Q->sunI*sh*select(lit, 1.f, 0.35f*(1-al*0.7f));
            float grain = 1 + 0.05f*noise3(rr*0.02f, satan2(P.y,P.x)*60.f, 0.f); 
            float vis = select(t < tb, 1.f, 1-edge); float aa = al*vis;
            r = r*(1-aa) + q.r*br*aa*grain*Q->expo; g = g*(1-aa) + q.g*br*aa*grain*Q->expo; bl = bl*(1-aa) + q.b*br*aa*grain*Q->expo;
          }
        }
      }
      R[o+x]=r*m; G[o+x]=g*m; B[o+x]=bl*m;
    }
  }
}
