"""The score as a multitrack MIDI file: one named track per player, the full tempo map, real meters, slides and bends as pitch bend (+/- 24 semitones)."""
import sys
import mido
import numpy as np

PPQ, RANGE = 480, 24
#          track name                                        General MIDI program (counting from 0)
PLAYERS = {
    'sl1': ('Slide guitar 1', 29), 'sl2': ('Slide guitar 2', 27), 'gL': ('Crunch guitar, left', 30), 'gR': ('Crunch guitar, right', 30), 'zg': ('Half-cocked wah guitar', 28), 'lead': ('Lead guitar', 29),
    'cl1': ('Clean guitar, sevens', 27), 'cl2': ('Clean guitar, fives', 27), 'bass': ('Bass guitar', 34), 'ab': ('Upright bass', 32),
    'org': ('Organ, solo hand', 18), 'orgL': ('Organ, left hand', 18), 'orgm': ('Organ, motor on and off', 16), 'moog': ('Synth lead', 81), 'moogb': ('Synth bass', 38), 'pno': ('Piano', 0),
    'mel': ('Tape strings', 48), 'melf': ('Tape flute', 73), 'melc': ('Tape choir', 52),
    'sop': ('Soprano sax', 64), 'alt': ('Alto sax', 65), 'ten': ('Tenor sax', 66), 'bar': ('Baritone sax', 67), 'tpt': ('Trumpet', 56), 'tbn': ('Trombone', 57), 'fl': ('Flute', 73), 'bcl': ('Bass clarinet', 71),
    'mar': ('Marimba', 12), 'xyl': ('Xylophone', 13), 'vib': ('Vibraphone', 11), 'glk': ('Glockenspiel', 9), 'bell': ('Tubular bells', 14), 'timp': ('Timpani', 47), 'tmp': ('Temple blocks', 115)}
KIT = {'k': 36, 's': 38, 'S': 40, 'x': 37, 'h': 42, 'p': 44, 'o': 46, 'O': 46, 'tt': 50, 't': 48, 'T': 47, 'f': 43, 'F': 41, 'ff': 41, 'c': 49, 'cx': 49, 'C': 57, 'Cx': 57, 'r': 51, 'rx': 51, 'b': 53, 'R': 59, 'spl': 55, 'G': 52, 'gong': 52, 'cow': 56, 'tam': 54}
GLIDE = {'sl1': 0.055, 'sl2': 0.055, 'lead': 0.07, 'moog': 0.05, 'bass': 0.035}      # these slide from note to note when they play legato
METER = [(0, 4, 4), (8, 2, 4), (10, 7, 8), (52, 2, 4), (54, 4, 4), (198, 5, 4), (338, 4, 4), (566, 11, 8), (665, 3, 4), (668, 4, 4), (888, 3, 4), (891, 7, 8)]


def curve(e, dur, prev, track):
    """semitones away from the written key, sampled every 10 ms, or None if the note never moves"""
    x = e.x; key = int(round(e.p)); t = np.arange(0, max(dur, 0.02), 0.01); y = np.full_like(t, e.p - key)
    if x.get('bend'): y += np.interp(t, [a for a, _ in x['bend']], [b for _, b in x['bend']])
    if x.get('from'): y += x['from'] * np.exp(-t / GLIDE.get(track, 0.05))
    if x.get('scoop'): y -= x['scoop'] * np.exp(-t / 0.04)
    if x.get('fall'): y -= x['fall'] * np.clip((t - 0.65 * dur) / (0.35 * dur + 1e-6), 0, 1)
    if x.get('leg') and track in GLIDE and prev is not None: y += (prev - e.p) * np.exp(-t / GLIDE[track])
    if x.get('mot'):
        from band import motor
        y += 12 * np.log2(np.maximum(motor(t, x['mot'] == 'up'), 0.25))
    return None if np.abs(y).max() < 0.02 else (key, t, np.clip(y, -RANGE, RANGE))


def write(sc, path):
    mf = mido.MidiFile(type=1, ticks_per_beat=PPQ, charset='utf-8'); tick = lambda b: int(round(b * PPQ)); M = mido.MetaMessage
    grid = np.arange(0, sc.end + 8, 0.02); secs = np.array([sc.time(b) for b in grid]); beat = lambda t: np.interp(t, secs, grid)

    def track(name, evs):
        tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(M('track_name', name=name, time=0)); last = 0
        for t, _, m in sorted(evs, key=lambda q: (q[0], q[1])): tr.append(m.copy(time=t - last)); last = t
        tr.append(M('end_of_track', time=max(0, tick(sc.end) - last)))

    ev = [(tick(b), 0, M('set_tempo', tempo=mido.bpm2tempo(bpm))) for b, bpm in sc.tempo]
    ev += [(tick(b), 1, M('time_signature', numerator=n, denominator=d)) for b, n, d in METER] + [(tick(b), 2, M('marker', text=n)) for b, n in sc.marks]
    track('A Siege of Herons', ev); slot = 0
    for key, (name, prog) in PLAYERS.items():
        if not sc.tr.get(key): continue
        port, ch = slot // 15, slot % 15; ch += ch >= 9; slot += 1
        ev = [(0, 0, M('midi_port', port=port)), (0, 1, mido.Message('program_change', channel=ch, program=prog))]
        ev += [(0, 2 + i, mido.Message('control_change', channel=ch, control=c, value=v)) for i, (c, v) in enumerate(((101, 0), (100, 0), (6, RANGE), (38, 0), (101, 127), (100, 127)))]
        notes = []; open_ = {}
        for e in sorted(sc.tr[key], key=lambda e: (e.b, -e.d)):
            k = int(round(e.p)); a, z = tick(e.b), max(tick(e.b) + 6, tick(e.b + e.d)); o = open_.get(k)
            if o is not None and o[1] > a:
                if a - o[0] < 6: continue                                     # the same key struck twice at once: keep the longer one
                o[1] = a
            n = [a, z, k, e]; open_[k] = n; notes.append(n)
        prev, cur = None, 0
        for a, z, k, e in notes:
            c = curve(e, sc.time(e.b + e.d) - sc.time(e.b), prev, key); prev = e.p
            v = int(np.clip(round(e.v), 1, 127)); ev += [(a, 12, mido.Message('note_on', channel=ch, note=k, velocity=v)), (z, 10, mido.Message('note_off', channel=ch, note=k, velocity=0))]
            if c is None:
                if cur: ev.append((a, 11, mido.Message('pitchwheel', channel=ch, pitch=0))); cur = 0
                continue
            for tt, y in zip(tick_list(beat, sc.time(e.b) + c[1]), c[2]):
                w = int(np.clip(round(y / RANGE * 8192), -8192, 8191))
                if abs(w - cur) >= 7 and tt < z or tt <= a and w != cur: ev.append((max(a, tt), 11, mido.Message('pitchwheel', channel=ch, pitch=w))); cur = w
        track(name, ev)
    ev = [(tick(e.b), 1, mido.Message('note_on', channel=9, note=KIT[e.x['k']], velocity=int(np.clip(round(e.v), 1, 127)))) for e in sc.tr['drums']]
    ev += [(tick(e.b) + 24, 0, mido.Message('note_off', channel=9, note=KIT[e.x['k']], velocity=0)) for e in sc.tr['drums']]
    track('Drums', ev); mf.save(path); return mf


def tick_list(beat, t): return [int(round(b * PPQ)) for b in beat(t)]


if __name__ == '__main__':
    from build import compose
    write(compose(), sys.argv[1] if len(sys.argv) > 1 else 'a-siege-of-herons.mid')
