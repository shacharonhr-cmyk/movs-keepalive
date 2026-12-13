# Runs INSIDE the Composio workbench. Prints views/likes/comments for every channel video, best first.
import json, os, datetime
STATE = "/mnt/files/heartflix_uploaded.json"
SEED = ["MXBZ8k6kgpo","tpPZ9qxhBUQ","Y0DOinzc9AA","CG5Rwxxj7W0","hrcP0ODPXwY","sb0dfiJoV5w","3OFwBRXhzNk",
        "cSqouUkmZVw","NSAVx6WzQc8","t_4q27TOveQ","czn5jqxsi2Q"]
def channel_stats():
    ids = list(SEED)
    import subprocess
    raw = subprocess.run(["curl", "-sfL", "https://raw.githubusercontent.com/shacharonhr-cmyk/movs-keepalive/heartflix-engine/stories/video_ids.txt"],
                         capture_output=True, text=True).stdout
    ids = [l.split()[0] for l in raw.splitlines() if l.strip()] + ids
    try:
        ids += [v["id"] for v in json.load(open(STATE))["done"].values() if v.get("id")]
    except Exception:
        pass
    r, e = run_composio_tool("YOUTUBE_LIST_CHANNEL_VIDEOS", {"mine": True, "maxResults": 50})
    if not e:
        ids += [it["snippet"]["resourceId"]["videoId"] for it in r.get("data", r).get("items", [])]
    ids = list(dict.fromkeys(ids))
    items = []
    for k in range(0, len(ids), 45):
        r, e = run_composio_tool("YOUTUBE_GET_VIDEO_DETAILS_BATCH", {"id": ids[k:k + 45], "parts": ["snippet", "statistics", "contentDetails"]})
        if e:
            return "stats error: " + str(e)[:200]
        items += r.get("data", r).get("items", [])
    rows = []
    now = datetime.datetime.now(datetime.timezone.utc)
    for it in items:
        s = it["statistics"]; pub = datetime.datetime.fromisoformat(it["snippet"]["publishedAt"].replace("Z", "+00:00"))
        h = max(1, (now - pub).total_seconds() / 3600)
        v = int(s.get("viewCount", 0))
        rows.append((v / h, v, int(s.get("likeCount", 0)), int(s.get("commentCount", 0)), round(h), it["contentDetails"]["duration"], it["snippet"]["title"][:60] + " " + it["id"]))
    rows.sort(reverse=True)
    out = ["views/h | views | likes | comments | age_h | dur | title"]
    out += [f"{a:.1f} | {b} | {c} | {d} | {e_} | {f} | {g}" for a, b, c, d, e_, f, g in rows]
    out.append(f"TOTAL views {sum(r_[1] for r_ in rows)} over {len(rows)} videos")
    return "\n".join(out)
