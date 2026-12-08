# HEARTFLIX TALES – free video production system

Everything runs locally, with no paid services.

| Stage | Tool |
|---|---|
| Stories | `stories/stories.json` (shots, characters, emotions, camera, music, sound effects) |
| Narration | Kokoro TTS (local, free) – `models/` |
| Animation | Parametric 2D characters + environments drawn with Skia (`engine/rig.py`) |
| Editing | Camera moves (wide/medium/close-up, push-in, shake), crossfades, light grading, particles, film grain (`engine/produce.py`) |
| Music + sound effects | Composed and synthesized in code (`engine/audio.py`) |
| Subtitles | Word by word, active word in yellow, key words in pink |
| Quality control | Length 90–120 s, 1080×1920, audio, black frames, freezes, silences, loudness, spelling, story structure |
| Dashboard | `engine/dashboard.py` → `output/dashboard.html` |

## Make a video
```bash
cd /home/user/heartflix_tales
python3 -W ignore engine/produce.py               # all stories
python3 -W ignore engine/produce.py 03_dinner_for_two   # one story
python3 engine/dashboard.py                       # refresh the dashboard
```
To add a story: add an object to `stories/stories.json` (copy an existing story's structure) and an entry to `stories/metadata.json`.

Available emotions: neutral, warm, happy, joy, laugh, hope, sad, cry, surprised, scared, angry.
Actions: idle, walk, sit, kneel, bed (people); idle, walk, sit, jump (dog).
Locations: street, busstop, park, school, alley, room, hospital, hallway, stairs, stage. Time of day: day/sunset/night. Weather: rain/snow.
Camera: `wide`, `med:<character>`, `close:<character>`.

## Requirements (one-time install)
`pip install kokoro-onnx soundfile skia-python pyspellchecker numpy pillow` + `apt-get install libegl1` + ffmpeg.
