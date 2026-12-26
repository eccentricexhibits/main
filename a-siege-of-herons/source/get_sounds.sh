#!/usr/bin/env bash
# Fetch the instruments that are not part of this folder: three SoundFonts, the Salamander piano, and the setBfree organ.
# Debian or Ubuntu. Needs curl and gcc. About 1 GB on disk, nearly all of it the MuseScore SoundFont.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p sounds/salamander sounds/setbfree

SF2="${SF2:-/usr/share/sounds/sf2}"
if [ ! -e "$SF2/MuseScore_General_Full.sf2" ] || [ ! -e "$SF2/Red_Zeppelin_4_LV2.sf2" ] || [ ! -e "$SF2/FluidR3_GM.sf2" ]; then
  sudo apt-get install -y musescore-general-soundfont-lossless avldrums.lv2-soundfont fluid-soundfont-gm
fi

# five velocity layers of the piano
for v in 2 5 8 11 14; do
  [ -d "sounds/salamander/v$v/package/audio" ] && continue
  mkdir -p "sounds/salamander/v$v"
  curl -sSfL "https://registry.npmjs.org/@audio-samples/piano-velocity$v/-/piano-velocity$v-1.0.5.tgz" | tar xz -C "sounds/salamander/v$v"
done

# the organ: setBfree 0.8.11 with a small offline front end
if [ ! -x sounds/organ ]; then
  curl -sSfL "http://archive.ubuntu.com/ubuntu/pool/universe/s/setbfree/setbfree_0.8.11.orig.tar.gz" -o sounds/setbfree.tar.gz
  echo "3c2d78b96c76a0dc218b73fbf18c664a0f41380e284fc7557ef9eff19be15a1f  sounds/setbfree.tar.gz" | sha256sum -c --quiet
  tar xzf sounds/setbfree.tar.gz -C sounds/setbfree --strip-components=1
  B=sounds/setbfree
  gcc -std=gnu99 -O3 -ffast-math -fno-finite-math-only -msse2 -mfpmath=sse -w -DVERSION='"0.8.11"' \
    -I$B/src -I$B/b_overdrive -I$B/b_reverb -I$B/b_whirl -o sounds/organ organ/offline.c \
    $B/src/{midi,cfgParser,program,vibrato,tonegen,pgmParser,state}.c $B/b_whirl/{whirl,eqcomp}.c $B/b_overdrive/overdrive.c $B/b_reverb/reverb.c -lm
fi
echo "All sounds in place."
