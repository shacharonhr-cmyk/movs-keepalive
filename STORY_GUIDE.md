# HEARTFLIX TALES story guide (daily run)

Write each new story as `stories/queue/<NN>_<slug>.json` (NN = next free number), plus an
entry in `stories/metadata.json`. Then run `bash daily.sh <ids...>`.

## What gets views (Shorts)
- **45-60 seconds** (`"target": [48, 60]`). Short = higher % watched = more reach.
- **Hook in the first sentence**: the most shocking moment of the story, told first.
  The `hook` text (on screen for 3.6 s) is max 8 words, all caps.
- One clear emotion, one twist in the last 15 seconds, no filler sentences.
- 2-4 lines of dialogue `{who|...}`: real voices make it feel human.
- Last shot ends with "Follow for more." (required by QC).
- Every story must be new and different: new characters, setting and twist.
  Never reuse or lightly rewrite an earlier story (YouTube demonetizes repetitive content).
- Title: curiosity + emotion, under 70 characters, ends with " #shorts". No #fyp / #foryou.
- Description: 1-2 sentences teasing the story, then a comment question ("Would you...? 👇").

## JSON schema (copy `stories/queue/07_lemonade_in_the_rain.json` as the template)
- `id`, `title`, `voice` ("af_heart"), `hook`, `speed` (1.0), `target` [48, 60]
- `cast`: voice blends. `narrator` is required. Kokoro voices: af_heart af_bella af_sky af_nova
  af_sarah af_nicole am_michael am_fenrir am_onyx am_puck am_eric am_liam bm_george bf_emma ...
- `char_speed`: optional speed per speaker (elders 0.9, kids 1.04)
- `chars`: id -> {type human|dog, age child|teen|adult|elder, skin, hair, style
  (curly short short_messy buzz long ponytail pigtails bun spiky bald_sides), shirt, pants,
  extras [glasses cap cap_back beanie chef beard beard_trim cane backpack patch scar
  hood_jacket shawl phone]}. A dog: {type "dog", ...}. To give a character a prop in some
  shots only, make a second char id (e.g. `lily_phone`) with the same look. Dog: {"type":"dog","fur":"#c98a4b","fur2":"#f2dcc0","ears":"#8a5a2e","collar":"#c0392b"}.
- `shots` (9-13): {t, bg street|busstop|park|school|alley|room|hospital|hallway|stairs|stage,
  time day|sunset|night, weather? rain|snow, chars [[id, x 0-1, emo, act, facing ±1]],
  cam wide|med:<id>|close:<id>, mood? sad|warm|tense|hope|joy, tone? whisper|cry|..., 
  dtone? (dialogue tone), sfx? [rain wind traffic birds crowd applause whoosh heartbeat bell
  thunder door bark]}. Do not use `table` (dinner table with a candle) outside a `room` dinner scene.
- emo: neutral warm happy joy laugh hope sad cry surprised scared angry
- act: idle walk sit kneel bed (dog: sit walk jump idle)
- In `t`, `*word*` highlights a key word in the captions; `{who|line}` is spoken by `who`
  (a key of `cast`). Put dialogue in its own shot.
