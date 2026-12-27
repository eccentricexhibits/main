"""FIRST LIGHT: the narration. (id, start time in seconds, text). 'say' replaces spellings the voice would misread."""
LINES = [
 ("a1", 5.5, "Look up, on a clear dark night, and you are looking into the past."),
 ("a2", 12.6, "A thousand years ago, Maya astronomers watched this same sky, and followed the planet Venus."),
 ("a3", 21.6, "The light of the Moon is a little over one second old. The light of the Sun, eight minutes."),
 ("a4", 32.0, "And this faint smudge of light, the Andromeda Galaxy, left home two and a half million years ago, before our species existed."),
 ("b1", 50.4, "But we live at the bottom of an ocean of air. It makes the stars twinkle, and it blurs our view."),
 ("b2", 59.7, "In 1946, the astronomer Lyman Spitzer proposed an answer. Put a telescope in space."),
 ("b3", 69.2, "At NASA, Nancy Grace Roman turned that idea into a plan. Colleagues would call her the mother of Hubble."),
 ("d1", 120.0, "Discovery carries Hubble above the weather, higher than any Shuttle has flown before."),
 ("e1", 142.0, "The voice from Houston belongs to Story Musgrave. Remember that name."),
 ("e2", 148.9, "Its mirror is so smooth that, if it were as wide as the Earth, no hill on it would be taller than your hand."),
 ("f1", 160.9, "Then came the first pictures. And they were blurred."),
 ("f2", 167.6, "The mirror had been ground, with great precision, to the wrong shape. Its edge was too flat, by one-fiftieth of the width of a human hair."),
 ("g1", 180.0, "December, 1993. On five days in a row, astronauts step outside to give Hubble new eyes. Leading them, the voice that sent it on its way: Story Musgrave."),
 ("h1", 207.0, "Now Hubble could see clearly. It watched a comet strike Jupiter, leaving scars as wide as the Earth."),
 ("h2", 217.6, "It followed the slow seasons of Saturn."),
 ("i1", 228.4, "And it showed us where stars are born. These are the Pillars of Creation: towers of gas and dust, several light-years tall, some six and a half thousand light-years away."),
 ("j1", 256.9, "It helped to measure the age of the universe: thirteen point eight billion years. It helped to show that the expansion is speeding up."),
 ("j2", 267.4, "And it found strong evidence for giant black holes, hidden in the hearts of galaxies."),
 ("k1", 276.4, "Then astronomers took a risk. They aimed Hubble at a patch of sky that looked empty, no bigger than a grain of sand held at arm's length. And they waited."),
 ("k2", 297.5, "It was not empty. Almost every point of light here is a galaxy."),
 ("k3", 306.6, "Some of this light set out thirteen billion years ago."),
 ("l1", 318.4, "But the universe is expanding, and light stretches as it travels. The most ancient light slips past red, into the infrared, beyond our eyes, and beyond the reach of Hubble."),
 ("l2", 334.4, "To see the first galaxies, we would need a different kind of telescope."),
 ("m1", 341.3, "Christmas Day, 2021."),
 ("n1", 366.8, "Webb was too large for any rocket. So it was folded, and sent to open itself, alone, on a journey of nearly a million miles."),
 ("n2", 378.6, "Five layers of foil, each as thin as a hair, together the size of a tennis court, to hold back the heat of the Sun."),
 ("n3", 389.6, "Three hundred and forty-four things had to go right. Every one did."),
 ("n4a", 396.4, "And then, the mirror."),
 ("n4b", 413.2, "Eighteen segments of beryllium, coated in gold."),
 ("o1", 421.6, "In Webb's first deep field, a cluster of galaxies, seen as it was more than four billion years ago, bends the light of galaxies far behind it, and draws them into arcs."),
 ("p1", 443.8, "Hubble saw the dust. Webb sees through it, to the newborn stars inside."),
 ("q1", 467.0, "These mountains are made of gas. The highest peaks stand seven light-years tall. Young stars, just out of sight, are carving them with light."),
 ("r1", 490.8, "Webb has tasted the air of other worlds. Here, seven hundred light-years away, it found the first clear evidence of carbon dioxide on a planet beyond our solar system."),
 ("s1", 511.8, "And this small, faint smudge is the most distant galaxy known, so far. Its light left just two hundred and eighty million years after the Big Bang."),
 ("t1", 526.6, "Hubble is still at work. So is Webb. And in 2026, a new telescope joined them. Its name is Nancy Grace Roman."),
 ("t2", 538.3, "Much of the gold in the universe was forged, astronomers think, when dead stars collided."),
 ("t3", 548.8, "We gathered the ashes of dead stars, shaped them into a mirror, and used it to look for the very first."),
 ("t4", 559.8, "Somewhere above you, tonight, that light is still arriving."),
]
RECORDED = {"n4": "And then, the mirror. Eighteen segments of beryllium, coated in gold."}      # spoken in one breath, used as two lines
# the same words with pauses marked, for lines the voice would otherwise hurry through
PAUSED = {
 "a1": "Look up... on a clear, dark night... and you are looking into the past.",
 "d1": "Discovery carries Hubble above the weather... higher than any Shuttle has flown before.",
 "e2": "Its mirror is so smooth... that if it were as wide as the Earth... no hill on it would be taller than your hand.",
 "h1": "Now, Hubble could see clearly. It watched a comet strike Jupiter... leaving scars as wide as the Earth.",
 "j1": "It helped to measure the age of the universe... thirteen point eight billion years. It helped to show... that the expansion is speeding up.",
 "k1": "Then, astronomers took a risk. They aimed Hubble at a patch of sky that looked empty... no bigger than a grain of sand, held at arm's length. And they waited.",
 "l2": "To see the first galaxies... we would need a different kind of telescope.",
 "n2": "Five layers of foil... each as thin as a hair... together, the size of a tennis court... to hold back the heat of the Sun.",
 "o1": "In Webb's first deep field, a cluster of galaxies... seen as it was more than four billion years ago... bends the light of galaxies far behind it... and draws them into arcs.",
 "t3": "We gathered the ashes of dead stars... shaped them into a mirror... and used it, to look for the very first.",
 "b1": "But we live at the bottom of an ocean of air. It makes the stars twinkle... and it blurs our view.",
}
SAY = {"1946": "nineteen forty-six", "1993": "nineteen ninety-three", "2021": "twenty twenty-one", "2026": "twenty twenty-six", "WASP": "Wasp"}
def spoken(t):
    for a, b in SAY.items(): t = t.replace(a, b)
    return t
if __name__ == "__main__":
    n = sum(len(t.split()) for _, _, t in LINES); print(len(LINES), "lines,", n, "words")
    for (i, a, t), (_, b, _) in zip(LINES, LINES[1:]+[("", 566, "")]): w = len(spoken(t).split()); print(f"{i} {int(a//60)}:{a%60:04.1f} room {b-a:5.1f}s needs about {w/2.25:4.1f}s  {'TIGHT' if w/2.25 > b-a-.8 else ''}")
