# THE ARENA: production guide (approved direction, 2026-12-13)

This is the channel's main format; the old story videos are legacy and only finish their queue.
The full strategy and reasoning are in `STRATEGY_RESET.md`.

## Pipeline
- **Episode spec:** `arena/episodes/<id>.json`. Ids are `A<NN>_<slug>`.
- **Render:** `bash arena/render_all.sh <ids>`. It renders 3 in parallel, and grand finals render last.
- **Outputs:**
  - `output/<id>/<id>.mp4` and `qc.json`
  - `output/<id>/episode_used.json`, the spec with the seed that was used
- **Season table:** `arena/season.json` is updated on QC pass and shown on the champion card.
- **Staging:** run `python3 engine/stage.py <passed ids>` as usual. The metadata goes in `stories/metadata.json`, which takes title, description, hashtags and `footer`.

## Spec fields

| Field | Meaning |
|---|---|
| `mode` | `gate` (falling out = eliminated, last one inside wins), `spikes` (3 lives, a growing red spike zone), `escape` (2 rings, first one out wins), `rigged` (a gate where `rigged` is `rig_mass`x heavier; set `rig_should_win`, `reveal_vo` and `reveal_txt`) |
| `entrants` | Country codes from `engine/flags.py` (6–16), or `"season_winners"` for a grand final |
| `gap` | `[start_deg, deg_per_s]` |
| `spikes` | `[start_deg, deg_per_s]` |
| `spin` | rad/s |
| `seed0` | Start of the seed search |
| `hook` | 2 short lines, shown from frame 0 |
| `hook_vo` | The caster's opening line |
| `cta_vo`, `cta_txt` | Spoken and on-screen ending, always asking for a comment |
| `counter` | The escape-mode header |
| `target` | `[24, 34]` seconds |

Tested tunings:

| Mode | gap / spikes | spin |
|---|---|---|
| gate, 12 balls | `gap [10, 0.7]` | 1.5 |
| gate, 16 balls | `gap [10, 0.75]` | 1.5 |
| gate, 7 balls | `gap [9, 0.55]` | 1.6 |
| spikes | `spikes [14, 1.3]` | 1.1 |
| escape | `gap [7, 0.25]` | 1.6 |

The seed is picked automatically by drama rules:
- first elimination early
- no dead stretch longer than 6.5 s
- a final duel of at least 2.2 s
- total length inside the target

The physics is real. We only choose which run to publish.

## Creative rules
1. **Every episode needs a stake in the hook** (a theme, a rivalry, a twist). Rotate modes; never use the same mode twice in a row.
2. **Themes that drive comments:**
   - regions
   - rivalries
   - underdogs
   - rematches of the last winner
   - "rigged" guessing games
   - grand finals
   - a fan-requested lineup (use names from real comments)
3. **Seasons:** 10 episodes per season. Episode 10 is always the Grand Final of the season's winners. Then the season number goes up (`arena/season.json` → `"season"`) and the table resets.
4. **Comments to entrants:** from Season 2, read the top comments on the latest episodes (`YOUTUBE_LIST_COMMENT_THREADS`). Put requested countries in, and say so in the description ("Requested by our viewers").
   - Use only public display names, and never anything else.
   - Commenter-name balls need a non-flag ball style. This is a TODO in `engine/flags.py`.
5. **Titles** follow this pattern: number + stake + survival question + one emoji + `#shorts`. Make no promises the video doesn't keep.
6. **Avoid flame-war lineups:** active-war pairings, and religious or political symbols.

## Measuring
- Compare against the story-video baseline: about 1,000 views, ~0 comments, 2–3% likes.
- What to track: views per hour at 24 h, comments per 1k views, and subscribers gained.
- If after 7 days of Arena uploads the Arena doesn't beat the baseline, switch to direction #2 (Probability on Trial), as `STRATEGY_RESET.md` says.
