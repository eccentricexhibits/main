// A small analogue-style polyphonic synthesizer for the score: detuned sawtooth/pulse oscillators, a high-pass and a
// four-pole low-pass filter with their own envelope, slow drift, delayed vibrato, glides and swells; plus FM bells and a tape-like ensemble.
#include <cmath>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <omp.h>
static const double PI2 = 6.283185307179586;
struct Note {               // one key press; every field is a float so Python can fill the table directly
  float t, dur, f, vel, gain, pan, width;                 // start, length held (s), pitch (Hz), touch 0..1, level, place, stereo width
  float saw, pulse, sine, noise, sub, pw, pwmd, pwmr;     // oscillator mix, pulse width and its slow modulation
  float det, uni, drift;                                  // detune (cents), voices in unison, random pitch wander (cents)
  float a, d, s, r;                                       // loudness envelope
  float hp, lp, res, env, fa, fd, fs, fr, track, bright;  // filters: high-pass Hz, low-pass Hz, resonance 0..1, envelope depth (octaves), its times, key tracking, touch to brightness (octaves)
  float vib, vibr, vibd;                                  // vibrato depth (cents), rate, delay
  float f0, glide, f1;                                    // slide in from f0 over 'glide' seconds; slide away to f1 over the whole note
  float swell, swellp;                                    // extra loudness and brightness in the middle of the note, and where its peak lies (0..1)
};
static inline double blep(double p, double dp) { if (p < dp) { p /= dp; return p+p-p*p-1; } if (p > 1-dp) { p = (p-1)/dp; return p*p+p+p+1; } return 0; }
struct Rng { uint32_t s; float n() { s ^= s<<13; s ^= s>>17; s ^= s<<5; return (int32_t)s*4.6566129e-10f; } };
static inline double env(double t, double dur, double a, double d, double s, double r) {
  auto up = [&](double x) { if (x < a) { double q = x/a; return q*q*(3-2*q)*.35+.65*(1-std::exp(-3.2*q))/(1-std::exp(-3.2)); } return s+(1-s)*std::exp(-(x-a)/std::max(d, 1e-3)); };
  if (t < dur) return up(t); return up(dur)*std::exp(-(t-dur)/std::max(r*.38, 1e-3)); }
