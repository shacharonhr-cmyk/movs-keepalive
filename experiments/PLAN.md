# HEARTFLIX: Experiment system & plan

Owner mission (2026-12-14):
- Shorts only.
- Experiment with everything, and never stop.
- Real analytics only.
- Professional quality.
- Break the ~1,000-view ceiling.

## 1. Audit (real YouTube Analytics, pulled 2026-12-14, data through ~Dec 11)

| video | views | engaged % | avg % viewed | avg view sec | likes | comments | shares | subs |
|---|---|---|---|---|---|---|---|---|
| 04 Boy behind me (2:00) | 1241 | 59 | 48 | 54 | 37 | 1 | 0 | 0 |
| 14 Deaf cashier (~55s) | 1221 | 57 | 59 | 32 | 35 | 1 | 0 | 2 |
| 13 Mocked old man (~50s) | 1195 | 50 | 59 | 30 | 30 | 0 | 0 | 4 |
| 07 Lemonade (56s) | 1121 | **33** | 85 | 47 | 10 | 0 | 0 | 1 |
| 12 Lost wallet (~58s) | 1056 | 47 | 57 | 33 | 18 | 0 | 0 | 0 |
| 02 Sandwich (1:52) | 809 | 56 | 47 | 52 | 20 | 0 | 1 | 1 |
| 06 Wrong number (1:56) | 676 | 54 | 58 | 66 | 31 | 0 | 1 | 0 |
| 01 Dog who waited (2:00) | 227 | 52 | 44 | 52 | 12 | 0 | 1 | 1 |
| 05 Janitor (owner's) | 63 | 51 | 37 | 43 | 1 | 0 | 0 | 0 |

### Diagnosis (from the data, not guesses)
1. **About half the viewers swipe before the video "counts" as engaged** (engaged 33–59%).
   - The opening seconds lose half the test audience.
   - This is the main ceiling: the algorithm stops widening the audience.
2. **Retention is mediocre.** Viewers watch 47–59% on average. Nobody watches to the end and loops.
3. **Shares ≈ 0 and comments ≈ 0 on every video.**
   - Nothing in the videos gives a reason to send them to someone or to reply.
   - Shares and comments are what push a Short past the test pool.
4. **Subscribers ≈ 0–4 per video.** There is no series or identity to subscribe to.
5. **Long stories (1:52–2:00) did no better than 50-second ones.** Length was not the fix.

### Implication
We need formats whose **first frame** already shows the payoff (motion, a question, a challenge) and that contain a built-in reason to:
- **comment** (a guess, a score, a choice)
- **share** ("try this on someone")
- **rewatch** (a pause challenge, a loop, a hidden detail)

## 2. Variables we test

| Variable | Values in the current batch |
|---|---|
| Category | sim competition, interactive puzzle, math paradox, illusion, reflex challenge, mind-blowing fact, would-you-rather, true mystery, emotional story (control) |
| Hook type | visual-first (motion on frame 0), question, direct instruction ("stare at…"), shocking number |
| Length | 18–33 s (story control ~30 s) |
| Voice | caster (energetic male), host (female), deep narrator, none-heavy (illusion) |
| Ending | comment question (always), score prompt, guess prompt, theory prompt |
| Visual style | neon dark (arena), clean light (puzzles), split colour (WYR), parchment (mystery) |

## 3. The system
1. **Ledger:** `experiments/ledger.json`. One row per uploaded video, with:
   - content id, YouTube id, format, category, hook, title
   - metric snapshots, copied only from YouTube
2. **Report:** `experiments/REPORT.md` gives a per-video table and a per-format table: views/h, engaged %, average % viewed, average view duration, likes, comments, shares, subscribers. It is regenerated with `python3 engine/ledger.py ingest <analytics.json>`.
3. **Collection:**
   - The workbench runs `engine/analytics_wb.py` → `collect()`. It uses YouTube Analytics (which has its own quota) and the Data API stats, when the Data API quota allows.
   - Analytics lags 2–3 days, so each video is judged at 72 h.
4. **Decision rules:**
   - **Breakout** = a video above 3× the channel median views/h, or engaged % above 70.
     - Make 3 variations within 48 h: same format, a new hook or topic.
     - Investigate which variable won.
   - **Winner format** (median above the channel median, after 3 or more videos) gets 50% of new production.
   - **Loser format** (3 videos, all below the median and engaged % below 50) is dropped. Log the reason in the lessons below.
   - **Always:** at least 30% of every batch goes to new or untested formats, so we never stop exploring.
5. **Quality gate:** every video gets automatic QC before it can be staged:
   - duration, 1080×1920, audio, loudness, spelling of every caption and voice line, comment prompt
   - frame checks at key moments
   - facts only from well-documented sources, with no invented statistics or polls

## 4. Batch 1 (queued 2026-12-14, ~2 days at 10 uploads/day)

| # | id | category | hook | hypothesis |
|---|---|---|---|---|
| 1 | A01–A10 | sim competition | "12 COUNTRIES. 1 SURVIVOR." | Unresolved outcome → watch to the end; countries → comments |
| 2 | F01, F02 | interactive puzzle | "FIND THE ODD EMOJI" | Viewers stay to beat the timer; score comments |
| 3 | F03 | math paradox | "STAY OR SWITCH?" | Counter-intuitive result → arguments in the comments + shares |
| 4 | F04 | math paradox | "23 PEOPLE IN A ROOM" | Same, different topic |
| 5 | F05, F06 | illusion | "STARE AT THE DOT" | Must watch to the end to see the effect; "try this" → shares |
| 6 | F07, F08 | reflex challenge | "STOP AT EXACTLY 3.00" | Rewatch loops raise average % viewed above 100% |
| 7 | F09 | mind-blowing fact | "1 TRILLION SECONDS = HOW LONG?" | Shocking number → shares; short (18 s) → high average % viewed |
| 8 | F10 | interactive choice | "WOULD YOU RATHER?" | Lowest-effort comment (A/B) |
| 9 | F11 | true mystery | "SHE STARTED DANCING. SHE COULDN'T STOP." | Curiosity gap; theory comments |
| 10 | 32 | emotional story (control) | 30 s karma story | Baseline for the old niche at short length |

## 5. Next experiments
- PRIORITY (owner 2026-12-14, from experiments/VIRAL.md): (1) participation challenges the viewer does (copy faces, copy poses, quizzes with a score); (2) Christmas versions of every format until Dec 25, then New Year until Jan 1; (3) kid/family-friendly universal content. Drop slow "lecture" content (scale, stare) to at most 10%. (after the batch 1 data)
- Hook A/B: the same video with two different first-2-second hooks (text vs. motion-only).
- Length A/B: the 15 s vs. 30 s version of the winning format.
- Arena with viewer-submitted countries (comments feed episodes).
- New formats waiting to be built:
  - "Fair or Rigged?"
  - "One Rule Worlds" (emergent simulations)
  - Count the jar
  - Melody bounce
  - "Guess the country by its flag in 3 s"
  - More paradoxes, chosen for comment wars: gambler's ruin, coin streaks
- If a story-type format wins, bring back character stories at 25–30 s with a twist in the first second.

## 6. Limitations (honest)
- **No paid AI video or image generation.** The owner said no paid services, so everything is rendered with free code (skia, Kokoro TTS, ffmpeg). Photoreal "cinematic AI scenes" are not possible for free with the current tools.
- **Missing metrics:**
  - "Viewed vs. swiped away" is only in YouTube Studio, not in the API. `engagedViews / views` is the closest real proxy.
  - Rewatches are not exposed either. An average % viewed above 100% signals loops.
- **The Data API quota is shared and often exhausted in the evening.** Uploads and analytics still usually work.

## 7. Lessons learned
- 2026-12-14: owner: scale video (trillion seconds) "boring, won't catch". Real top-10 Shorts data: 100M+ = real people/family/kids; the only animated one is an imitation challenge (3.74B). We made F21 copy faces + a Christmas batch and moved the engaging videos to the front of the queue.
- 2026-12-14 (owner: "too slow"): cadence raised from ~6 to up to 16 uploads/day (hourly, 12:23–03:23 UTC); daily production raised to fill the queue. Risk noted: per-video reach may drop with volume (3rd-party data, unverified) — compare views/h of 12-15+ uploads vs earlier ones before keeping this pace.
- 2026-12-14: Batch 1b added: 2 more mysteries (Mary Celeste, Dyatlov), scale-minutes, WYR 2, odd emoji hard, stare UK, Arena hot-vs-cold. Research (vendor blogs, unverified): story hook→reveal, horror/true mystery and rapid facts are the most-cited faceless formats in 2026.
- 2026-12-09: a burst of uploads (many in a few hours) → near-zero views. Space them out (~1 per 2 h).
- 2026-12-12: karma/justice stories beat other stories, but all of them plateau at ~1k.
- 2026-12-14: the analytics audit shows the ceiling comes from a weak first 2 seconds (engaged ≤ 59%) plus zero shares or comments.
