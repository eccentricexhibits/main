# Raw material, and how to rebuild the film

The repository holds everything that was written for the film: the renderer, every scene, the score, the mix and the narration script. The raw pictures, models and recordings (4.6 GB) are not in it. This page says where each one came from.

Everything goes into a work folder, `first-light/work/` (or set `FL_WORK`). Paths below are relative to it.

## Pictures

| File | From |
|---|---|
| `assets/sky/milkyway_16k.exr` | https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004800/a004851/milkyway_2020_16k.exr |
| `assets/cat/hip.tsv`, `tyc.tsv`, `uvudf.tsv` | VizieR catalogues I/239 (Hipparcos), I/259 (Tycho-2) and J/AJ/150/31 (UVUDF); run `tools/catalogues.sh` |
| `assets/moon/color_16k.tif`, `ldem_64.tif` | https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_poles_16k.tif and `.../ldem_64_uint.tif` |
| `assets/earth/t/` | NASA GIBS (VIIRS true colour, Black Marble); fetched by `film/prep_earth.py` |
| `assets/earth/n20/` | NASA GIBS, the same days seen by the sister satellite NOAA-20; `film/joins.py` uses it to cover the straight lines where one satellite's passes meet |
| `assets/hls/cape/` | NASA GIBS, Harmonized Landsat Sentinel-2, 27 February 2023; fetched by `tools/landsat.py` |
| `assets/img/pillars_hst.tif` | https://esahubble.org/media/archives/images/original/heic1501a.tif |
| `assets/img/hudf.tif` | https://esahubble.org/media/archives/images/original/heic0611b.tif |
| `assets/img/pillars_webb.tif` | https://esawebb.org/media/archives/images/original/weic2216b.tif |
| `assets/img/cliffs_webb.tif` | https://esawebb.org/media/archives/images/original/weic2205a.tif |
| `assets/img/smacs_webb.tif` | https://esawebb.org/media/archives/images/original/weic2209a.tif |
| `assets/more/m51.jpg` | https://cdn.esahubble.org/archives/images/large/heic0506a.jpg |
| `assets/more/ngc1300.jpg` | https://cdn.esahubble.org/archives/images/large/opo0501a.jpg |
| `assets/more/m104.jpg` | https://cdn.esahubble.org/archives/images/large/opo0328a.jpg |
| `assets/more/m100_cmp.tif` | https://assets.science.nasa.gov/content/dam/science/missions/hubble/releases/2018/12/STScI-01EVSYZ1QCWE95D593B9Y4ARKP.tif |
| `assets/m31lgs/m31_lgs.jpg` | https://noirlab.edu/public/images/noao-m31lgs_ubvIha |
| `assets/planets/jupiter2018.tif` | https://archive.stsci.edu/hlsps/opal/cycle25/jupiter/hlsp_opal_hst_wfc3-uvis_jupiter-2018a_f395n-f502n-f631n_v1_globalmap.tif |
| `assets/planets/saturn2023.tif` | https://archive.stsci.edu/hlsps/opal/cycle30/saturn/hlsp_opal_hst_wfc3-uvis_saturn-2023a_f395n-f502n-f631n_v1_globalmap.tif |
| `assets/planets/PIA11142.tif` | https://assets.science.nasa.gov/content/dam/science/psd/photojournal/pia/pia11/pia11142/PIA11142.tif |
| `assets/mom/weic2603a.jpg`, `weic2603c.jpg` | https://esawebb.org/images/weic2603a/ and https://esawebb.org/images/weic2603c/ |
| `assets/roman/carina_25.jpg` | https://assets.science.nasa.gov/content/dam/science/missions/rst/releases/2026/12/STScI-01M9127D0NP9VQR3GVYXKY7AYM.jpg (25 % size) |
| `assets/portrait/` | https://science.nasa.gov/people/nancy-roman/ |
| `assets/wasp/d/ZENODO/` | https://zenodo.org/record/6959427 |

## Spacecraft

NASA 3D Resources, https://science.nasa.gov/3d-resources/ : Hubble Space Telescope (A), James Webb Space Telescope (A), Space Shuttle, Extravehicular Mobility Unit, and the printable Nancy Grace Roman Space Telescope. Save them in `assets/models/` as `hst_a.glb`, `jwst_a.glb`, `shuttle_a.glb`, `shuttle_d.glb`, `emu.glb` and unpack them with `tools/models.py`; Roman goes to `assets/romanweb/roman.stl`. The Ariane 5, El Caracol and the 1990s Hubble details are built in `film/craft.py` and `film/act*.py`.

## Recordings

| File | From |
|---|---|
| `assets/audio/sts31_launch.wav` (from 9:35, 75 s), `sts31_release.wav` (from 36:10, 45 s) | https://svs.gsfc.nasa.gov/13081 |
| `assets/audio/firstlight.wav` | https://svs.gsfc.nasa.gov/13082 |
| `assets/audio/webb_launch.wav` | https://assets.science.nasa.gov/content/dam/science/missions/webb/science/2021/12/STScI-01G5PZCBCRAGQ0M1X5N80SWJPS.mp4 (the version without music) |
| `assets/sf/MuseScore_General.sf2` | https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2 |

The narrator is the VoxCPM2 model (https://huggingface.co/openbmb/VoxCPM2). Her voice was invented by the model from a written description ("a mature British woman with a low, warm, velvety voice"); it copies nobody. The sample that keeps it the same from line to line is `audio/voice_reference.flac` (copy it to `vo/aud/brits.wav`). The chosen recordings are in `audio/narration/`, so the voice model is only needed to change a line.

## Rebuilding

Needs Linux, a processor with AVX-512, Python 3 with numpy, scipy, opencv, soundfile, tifffile, OpenEXR and fonttools, plus ISPC, Embree 4, FluidSynth and ffmpeg.

1. `engine/build.py` compiles the renderer.
2. `tools/sky.py` and the `film/prep_*.py` scripts turn the raw material into textures. For the nebulae the order matters: `film/prep_nebulae.py cliffs cliffs_sky pillars beyond_webb`, then `film/prep_webb.py carina`, then `film/prep_nebulae.py depths`.
3. `audio/score.py`, `audio/mixer.py` and `audio/sound.py` make the music and the mixes. `audio/subtitles.py` writes the subtitles.
4. `film/film.py farm wide` (or `imax`, `dome`) renders the picture in ten-second pieces, one worker per processor core (about 3 GB of memory each; `farm wide 2` starts two). It carries on where it stopped. `film/film.py join wide` puts the pieces together.
5. `deliver.py wide` adds sound, subtitles and chapters. Then check every frame of the result, which no contact sheet can do: `tools/jumps.py` finds flashes that fill the picture, `tools/spark.py` small things that show for a single frame, and `tools/strobe.py` shapes that change at random from one picture to the next.
6. For the web page: `web/split.py` cuts a finished film into short pieces, `web/page.py stills build` makes the page around them (from `web/template.html`, the show notes and the subtitles) in `work/web/site/`.

To check a change quickly: `film/film.py frame wide 60 test.png .25` renders one frame, and `tools/preview.py` a small version of the whole film.