extern "C" void synth_render(const Note* N, int n, double sr, float* L, float* R, long len, uint32_t seed) {
  int nt = omp_get_max_threads(); std::vector<std::vector<float>> BL(nt), BR(nt);
#pragma omp parallel for schedule(dynamic, 4)
  for (int i = 0; i < n; i++) {
    const Note& q = N[i]; int th = omp_get_thread_num(); auto &l = BL[th], &r = BR[th]; if (l.empty()) { l.assign(len, 0.f); r.assign(len, 0.f); }
    long i0 = (long)(q.t*sr), m = (long)((q.dur+q.r*2.6)*sr); if (i0+m > len) m = len-i0; if (m <= 0 || i0 < 0) continue;
    Rng g{seed*7919u+(uint32_t)i*104729u+1u}; for (int k = 0; k < 9; k++) g.n(); int U = std::max(1, (int)q.uni); double ph[8], dt[8], pl[8], pr[8], drp[8], drv[8]; float amp = q.gain*std::pow(q.vel, 1.4f)/std::sqrt((float)U);
    for (int u = 0; u < U; u++) { ph[u] = .5+.5*g.n(); double c = U > 1 ? (2.*u/(U-1)-1) : 0; dt[u] = q.det*c+g.n()*q.det*.12; double p = std::clamp(q.pan+q.width*(U > 1 ? (u%2 ? 1 : -1)*(.4+.6*std::fabs(c)) : 0.), -1., 1.); pl[u] = std::cos((p+1)*PI2/8); pr[u] = std::sin((p+1)*PI2/8); drp[u] = .5+.5*g.n(); drv[u] = .07+.11*(.5+.5*g.n()); }
    double sp = .5+.5*g.n(), subp = .5, vp = .5+.5*g.n(), pwp = .5+.5*g.n(); double z[2][6] = {{0}}, y1[2] = {0, 0}; double k1 = 0, cutk = 0; double gHP = std::tan(M_PI*std::min(q.hp, 18000.f)/sr), kR = 2-1.86*q.res; double g1 = 0, h1 = 0, base = std::log2(q.lp)+q.track*std::log2(q.f/261.6)+q.bright*(q.vel-.6), e = 0, inc[8], rat = 1;
    for (long j = 0; j < m; j++) {
      double t = j/sr;
      if ((j & 15) == 0) {      // control rate: 3 kHz
        double sw = 0; if (q.swell > 0) { double x = std::min(t/std::max((double)q.dur, .01), 1.); x = x < q.swellp ? x/q.swellp : 1-(x-q.swellp)/std::max(1-q.swellp, .001f); sw = x*x*(3-2*x); }
        e = env(t, q.dur, q.a, q.d, q.s, q.r)*(1+q.swell*sw)*amp; double fe = env(t, q.dur, q.fa, q.fd, q.fs, q.fr);
        double cut = std::exp2(std::min(base+q.env*fe+q.swell*.55*sw, 14.2)); g1 = std::tan(M_PI*std::clamp(cut, 20., sr*.46)/sr); h1 = 1/(1+kR*g1+g1*g1);
        double lf = std::log2(q.f); if (q.glide > 0 && q.f0 > 0 && t < q.glide*5) lf += (std::log2(q.f0)-lf)*std::exp(-t/(q.glide*.35)); if (q.f1 > 0) { double x = std::min(t/std::max((double)q.dur, .01), 1.); lf += (std::log2(q.f1)-std::log2(q.f))*x*x*(3-2*x); }
        double v = q.vib/1200.*std::sin(PI2*(vp+q.vibr*t))*std::min(std::max((t-q.vibd)/1.2, 0.), 1.); rat = std::exp2(lf+v)/sr;
        for (int u = 0; u < U; u++) inc[u] = rat*std::exp2((dt[u]+q.drift*std::sin(PI2*(drp[u]+drv[u]*t)))/1200.);
        cutk = q.pw+q.pwmd*std::sin(PI2*(pwp+q.pwmr*t)); }
      double xl = 0, xr = 0;
      for (int u = 0; u < U; u++) { double p = ph[u], d = inc[u], x = 0; if (q.saw > 0) x += q.saw*(2*p-1-blep(p, d)); if (q.pulse > 0) { double p2 = p+1-cutk; p2 -= std::floor(p2); x += q.pulse*((p < cutk ? 1. : -1.)+blep(p, d)-blep(p2, d)); } p += d; if (p >= 1) p -= 1; ph[u] = p; xl += x*pl[u]; xr += x*pr[u]; }
      if (q.noise > 0) { xl += q.noise*g.n(); xr += q.noise*g.n(); }
      if (q.sub > 0) { subp += rat*.5; if (subp >= 1) subp -= 1; double x = q.sub*std::sin(PI2*subp); xl += x*.9; xr += x*.9; }
      double x[2] = {xl, xr};
      for (int c = 0; c < 2; c++) {
        double* w = z[c]; double in = x[c];
        if (gHP > 0) { double h = 1/(1+1.6*gHP+gHP*gHP), hi = (in-(1.6+gHP)*w[4]-w[5])*h, bd = gHP*hi+w[4]; w[4] = gHP*hi+bd; double lo = gHP*bd+w[5]; w[5] = gHP*bd+lo; in = hi; }
        in = std::tanh(in*.55)/.55; double hi = (in-(kR+g1)*w[0]-w[1])*h1, bd = g1*hi+w[0]; w[0] = g1*hi+bd; double lo = g1*bd+w[1]; w[1] = g1*bd+lo;
        double k2 = 1.55, hh = 1/(1+k2*g1+g1*g1), hi2 = (lo-(k2+g1)*w[2]-w[3])*hh, b2 = g1*hi2+w[2]; w[2] = g1*hi2+b2; double l2 = g1*b2+w[3]; w[3] = g1*b2+l2; x[c] = l2; }
      if (q.sine > 0) { sp += rat; if (sp >= 1) sp -= 1; double s = q.sine*std::sin(PI2*sp); x[0] += s; x[1] += s; }
      y1[0] += (e-y1[0])*.02; l[i0+j] += (float)(x[0]*y1[0]); r[i0+j] += (float)(x[1]*y1[0]);
    } (void)k1; }
#pragma omp parallel for
  for (long j = 0; j < len; j++) { float a = 0, b = 0; for (int k = 0; k < nt; k++) if (!BL[k].empty()) { a += BL[k][j]; b += BR[k][j]; } L[j] += a; R[j] += b; }
}
struct Bell { float t, f, vel, pan, dec, idx, ratio, hard, air; };   // struck glass and metal: two FM pairs, slightly detuned left and right
extern "C" void bell_render(const Bell* N, int n, double sr, float* L, float* R, long len) {
  int nt = omp_get_max_threads(); std::vector<std::vector<float>> BL(nt), BR(nt);
#pragma omp parallel for schedule(dynamic, 8)
  for (int i = 0; i < n; i++) {
    const Bell& q = N[i]; int th = omp_get_thread_num(); auto &l = BL[th], &r = BR[th]; if (l.empty()) { l.assign(len, 0.f); r.assign(len, 0.f); }
    long i0 = (long)(q.t*sr), m = (long)(q.dec*5*sr); if (i0+m > len) m = len-i0; if (m <= 0 || i0 < 0) continue; double w = PI2*q.f/sr, gl = std::cos((q.pan+1)*PI2/8), gr = std::sin((q.pan+1)*PI2/8), dk = std::exp(-1/(q.dec*sr)), di = std::exp(-1/(q.dec*.38*sr)), dh = std::exp(-1/(.035*sr)), e = q.vel, x = q.idx*(.5+.8*q.vel), h = q.hard*q.vel; long at = (long)(sr*(.0015+.05*q.air));
    for (long j = 0; j < m; j++) { double p = w*j, on = j < at ? .5-.5*std::cos(M_PI*j/at) : 1; double a = std::sin(p*.99935+x*std::sin(p*q.ratio))*.62+std::sin(p*2.0021+x*.5*std::sin(p*q.ratio*2.003))*.20*e+h*std::sin(p*(q.ratio*4.07)), b = std::sin(p*1.00065+x*std::sin(p*q.ratio*1.0009+.4))*.62+std::sin(p*1.9983+x*.5*std::sin(p*q.ratio*2.001+.9))*.20*e+h*std::sin(p*(q.ratio*4.11)); l[i0+j] += (float)(a*e*on*gl); r[i0+j] += (float)(b*e*on*gr); e *= dk; x *= di; h *= dh; } }
#pragma omp parallel for
  for (long j = 0; j < len; j++) { float a = 0, b = 0; for (int k = 0; k < nt; k++) if (!BL[k].empty()) { a += BL[k][j]; b += BR[k][j]; } L[j] += a; R[j] += b; }
}
// Ensemble: three slowly wandering delay taps on each side, as in the string machines of the 1970s
extern "C" void ensemble(float* L, float* R, long len, double sr, float depth, float rate, float mix) {
  long D = (long)(sr*.05); std::vector<float> a(D, 0.f), b(D, 0.f); long w = 0;
  for (long j = 0; j < len; j++) { a[w] = L[j]; b[w] = R[j]; double t = j/sr; float ol = 0, o2 = 0;
    for (int k = 0; k < 3; k++) for (int c = 0; c < 2; c++) { double ph = PI2*(rate*t+k/3.+c*.21), d = sr*(.0085+.0026*k+depth*.001*(std::sin(ph)+.28*std::sin(ph*8.3+k))); double p = w-d; while (p < 0) p += D; long i = (long)p; double f = p-i; auto& z = c ? b : a; float x = (float)(z[i%D]*(1-f)+z[(i+1)%D]*f); if (c == (k&1)) ol += x*.62f; else o2 += x*.62f; }
    L[j] = L[j]*(1-mix*.5f)+ol*mix*.8f; R[j] = R[j]*(1-mix*.5f)+o2*mix*.8f; w = (w+1)%D; }
}
