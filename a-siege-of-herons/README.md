# A Siege of Herons

![Giant herons around a castle of organ pipes at sunset](cover.jpg)

An instrumental in one movement, 7:13, in the spirit of Frank Zappa, Emerson, Lake & Palmer, King Crimson and Captain Beefheart. The four styles are not given sections of their own: they play at the same time, all the way through. (A siege is the old word for a flock of herons.)

It is original music. No melodies are borrowed, and it has no connection with the artists named. It was composed by Claude, an AI, and rendered in code.

| File | What it is |
|---|---|
| `a-siege-of-herons.mp3` | the finished recording, 320 kbps |
| `a-siege-of-herons.mid` | the full score as multitrack MIDI |
| `index.html` | a page with a player and a section-by-section guide |
| `source/` | the score and the instruments, as Python |

## What to listen for

Everything grows from five notes, E A D C♯ G♯, and from one question: is the second note A or A♯? The slide guitar smears one into the other at 0:01. The lead guitar takes 33 seconds to climb between them at 4:20. The riff trades its A♯ for A at 5:35, and the last chord, at 6:45, leans on A and then settles on A♯.

| Section | Captain Beefheart | Frank Zappa | Emerson, Lake & Palmer | King Crimson |
|---|---|---|---|---|
| **Call** 0:00<br>Free time | A lone slide guitar bends A up to A♯. Everything grows out of that smear. | Marimba and bass clarinet answer with two notes, like a knock at the wrong door. | Someone switches the organ on, and its pitch climbs as the wheels spin up. | Tape strings and a far-off gong. |
| **Crooked loops** 0:09<br>7/8 against 5/8 | Two slide guitars loop in sevens and fives. The drummer follows one with the feet and the other with the hands. | The marimba learns the second loop, one more note each time. | The organ marks the top of every seven, then swells into the stop. | A feedback note fades in. Brass and tape strings spell out the motif. |
| **Riff and head** 0:28<br>4/4, felt as 7 + 9 | Slide guitars hang a 5/8 loop over the bar line and answer the tune. | Alto sax, marimba and wah guitar in unison, then runs in groups of five. | Organ, synth and brass fanfare while the riff climbs by minor thirds. | The riff: a tritone, two crunch guitars and a baritone sax. |
| **First hymn** 1:09<br>12/8 | Slide guitars talk back in the gaps. | Vibraphone turning in fives over the threes. | Rolling piano, organ chords and timpani. | Tape strings under the soprano sax, then a lament over a falling bass. |
| **Fourths in five** 1:41<br>5/4 | Slide solos, because this is secretly a twelve-bar blues. | Mallets pick the motif apart in threes. Fast runs cut across the bar. | The motif as a stomping organ and piano pattern, with three organ solos. | Two clean guitars interlock, one in sevens and one in fives. |
| **Swing** 2:42<br>4/4, fast | Slide guitars comment on the tenor sax, then sneak the crooked loops back in. | Vibes, horn stabs, and finally everyone talking at once. | Piano in stacked fourths. A hand up the organ keys launches the second chorus. | The opening riff tries to break in underneath. |
| **Conducted collapse** 3:23<br>By hand signal | Slide guitars and saxes babble in free time. | Blocks of noise cut dead, each hole filled by something small: mallets, a cowbell, a lounge chord. | Organ clusters, and a synth siren that crosses the room. | Two guitars at the bottom who only know the riff. Tape strings climb. |
| **Lattice** 3:35<br>5 against 7 against 3 | Long slide-guitar sighs between phrases. | Marimba in threes, glockenspiel in elevens. | A piano plays the motif eleven times slower than the guitar does. | Interlocking clean guitars under a long, sustained melody. |
| **The long bend** 4:17<br>11/8 | A slide guitar shows in one bar where the note is heading. | Marimba and temple blocks tick away. Then the whole band runs upward in unison. | The organ swells and the piano doubles the riff. | One guitar note takes 33 seconds to climb a single semitone. |
| **Fugue** 5:01<br>4/4 | The slide guitar states the subject, alone. | Marimba and soprano sax answer. Later the drums learn the tune. | The organ takes the third entry. | Fuzz bass and baritone sax bring in the fourth. |
| **Open sky** 5:35<br>4/4 | Slide guitars heckle the soloists. | Mallets in threes, throwing fast runs back at the band. | A synth solo, a duel with the guitar, and a slow brass fanfare. | The riff returns healed: its tritone is now a plain fourth. Sustained guitar solo on top. |
| **Great hymn** 6:03<br>12/8 | The slide guitar sings the hushed third verse. | Marimba and vibes run in fives across the triplets. | Full organ, timpani, synth bass and the big key changes. | Tape choir and a wall of guitars. On the last chord the lead leans on A, then bends it home. |
| **Running down** 6:56<br>Slowing to a stop | The loops lose steam. The slide guitar gets the last word. | The marimba winds down as well, then knocks twice. | The organ is switched off and its pitch sinks. | The tapes slow down with it. |

## The MIDI file

35 named tracks with the tempo map, the meters and section markers. It is meant for a music program (Logic, Reaper, Ableton Live, Cubase and so on), where you give each track an instrument. Slides and bends are pitch bend with a range of 24 semitones up and down; set your instruments to that range or the slides will be wrong. It uses three MIDI ports because there are more than 16 parts, so simple MIDI players may mix up the instruments.

All but 59 of the 17,163 notes lie inside the usual range of their instruments. The exceptions are a few drop-tuned low notes, high notes for tenor sax and trumpet, five notes just outside a standard vibraphone, one wah guitar note, and tape sounds above a real tape keyboard's top key.

## Rebuilding it

On Debian or Ubuntu, with Python 3.13, `gcc` and `curl`:

```
cd source
./get_sounds.sh                              # fetches the sample libraries and builds the organ
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python build.py                     # about a minute on four cores; writes a-siege-of-herons.wav
venv/bin/python midi.py                      # writes a-siege-of-herons.mid
```

The music is in `part1.py` to `part4.py`. `feel.py` bends the tempo, `rides.py` moves the faders, `band.py` assigns the players, and `render.py` mixes and masters. The instruments are in `engine/`. Rendered tracks are cached in `source/work/`, which takes about 9 GB and can be deleted at any time.

The balance, tuning, harmony and loudness were checked by measurement, with the scripts in `source/checks/`, and not by ear.

## Credits

Guitars, bass guitar, synths, vibraphone, tubular bells, amplifiers, tape effects and reverbs are simulated by the code here. Everything else is played from other people's work, none of which is included in this folder:

| Part | Source | Licence |
|---|---|---|
| Drums | Red Zeppelin kit from AVL Drumkits, © 2015 Glen MacArthur | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| Piano | Salamander Grand Piano V3 by Alexander Holm | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| Winds, brass, tape strings, flute and choir, temple blocks | MuseScore General, © 2018-2021 S. Christian Collins, built on Fluid Mono, © 2014-2017 Michael Cowgill; temple blocks © 2002 Ethan Winer | MIT |
| Marimba, xylophone, glockenspiel, timpani, upright bass | Fluid R3 GM, © 2000-2002, 2008 Frank Wen | MIT |
| Organ | [setBfree](https://github.com/pantherb/setBfree) by Fredrik Kilander, Will Panther, Robin Gareus and Ken Restivo | GPL-2.0 or later (the program, not its sound) |

If you publish the recording, credit the drums and the piano. The drum licence also has a share-alike condition, so check it before a commercial release or replace the kit.
