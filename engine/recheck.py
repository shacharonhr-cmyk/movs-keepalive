"""Re-run quality control on an already rendered video (no re-render)."""
import sys, json, os
sys.path.insert(0, "/home/user/heartflix_tales")
from engine import produce
stories = {s["id"]: s for s in json.load(open(os.path.join(produce.ROOT, "stories", "stories.json")))}
for sid in sys.argv[1:]:
    d = os.path.join(produce.ROOT, "output", sid)
    words = json.load(open(os.path.join(d, "timing.json")))["words"]
    res = produce.qc(stories[sid], os.path.join(d, f"{sid}.mp4"), words, d)
    produce.set_status(sid, title=stories[sid]["title"], state="completed" if res["all_passed"] else "failed_qc", step="done", qc=res,
                       mp4=f"{sid}/{sid}.mp4", thumbnail=f"{sid}/thumbnail.jpg", duration=res["duration_90_120"]["value"])
    print(sid, res["all_passed"], [k for k, v in res.items() if isinstance(v, dict) and not v["ok"]])
