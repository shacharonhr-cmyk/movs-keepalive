"""Workbench script: find REAL recent Shorts with 1M+ views (YouTube Data API).
Usage in Composio workbench: exec(<this file>); print(json.dumps(research()))"""
import json, re, datetime as _dt

TOPICS = ["shorts", "minecraft shorts", "roblox shorts", "quiz shorts", "would you rather",
          "satisfying simulation", "marble race", "countryballs", "facts shorts", "mystery shorts",
          "optical illusion", "challenge shorts", "animation story shorts", "brain teaser", "gaming shorts"]


def _secs(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def _data(r):
    d = r.get("data", r) if isinstance(r, dict) else {}
    return d.get("response_data", d) if isinstance(d, dict) else {}


def research(topics=None, days=14, min_views=1_000_000, per=25):
    since = (_dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None) - _dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids, src, errors, ranked = [], {}, [], []
    for q in (topics or TOPICS):
        r, e = run_composio_tool("YOUTUBE_SEARCH_YOU_TUBE", {"q": q, "type": "video", "order": "viewCount",
                                 "videoDuration": "short", "publishedAfter": since, "maxResults": per,
                                 "regionCode": "US", "relevanceLanguage": "en"})
        if e:
            errors.append(f"{q}: {str(e)[:120]}")
            continue
        items = _data(r).get("items", [])
        if not items:
            errors.append(f"{q}: {str(r)[:160]}")
        for it in items:
            v = (it.get("id") or {}).get("videoId")
            if v and v not in src:
                src[v] = q
                ids.append(v)
                sn = it.get("snippet", {})
                ranked.append({"id": v, "topic": q, "rank": len([x for x in ranked if x["topic"] == q]) + 1,
                               "title": sn.get("title"), "channel": sn.get("channelTitle"), "published": sn.get("publishedAt", "")[:10]})
    out = []
    for i in range(0, len(ids), 50):
        r, e = run_composio_tool("YOUTUBE_GET_VIDEO_DETAILS_BATCH", {"id": ids[i:i + 50], "parts": ["snippet", "statistics", "contentDetails"]})
        if e:
            errors.append(f"details: {str(e)[:120]}")
            continue
        for it in _data(r).get("items", []):
            st, sn = it.get("statistics", {}), it.get("snippet", {})
            dur = _secs(it.get("contentDetails", {}).get("duration"))
            views = int(st.get("viewCount", 0))
            if views >= min_views and 0 < dur <= 180:
                out.append({"id": it["id"], "title": sn.get("title"), "channel": sn.get("channelTitle"),
                            "published": sn.get("publishedAt", "")[:10], "dur": dur, "views": views,
                            "likes": int(st.get("likeCount", 0)), "comments": int(st.get("commentCount", 0)),
                            "topic": src.get(it["id"])})
    out.sort(key=lambda x: -x["views"])
    # ranked = search results ordered by YouTube by view count (real order, counts unknown if details failed)
    return {"ranked": ranked, "fetched": _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None).isoformat()[:16], "since": since[:10], "videos": out, "errors": errors}
