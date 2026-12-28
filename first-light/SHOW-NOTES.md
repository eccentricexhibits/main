# First Light: the story of Hubble and Webb

A ten-minute film for planetarium domes, IMAX and 16:9 screens. It follows light, from a night sky over the old Maya observatory at Chichén Itzá to the most distant galaxy known, through the two telescopes that let us see it: Hubble and the James Webb Space Telescope.

## The files

| File | Picture | Sound | For |
|---|---|---|---|
| `first-light_16x9_2160p24` | 3840 × 2160, 24 fps | stereo and 5.1 | televisions, cinemas, the web |
| `first-light_imax_143_24` | 4096 × 2864 (1.43:1), 24 fps | stereo and 5.1 | IMAX; the 1.90:1 centre (4096 × 2160) is safe to crop |
| `first-light_fulldome_4k30` | 4096 × 4096 fisheye, 180°, 30 fps | stereo and 5.1 | planetariums |

These are three separate renders, not crops. Each one places its subjects, camera angles and captions for its own screen. All pictures are 10-bit HEVC, Rec. 709.

**Viewing copies.** Each version also comes as one smaller H.264 file with stereo sound that plays almost anywhere: `first-light_16x9_1080p24`, `first-light_imax_143_2k24` and `first-light_fulldome_2k30`.

**Masters in parts.** The full-size masters are delivered in numbered parts of less than 400 MB. Each part plays by itself. To join them again without any loss, use the free program ffmpeg. List the parts in a text file, `parts.txt`, one line for each (`file 'first-light_16x9_2160p24_part1of6.mp4'`), and run:

```
ffmpeg -f concat -i parts.txt -i first-light_stereo.wav -map 0:v -map 1:a -c:v copy -c:a pcm_s24le -tag:v hvc1 first-light.mov
```

For 5.1 sound, use `first-light_5.1.flac` instead.

**Dome.** Equidistant ("angular") fisheye. The front of the theatre is at the bottom of the disc, the zenith at its centre. Captions stay near the front horizon. Average brightness is kept low, to limit light bouncing across the dome.

Dome systems usually want the film in a format of their own, often as numbered single pictures. This command makes them from the joined master (allow about 200 GB of space):

```
ffmpeg -i first-light.mov -sws_flags accurate_rnd+full_chroma_int+lanczos -pix_fmt rgb24 first-light_%05d.png
```

