"""Experiment ledger. Every uploaded video = one experiment row.
  python3 engine/ledger.py ingest <analytics.json>   # merge output of analytics_wb.collect()
  python3 engine/ledger.py report                    # rewrite experiments/REPORT.md
Data sources: stories/video_ids.txt (yt id -> content id), stories/formats.json, stories/metadata.json,
specs in arena/episodes, formats/, stories/queue. Metrics are only ever copied from YouTube; never invented."""
import json, os, sys, glob, datetime, statistics as st
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "experiments", "ledger.json")
CATEGORY = {"arena": "visual sim / competition", "odd": "interactive puzzle", "monty": "mind-blowing math",
            "bday": "mind-blowing math", "stare": "visual illusion", "pause": "interactive challenge",
            "scale": "mind-blowing fact", "wyr": "interactive choice", "mystery": "true mystery mini-doc", "story": "emotional AI story"}


def spec_of(cid):
    for p in (f"arena/episodes/{cid}.json", f"formats/{cid}.json", f"stories/queue/{cid}.json"):
        fp = os.path.join(ROOT, p)
        if os.path.exists(fp):
            return json.load(open(fp))
    return {}


def hook_of(sp):
    h = sp.get("hook")
    if isinstance(h, list):
        return " / ".join(h)
    return h or sp.get("hook_vo") or (sp.get("beats") or [{}])[0].get("vo", "")


def load():
    return json.load(open(LEDGER)) if os.path.exists(LEDGER) else {"videos": {}}


def sync_rows(L):
    fm = json.load(open(os.path.join(ROOT, "stories", "formats.json")))
    meta = json.load(open(os.path.join(ROOT, "stories", "metadata.json")))
    for line in open(os.path.join(ROOT, "stories", "video_ids.txt")):
        parts = line.split()
        if not parts:
            continue
        yt, cid = parts[0], (parts[1] if len(parts) > 1 else "?")
        v = L["videos"].setdefault(yt, {"yt": yt, "content_id": cid, "snapshots": []})
        if cid == "?" or v.get("content_id") == "?":
            v["content_id"] = cid
        f = fm.get(cid, "story")
        sp = spec_of(cid)
        v.update({"format": f, "category": CATEGORY.get(f, f), "hook": hook_of(sp)[:140],
                  "title": meta.get(cid, {}).get("title", v.get("title", ""))})
    return L


def ingest(path):
    L = sync_rows(load())
    d = json.load(open(path))
    for yt, s in d.get("stats", {}).items():
        v = L["videos"].setdefault(yt, {"yt": yt, "content_id": "?", "snapshots": [], "format": "story", "category": CATEGORY["story"]})
        v["published"], v["duration"], v["title"] = s["published"], s["duration"], s["title"]
        snap = {"at": d["fetched"], "views": s["views"], "likes": s["likes"], "comments": s["comments"]}
        if yt in d.get("analytics", {}):
            snap["analytics"] = d["analytics"][yt]
        v["snapshots"].append(snap)
    for yt, a in d.get("analytics", {}).items():  # analytics for ids not in stats
        if yt not in d.get("stats", {}) and yt in L["videos"]:
            L["videos"][yt]["snapshots"].append({"at": d["fetched"], "analytics": a})
    json.dump(L, open(LEDGER, "w"), indent=1, ensure_ascii=False)
    report(L)


def latest(v, key):
    for s in reversed(v.get("snapshots", [])):
        if key in s:
            return s[key]
    return None


def report(L=None):
    L = sync_rows(L or load())
    now = datetime.datetime.now(datetime.timezone.utc)
    rows = []
    for yt, v in L["videos"].items():
        views = latest(v, "views")
        a = latest(v, "analytics") or {}
        age = None
        if v.get("published"):
            age = (now - datetime.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 3600
        vph = views / max(age, 1) if views is not None and age else None
        eng = a.get("engagedViews", 0) / a["views"] * 100 if a.get("views") else None
        rows.append(dict(yt=yt, cid=v.get("content_id"), fmt=v.get("format"), views=views, vph=vph, age=age,
                         eng=eng, apv=a.get("averageViewPercentage"), avd=a.get("averageViewDuration"),
                         likes=latest(v, "likes"), comments=latest(v, "comments"), shares=a.get("shares"),
                         subs=a.get("subscribersGained"), hook=v.get("hook", "")))
    rows.sort(key=lambda r: -(r["vph"] or 0))
    f = lambda x, n=1: "-" if x is None else (f"{x:.{n}f}" if isinstance(x, float) else str(x))
    out = [f"# Experiment report ({now:%Y-%m-%d %H:%M} UTC)", "",
           "Real numbers only. `eng%` = engaged views / views (proxy for 'viewed vs swiped away'); `APV` = average % viewed; "
           "`AVD` = average view duration (s). YouTube Analytics lags 2-3 days, so new videos show '-' there.", "",
           "| yt id | content | format | age h | views | views/h | eng% | APV | AVD | likes | comm | shares | subs |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['yt']} | {r['cid']} | {r['fmt']} | {f(r['age'],0)} | {f(r['views'])} | {f(r['vph'])} | {f(r['eng'],0)} | "
                   f"{f(r['apv'],0)} | {f(r['avd'])} | {f(r['likes'])} | {f(r['comments'])} | {f(r['shares'])} | {f(r['subs'])} |")
    out += ["", "## By format", "", "| format | videos | median views/h | median eng% | median APV | comments/1k views |", "|---|---|---|---|---|---|"]
    by = {}
    for r in rows:
        by.setdefault(r["fmt"], []).append(r)
    med = lambda xs: st.median(xs) if xs else None
    for k, rs in sorted(by.items(), key=lambda kv: -(med([r["vph"] for r in kv[1] if r["vph"] is not None]) or 0)):
        tv = sum(r["views"] or 0 for r in rs)
        tc = sum(r["comments"] or 0 for r in rs)
        out.append(f"| {k} | {len(rs)} | {f(med([r['vph'] for r in rs if r['vph'] is not None]))} | "
                   f"{f(med([r['eng'] for r in rs if r['eng'] is not None]),0)} | {f(med([r['apv'] for r in rs if r['apv'] is not None]),0)} | "
                   f"{f(tc / tv * 1000 if tv else None, 2)} |")
    open(os.path.join(ROOT, "experiments", "REPORT.md"), "w").write("\n".join(out) + "\n")
    json.dump(L, open(LEDGER, "w"), indent=1, ensure_ascii=False)
    print("\n".join(out[:4 + min(len(rows), 40) + 2]))


if __name__ == "__main__":
    if sys.argv[1] == "ingest":
        ingest(sys.argv[2])
    else:
        report()
