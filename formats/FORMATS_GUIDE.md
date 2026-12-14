# FORMAT TEST (owner request 2026-12-13: "upload many types that blow up on other channels, see what catches")

The channel now runs THE ARENA (arena/ARENA_GUIDE.md) alongside these formats.
Every video id maps to a format in `stories/formats.json`. Compare formats by views/h at 24h, comments per 1k views, and subs.

| format | engine | what it is |
|---|---|---|
| arena | engine/arena.py | physics survival league of country balls |
| odd   | engine/formats.py | find the odd emoji/letter, 4 timed levels |
| monty | engine/formats.py | Monty Hall played 1,000 times (real simulation) |
| bday  | engine/formats.py | birthday paradox, 1,000 rooms (real simulation) |
| stare | engine/formats.py | afterimage illusion (inverted image, then white) |
| pause | engine/formats.py | pause challenges (stopwatch / green zone / scrolling target) |

Spec: `formats/<id>.json` (see existing F01-F08 for every field). Render: `KOKORO_DIR=$PWD/models python3 -W ignore engine/formats.py <id>`.
Metadata: stories/metadata.json entry with title, description, hashtags, footer; add the id to stories/formats.json.

Rules: never fake statistics ("only 1% can..." is banned unless sourced). Simulations must be real (seeded RNG). Every video ends with a spoken comment question.
New probability ideas: Gambler's ruin, Simpson's paradox, random walk home, coin-flip streaks, Bertrand's box. New odd/pause/stare variants: new emoji pairs, new targets, new images.

## Allocation
Until 2026-12-20: equal mix (alternate arena with one other format). After: give 60% of new videos to the top 2 formats by views/h, 20% to the rest, 20% to one brand-new format from STRATEGY_RESET.md. Drop a format after 3 videos that all perform below the channel median.

## quiz (added 2026-12-14, owner asked for Roblox/Minecraft)
- `format: quiz`: 4 multiple-choice questions, 3 s timer, green reveal, "comment your score" CTA.
- Gaming topics (Minecraft, Roblox) allowed as TOPICS only: no game art, logos, characters or footage; text + emoji only; footer says "Not affiliated with…".
- Every answer must be a well-documented fact. Add unusual words to spec "words" for the spell-check.
