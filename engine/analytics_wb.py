# Runs INSIDE the Composio workbench. Prints one JSON line: per-video YouTube Analytics + public stats.
import json, subprocess, datetime
def collect(start="2026-12-01"):
    end = datetime.date.today().isoformat()
    out = {"fetched": datetime.datetime.utcnow().isoformat() + "Z", "analytics": {}, "stats": {}, "errors": []}
    r, e = run_composio_tool("YOUTUBE_QUERY_ANALYTICS", {"ids": "channel==MINE", "startDate": start, "endDate": end,
        "metrics": "views,engagedViews,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained",
        "dimensions": "video", "sort": "-views", "maxResults": 200})
    if e:
        out["errors"].append("analytics: " + str(e)[:200])
    else:
        d = r.get("data", r)
        names = [h["name"] for h in d.get("columnHeaders", [])]
        for row in d.get("rows", []) or []:
            out["analytics"][row[0]] = dict(zip(names[1:], row[1:]))
    raw = subprocess.run(["curl", "-sfL", "https://raw.githubusercontent.com/shacharonhr-cmyk/movs-keepalive/heartflix-engine/stories/video_ids.txt"],
                         capture_output=True, text=True).stdout
    ids = [l.split()[0] for l in raw.splitlines() if l.strip()]
    for k in range(0, len(ids), 45):
        r, e = run_composio_tool("YOUTUBE_GET_VIDEO_DETAILS_BATCH", {"id": ids[k:k + 45], "parts": ["snippet", "statistics", "contentDetails"]})
        if e:
            out["errors"].append("stats: " + str(e)[:200]); break
        for it in r.get("data", r).get("items", []):
            s = it["statistics"]
            out["stats"][it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                                      "comments": int(s.get("commentCount", 0)), "published": it["snippet"]["publishedAt"],
                                      "duration": it["contentDetails"]["duration"], "title": it["snippet"]["title"]}
    return json.dumps(out)