**IMAX.** An IMAX theatre needs its own package (a DCP or IMAX's format) made from this master by a lab or by the theatre.

**Sound.** The 5.1 mix is -23 LUFS, true peaks below -2 dB; the stereo mix is -17.5 LUFS. A second pair of mixes has everything except the narrator, so the film can be narrated in another language (`no-narration`). There are no sound effects in space, because there is no air there to carry sound. Rockets are heard only while they are in the atmosphere.

## What is real, and what is artwork

The film is computer animation built on real data and real pictures. Where something was rebuilt or imagined, it is listed here.

| Time | Scene | Built from | Liberties taken |
|---|---|---|---|
| 0:00 | El Caracol, Chichén Itzá | Real star positions from ESA's Gaia and NASA's sky maps | The building is a model made for the film, shown whole. Its turret and roof, the fires, the two figures and the trees are imagined. Whether it was truly an observatory is still debated, so the narration says only that Maya astronomers watched this sky and followed Venus |
| 0:20 | The Moon | NASA lunar maps and terrain | The Sun's glare is artwork |
| 0:30 | Flight to Andromeda | Measured star distances; Local Group Survey photograph | Edges missing from the photograph were filled in and foreground stars removed |
| 0:50 | Earth at night; Nancy Grace Roman | NASA city lights; a NASA photograph | The photograph has a soft edge and a little more contrast. Nothing in it was changed |
| 1:40 | Launch of Discovery | NASA Shuttle model; satellite photographs of Cape Canaveral from 2023 | The coast is shown as it looks today. The climb runs up to eight times faster than life, and beside the Shuttle the smoke streams back more slowly than it really did |
| 2:09 | Hubble released | NASA Hubble model; satellite pictures of the Earth | The model carries the rigid solar panels fitted later. In 1990 they were flexible. The clouds are those of a day in April 2020 |
| 2:48 | The faulty mirror | Correct optics | The error in the mirror's shape is greatly exaggerated, as the caption says |
| 2:59 | The repair | NASA models; satellite pictures of the Earth | The clouds are those of a day in December 2021 |
| 3:12 | Focus, and galaxy M100 | A star as Hubble saw it before and after; two Hubble pictures of M100 | The recording is from the first night, when the target was a single star. The sharp M100 picture was taken by a later camera, in 2009 |
| 3:26 | Jupiter and Saturn | Hubble (OPAL) and Cassini maps | The comet scars are a reconstruction |
| 3:45 | Pillars of Creation (visible light) | Hubble picture | Depth is an artistic estimate. On the dome the sky is continued softly past the picture's edges |
| 4:25 | Black hole | Light paths traced through curved space | A simulation, as the caption says |
| 4:37 | Hubble Ultra Deep Field | 3,952 galaxies, cut out of Hubble's picture and placed by their measured distances | Camera noise was filtered out. Where one galaxy hides part of another, the hidden part is filled from its far side. Outside Hubble's real frame the same galaxies are dealt out again |
| 5:16 | Stretched light | The real stretching ratio, about eightfold | |
| 5:41 | Launch of Webb | Ariane 5 model | |
| 5:52 | Webb leaves its rocket; unfolding | NASA Webb model, in the true order of steps; the Earth and its clouds as satellites saw them that same day, 25 December 2021 | Two weeks pass in thirty seconds, in softer light than sunlight in space |
| 7:00 | Webb's First Deep Field | Webb picture, cut into separate objects | Beyond its edges it continues into another real Webb field. Camera grain was filtered out, and so were light spikes from stars outside the picture |
| 7:20 | Pillars of Creation (infrared) | Webb picture, lined up with Hubble's | Depth is an artistic estimate. Past the picture's upper edges the star field is continued with copies of its own stars |
| 7:44 | Cosmic Cliffs | Webb picture | Depth is an artistic estimate. On the dome the sky continues above the picture. The bright star there is drawn at the point where the light spikes that enter the picture's top edge meet |
| 8:09 | WASP-39 b | The graph is Webb's real measurement | The planet and star are an artist's view |
| 8:29 | MoM-z14 | Webb pictures of the COSMOS field | Nearer galaxies were added from the Hubble deep field. Beyond the picture's edges the same field is shown again |
| 8:54 | The Roman telescope | NASA model | Surface colours are an estimate |
| 9:01 | Colliding neutron stars | | Artwork |
| 9:18 | The same place today | Real star positions | The ruin is a model made for the film. The moving light stands for Hubble, which does pass over Yucatán; its path here is drawn freely |
| 9:26 | Credits | Roman's own picture of the Carina Nebula, released in December 2026 | |

The portrait of Nancy Grace Roman is a NASA photograph, unaltered apart from the soft edge and the dissolve.

## The music

An original score for a home-made synthesizer in the spirit of the 1970s and 80s, and a sampled orchestra. One theme runs through the film. Four passages are data turned into sound:

- **Deep field (4:48).** 230 bells, one for each of the brightest galaxies. Each rings when its galaxy appears, from where it lies in the picture. The greater its redshift, the lower its note.
- **Stretched light (5:16).** One note falls by exactly the ratio by which the light on screen is stretched. The pulses under it slow down by the same amount.
- **WASP-39 b (8:17).** A tone follows the measured spectrum as it is drawn, and rises at the mark of carbon dioxide.
- **Neutron stars (9:01).** The rising tone follows the law for a pair of stars spiralling together, as heard in gravitational waves.

## The voices from the archive

- **24 April 1990, launch commentary.** "Liftoff of the Space Shuttle Discovery with the Hubble Space Telescope, our window on the universe."
- **25 April 1990.** "Discovery, go for Hubble release." The voice is Story Musgrave, who later led the repair spacewalks.
- **December 1993, Space Telescope Science Institute, Baltimore.** Astronomers cheer the first sharp picture.
- **25 December 2021, Ariane launch commentary.** "From a tropical rainforest to the edge of time itself", and "humanity's last view" of Webb.

The narrator's voice is computer-generated.

## Facts and where they come from

Checked on 27 December 2026.

| In the film | Source |
|---|---|
| El Caracol, about AD 906; Maya records of Venus | [Wikipedia](https://en.wikipedia.org/wiki/El_Caracol,_Chichen_Itza), [National Geographic](https://www.nationalgeographic.com/travel/article/chichen-itza-venus-cycle) |
| Light from the Moon takes 1.3 seconds, from the Sun 8 minutes 20 seconds, from Andromeda 2.5 million years | [NASA Space Place](https://spaceplace.nasa.gov/light-year/en/), [NASA Moon facts](https://science.nasa.gov/moon/facts/) |
| Lyman Spitzer's proposal, 1946 | [NASA: history of Hubble](https://science.nasa.gov/mission/hubble/overview/the-history-of-hubble/) |
| Nancy Grace Roman, NASA's first Chief of Astronomy, "mother of Hubble" | [NASA](https://science.nasa.gov/people/nancy-roman/) |
| Release at 618 km, a Shuttle record at the time; Musgrave's "go for Hubble release" | [*Not Yet Imagined*, NASA SP-2020-4237](https://www.nasa.gov/wp-content/uploads/2020/12/not_yet_imagined_tagged.pdf) |
| Mirror so smooth that, scaled up to the Earth, its bumps would be 15 cm high | [NASA: Hubble optics](https://science.nasa.gov/mission/hubble/observatory/design/optics/) |
| Mirror edge too flat by one-fiftieth of a hair's width | [NASA: Servicing Mission 1](https://science.nasa.gov/mission/hubble/observatory/missions-to-hubble/servicing-mission-1/) |
| Five spacewalks on five days in a row, December 1993 | [NASA: STS-61](https://www.nasa.gov/mission/sts-61/) |
| Comet Shoemaker-Levy 9, July 1994 | [NASA](https://science.nasa.gov/mission/hubble/science/science-highlights/studying-the-planets-and-moons/) |
| Pillars of Creation, some 6,500 light-years away | [ESA/Webb](https://esawebb.org/news/weic2216/) |
| Age of the universe; expansion speeding up; black hole in M87 | NASA: [expansion rate](https://science.nasa.gov/missions/hubble/hubble-completes-eight-year-effort-to-measure-expanding-universe/), [acceleration](https://science.nasa.gov/mission/hubble/science/science-highlights/discovering-a-runaway-universe/), [M87](https://science.nasa.gov/missions/hubble/hubble-confirms-existence-of-massive-black-hole-at-heart-of-active-galaxy/) |
| Deep fields | [NASA: Hubble deep fields](https://science.nasa.gov/mission/hubble/science/universe-uncovered/hubble-deep-fields/) |
| Webb: 18 segments, five-layer sunshield, gold coating | [NASA fact sheet](https://science.nasa.gov/mission/webb/fact-sheet/) |
| 344 single points of failure | [NASA technical paper](https://ntrs.nasa.gov/citations/20220011964) |
| Webb separated at 1,400 km | [ESA](https://www.esa.int/Science_Exploration/Space_Science/Webb/One_year_ago_a_perfect_launch_for_the_James_Webb_Space_Telescope), [ESA video](https://www.esa.int/ESA_Multimedia/Videos/2021/12/Webb_separation_from_Ariane_5) |
| Webb's First Deep Field | [NASA](https://science.nasa.gov/asset/webb/webbs-first-deep-field-nircam-image/) |
| Cosmic Cliffs, peaks about seven light-years high | [NASA](https://science.nasa.gov/missions/webb/nasas-webb-reveals-cosmic-cliffs-glittering-landscape-of-star-birth/) |
| Carbon dioxide on WASP-39 b | [NASA](https://science.nasa.gov/missions/webb/nasas-webb-detects-carbon-dioxide-in-exoplanet-atmosphere/) |
| MoM-z14, 280 million years after the Big Bang | [NASA](https://science.nasa.gov/missions/webb/nasa-webb-pushes-boundaries-of-observable-universe-closer-to-big-bang/), [ESA/Webb](https://esawebb.org/news/weic2603/) |
| Roman telescope, launched 30 August 2026 | [NASA](https://science.nasa.gov/mission/roman-space-telescope/roman-launch/) |
| Gold from colliding neutron stars (the narration says "astronomers think") | [NASA](https://science.nasa.gov/missions/hubble/nasa-missions-catch-first-light-from-a-gravitational-wave-event/) |

## Credits and licences

NASA material is generally not copyrighted. ESA/Hubble and ESA/Webb pictures are used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Everyone below must stay credited if the film is shown or cut. The credits at the end of the film do this in short form.

- **Hubble pictures** (Pillars of Creation, M100, Ultra Deep Field, galaxies): NASA, ESA, STScI, ESA/Hubble and the Hubble Heritage Team. Galaxy catalogue: UVUDF.
- **Webb pictures** (First Deep Field, Pillars of Creation, Cosmic Cliffs): NASA, ESA, CSA, STScI, ESA/Webb. **[MoM-z14 field](https://esawebb.org/images/weic2603a/):** NASA, ESA, CSA, STScI, Rohan Naidu (MIT); image processing: Joseph DePasquale (STScI).
- **[Roman picture](https://www.nasa.gov/news-release/nasa-releases-first-images-from-nancy-grace-roman-space-telescope/):** NASA, STScI, Caltech/IPAC; image processing: Joseph DePasquale (STScI), Alyssa Pagan (STScI), Robert Hurt (Caltech/IPAC), Dario Fadda (STScI), Maxime Rizzo (NASA Goddard).
- **[Andromeda](https://noirlab.edu/public/images/noao-m31lgs_ubvIha):** Local Group Survey Team and T.A. Rector (University of Alaska Anchorage), NOIRLab/NSF/AURA, CC BY 4.0.
- **Stars and Milky Way:** ESA/Gaia/DPAC; NASA Goddard Scientific Visualization Studio.
- **Earth:** NASA Earth Observatory (Blue Marble, Black Marble), NASA GIBS/Worldview, and Harmonized Landsat Sentinel-2 imagery, which contains modified Copernicus Sentinel data 2023.
- **Moon:** NASA Scientific Visualization Studio (CGI Moon Kit). **Jupiter:** NASA, ESA, STScI (OPAL). **Saturn:** NASA/JPL/Space Science Institute, NASA/ESA (OPAL).
- **Spacecraft models** (Hubble, Webb, Roman, Shuttle): [NASA 3D Resources](https://science.nasa.gov/3d-resources/). The Ariane 5 was modelled for the film from the dimensions given by [ESA](https://www.esa.int/Enabling_Support/Space_Transportation/Ariane/Ariane_5_ECA) and [CNES](https://cnes.fr/index%2Ephp/projets/ariane-5/lanceur).
- **WASP-39 b spectrum:** JWST Transiting Exoplanet Community Early Release Science team, [Zenodo 6959427](https://zenodo.org/record/6959427), CC BY 4.0.
- **Recordings:** NASA; ESA, CNES, Arianespace.
- **Orchestra samples:** MuseScore_General SoundFont, MIT licence. FluidR3 © Frank Wen; mono conversion © Michael Cowgill; adaptation © S. Christian Collins; Temple Blocks © Ethan Winer; drumline cymbals © Michael Schorsch.
- **Lettering:** Cormorant and Jost, SIL Open Font License 1.1. **Voice model:** VoxCPM2, Apache-2.0.

NASA, ESA and the other organisations named here did not make or endorse this film. No agency logos are used.
