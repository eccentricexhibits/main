#!/bin/bash
cd "${FL_WORK:-$(dirname "$0")/../work}/assets/cat"
V="https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
curl -sS -m 110 -G "$V" --data-urlencode "-source=I/239/hip_main" --data-urlencode "-out=HIP,RAICRS,DEICRS,Vmag,B-V,Plx" --data-urlencode "-out.max=unlimited" -o hip.tsv &
curl -sS -m 110 -G "$V" --data-urlencode "-source=I/259/tyc2" --data-urlencode "-out=RAmdeg,DEmdeg,BTmag,VTmag" --data-urlencode "VTmag=6.5..10" --data-urlencode "-out.max=unlimited" -o tyc.tsv &
curl -sS -m 110 -G "$V" --data-urlencode "-source=J/AJ/150/31/table5" --data-urlencode "-out.all" --data-urlencode "-out.max=unlimited" -o uvudf.tsv &
wait; wc -lc hip.tsv tyc.tsv uvudf.tsv; grep -v '^#' hip.tsv | sed -n 1,6p; grep -v '^#' tyc.tsv | sed -n 1,6p; grep -v '^#' uvudf.tsv | sed -n 1,6p | cut -c1-500; grep -c . uvudf.tsv; grep "^#Table\|^#Title" uvudf.tsv
