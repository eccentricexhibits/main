/* Offline renderer for setBfree: reads timed events, writes stereo float32.
   Links against setBfree (https://github.com/pantherb/setBfree), so this file is GPL-2.0-or-later like setBfree itself. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <strings.h>
#include "global_inst.h"
#include "cfgParser.h"
#include "state.h"
double SampleRateD = 48000.0;
const ConfigDoc* mainDoc (void) { return NULL; }
int mainConfig (ConfigContext* cfg) { return 0; }
typedef struct { double t; char k; int a,b,c; char name[64]; } Ev;
int main (int argc, char** argv) {
  if (argc < 4) return 1;
  FILE* f = fopen (argv[1], "r"); FILE* o = fopen (argv[2], "wb"); double dur = atof (argv[3]);
  struct b_instance I; memset (&I, 0, sizeof I);
  I.state = allocRunningConfig (); I.progs = allocProgs (); I.reverb = allocReverb (); I.whirl = allocWhirl ();
  I.midicfg = allocMidiCfg (I.state); I.synth = allocTonegen (); I.preamp = allocPreamp ();
  initControllerTable (I.midicfg); midiPrimeControllerMapping (I.midicfg);
  size_t n = 0, cap = 1024; Ev* ev = malloc (cap * sizeof (Ev)); char line[256];
  while (fgets (line, sizeof line, f)) {
    if (line[0] == 'K') { char k[96], v[96]; if (sscanf (line, "K %95s %95s", k, v) == 2) evaluateConfigKeyValue (&I, k, v); continue; }
    if (n == cap) { cap *= 2; ev = realloc (ev, cap * sizeof (Ev)); }
    Ev* e = &ev[n]; memset (e, 0, sizeof *e); e->k = line[0];
    if (e->k == 'N') { if (sscanf (line, "N %lf %d %d %d", &e->t, &e->a, &e->b, &e->c) == 4) n++; }
    else if (e->k == 'F') { if (sscanf (line, "F %lf %d %d", &e->t, &e->a, &e->b) == 3) n++; }
    else if (e->k == 'C') { if (sscanf (line, "C %lf %63s %d", &e->t, e->name, &e->a) == 3) n++; }
  }
  initToneGenerator (I.synth, I.midicfg); initVibrato (I.synth, I.midicfg); initPreamp (I.preamp, I.midicfg);
  initReverb (I.reverb, I.midicfg, SampleRateD); initWhirl (I.whirl, I.midicfg, SampleRateD);
  initRunningConfig (I.state, I.midicfg); initMidiTables (I.midicfg);
  unsigned int dp[9] = {8,8,8,0,0,0,0,0,0}; setDrawBars (&I, 0, dp);
  float A[BUFFER_SIZE_SAMPLES], B[BUFFER_SIZE_SAMPLES], C[BUFFER_SIZE_SAMPLES], D0[BUFFER_SIZE_SAMPLES], D1[BUFFER_SIZE_SAMPLES], L[BUFFER_SIZE_SAMPLES], R[BUFFER_SIZE_SAMPLES], X[2*BUFFER_SIZE_SAMPLES];
  long total = (long)(dur * SampleRateD); size_t k = 0;
  for (long s = 0; s < total; s += BUFFER_SIZE_SAMPLES) {
    double t1 = (s + BUFFER_SIZE_SAMPLES/2) / SampleRateD; int sent = 0;
    while (k < n && ev[k].t <= t1 && sent < 40) {
      Ev* e = &ev[k++]; uint8_t m[3]; sent++;
      if (e->k == 'N') { m[0] = 0x90 | (e->a & 15); m[1] = e->b; m[2] = e->c; parse_raw_midi_data (&I, m, 3); }
      else if (e->k == 'F') { m[0] = 0x80 | (e->a & 15); m[1] = e->b; m[2] = 0; parse_raw_midi_data (&I, m, 3); }
      else callMIDIControlFunction (I.midicfg, e->name, (unsigned char)e->a);
    }
    oscGenerateFragment (I.synth, A, BUFFER_SIZE_SAMPLES); preamp (I.preamp, A, B, BUFFER_SIZE_SAMPLES);
    reverb (I.reverb, B, C, BUFFER_SIZE_SAMPLES); whirlProc3 (I.whirl, C, L, R, D0, D1, BUFFER_SIZE_SAMPLES);
    for (int i = 0; i < BUFFER_SIZE_SAMPLES; i++) { X[2*i] = L[i]; X[2*i+1] = R[i]; }
    fwrite (X, sizeof (float), 2*BUFFER_SIZE_SAMPLES, o);
  }
  fclose (o); return 0;
}
