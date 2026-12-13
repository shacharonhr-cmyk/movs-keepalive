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

## Channel data (2026-12-09, first 9 uploads)
- Best: "The Scariest Kid In Town Followed Me Home Every Day" 1009 views; "A Boy Sold Lemonade In
  The Rain... Then A Fire Truck Stopped" 961 views in 8 hours (56 s = short format grows fastest);
  "They Called Him 'Trash Boy'..." 805; "She Called Her Dead Grandpa... Then Someone Answered" 673.
- Worst: "She Ordered Dinner For Two..." 48; "The Janitor Who Pretended Not To Know Me" 64.
- So: kids/teens + bullying, a stranger with a secret, a mystery the viewer must solve
  ("Followed Me", "Someone Answered", "Then X Stopped") beat quiet stories about lonely elders.
- Titles that work: a concrete mystery or conflict + a cliffhanger ("... Then ___"). Avoid titles
  that already tell the sad ending. Likes are low on some: end on a strong emotional payoff line.

## Daily format mix (test, measure, double down)
Goal: 1000 subscribers + maximum views by Jan 1. Each day write 5 stories in this mix:
1. **Karma / justice twist** (x2): someone is judged or humiliated (rich customer, mean teacher,
   bully, snob) and the twist reveals who the humble person really is. Satisfying payoff.
2. **Kid/teen mystery** (x1): a strange behaviour the viewer wants explained ("followed me home",
   "never ate lunch", "called a dead man's phone"), answered in the last 10 s.
3. **Two-part series** (x1, alternate days): Part 1 ends on a cliffhanger with
   "Follow so you don't miss Part 2." Title starts "Part 1:". The next day's batch includes Part 2
   (title "Part 2: ..."), which starts with a 1-line recap. Series drive subscriptions.
4. **Wildcard** (x1): any proven theme from the channel data, or a new idea (animal hero, ...).
- Loop ending: when possible, the last line should lead back into the first line, so replays feel natural.
- Each day, check today's stats (see daily task) and replace the weakest format with more of the best.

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

## Data 2026-12-11 (12 videos, 4152 views)
- WINNERS (20+ views/h): "Scariest Kid In Town Followed Me Home" (1241), "Boy Sold Lemonade In The Rain... Fire Truck Stopped" (1081, 56s). Then Trash Boy/Chef (811), Dead Grandpa phone (675).
- Pattern of winners: a CHILD + a scary/mysterious premise in the title + a big public reveal (fire truck, chef on stage). Kids > adults > dogs.
- LOSERS: lonely adults (Dinner for Two 47, Janitor 63), dog stories (227, 3).
- 08/09/10/11 got 0-4 views: all uploaded in a burst on 12-09. Now uploads are spaced (1 per slot, 14:23/17:23/20:23/23:23 UTC). If spaced uploads still get 0, the cause is the content, not timing.
- Next stories: at least 3 of 5 must star a kid/teen with a scary-or-mystery hook. Max 1 dog story per 3 days.

## VARIETY RULES (owner: "not all videos the same") — mandatory
Rotate formats; in any batch no two stories share the same format, main setting (bg) or protagonist type:
1. Kid/teen mystery (scary hook -> kind reveal)  2. Karma/justice twist  3. Funny-wholesome (grandma gamer, detective grandma)
4. 3AM / creepy-sounding hook with a heartbreaking reveal  5. Underdog/sports  6. "Years later he found out why" (time jump)
7. Two-part series  8. Family sacrifice (sold her bike)  9. Animal (max 1 per 3 days)
- Rotate narrator voice per story: female {"af_heart":0.75,"af_bella":0.25}, male {"am_michael":0.6,"am_fenrir":0.4}, deep {"bm_george":0.5,"am_michael":0.5}.
- Vary time/weather (day, sunset, night, rain) and endings (joy, bittersweet, funny).
- Upload rate: 10/day (every 2h + daily). Daily batch size: N=10 if pending<=5, 6 if 6-12, 0 if >12.

## HOOK RULES (for millions of views) — mandatory
- First sentence (the first 2 seconds) = the whole conflict + a question the viewer NEEDS answered. Never start with a name or setting.
  Good: "A kid stood at our fence every night and stared at our window." / "Someone knocked on our door every night at 3AM."
- Title = curiosity gap + specific number/detail + emoji: "...Every Night At 3AM", "...For 3 Years", "$900". Never reveal the twist in the title.
- An unexpected element every 5-7 seconds (new character, reveal, reversal). No two calm shots in a row.
- The twist must REFRAME the scary/bad thing as kind (the creepy kid was hungry; the F saved him). That flip is what gets shares.
- Last line loops back to the first image (fence, 3AM, shoes) so the replay feels seamless; replays push Shorts.
- Ending emotion must be strong: tears, laughter or "justice". No flat endings.
- Use "If you're reading this...", "Nobody knew why...", "...then she found out why" patterns sparingly, max 1 per batch each.

## Data 2026-12-12 (spaced uploads WORK; 7619 views)
- TOP by views/h: Deaf Cashier karma 82.9/h (1225 in 15h), Mocked Old Man karma 65.6/h, $900 Wallet honesty 52.6/h. All 50-59s, KARMA/JUSTICE or honesty-reward twists.
- Burst-upload theory confirmed: same-quality videos spaced 2h+ get 1000+ views; burst ones got 0.
- Bottom: Janitor (63, 110h), Dog bus stop (227). Deleted 08, 09, 10, 03 (11 already gone); 09/10/11 re-queued with new titles.
- LESSON: next batches = 50% karma/justice (rude person humbled by the person they mocked), rest by variety rules.

## WHY VIDEOS STALL AT ~1,000 VIEWS (2026-12-12) + experiment
- ~1,000 views = YouTube's first test audience. A Short only gets pushed further when that test audience
  (a) watches most of it / replays it, (b) doesn't swipe away in the first 2s, (c) likes, comments, shares.
- Our numbers: likes ~2-3%, comments ~0. Comments are almost zero -> weak signal. Videos are 50-60s -> lower % watched.
- EXPERIMENT A/B (29-32 first in queue): 30-36s karma stories, 8 shots, spoken comment question at the end
  ("Would you have treated him? Comment below"). Compare views/h + comments vs the 50-60s karma winners (cashier 83/h).
- If short wins: switch default target to [28,38]. If not: keep [48,60]. Always end with a spoken question.

## Channel data 2026-12-13
Stats call only returned the 6 oldest videos (quota exceeded; stats_wb id list is stale). Top by views/h: Scariest Kid 12.5, Lemonade 11.5, Trash Boy 6.7, Grandpa 5.6, Bus-stop dog 1.9. Bottom: Janitor 0.5.
Lesson: old videos keep trickling slowly after the ~1000 test pool; A/B result for short karma (29-32) still pending - read it on 12-14.
