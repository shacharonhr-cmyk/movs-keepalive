"""Builds output/dashboard.html (production dashboard) and output/YOUTUBE_PUBLISHING.txt from status.json + stories."""
import json, os, html, sys

ROOT = "/home/user/heartflix_tales"
OUT = os.path.join(ROOT, "output")
VIDEO_BASE = sys.argv[1] if len(sys.argv) > 1 else ""  # optional URL prefix map (json) for hosted dashboard


def main():
    stories = json.load(open(os.path.join(ROOT, "stories", "stories.json")))
    meta = json.load(open(os.path.join(ROOT, "stories", "metadata.json")))
    status = json.load(open(os.path.join(OUT, "status.json"))) if os.path.exists(os.path.join(OUT, "status.json")) else {}
    urlmap = json.load(open(VIDEO_BASE)) if VIDEO_BASE else {}
    total = len(stories)
    states = [status.get(s["id"], {}).get("state", "queued") for s in stories]
    n_done = states.count("completed")
    n_proc = states.count("processing")
    n_fail = sum(1 for x in states if x.startswith("failed"))
    cards = []
    pub = ["HEARTFLIX TALES: YouTube Shorts publishing sheet", "=" * 52, ""]
    for s in stories:
        sid = s["id"]
        st = status.get(sid, {})
        m = meta.get(sid, {})
        state = st.get("state", "queued")
        qc = st.get("qc", {})
        qc_rows = "".join(
            f"<li class='{'ok' if v.get('ok') else 'bad'}'>{'✔' if v.get('ok') else '✘'} {html.escape(k.replace('_', ' '))}"
            f"<span>{html.escape(str(v.get('value'))[:60])}</span></li>" for k, v in qc.items() if isinstance(v, dict))
        vid = urlmap.get(sid, {}).get("video", st.get("mp4", ""))
        thumb = urlmap.get(sid, {}).get("thumb", st.get("thumbnail", ""))
        script = "<br>".join(html.escape(x["t"].replace("*", "")) for x in s["shots"])
        media = (f"<video controls preload='none' poster='{thumb}' src='{vid}'></video>" if state == "completed" and vid else f"<div class='ph'>{html.escape(st.get('step', 'queued'))}</div>")
        dl = (f"<a class='btn' href='{vid}' download>⬇ Download MP4</a> <a class='btn alt' href='{thumb}' download>⬇ Thumbnail</a>" if state == "completed" and vid else "")
        if urlmap and state == "completed":
            dl = "<p class='dur'>Full-quality 1080×1920 MP4 + thumbnail: in the output folder (" + html.escape(sid) + "/). This page plays a compressed preview.</p>"
        cards.append(f"""
<section class="card">
  <div class="media">{media}</div>
  <div class="info">
    <div class="state {state}">{html.escape(state.replace('_', ' '))}</div>
    <h2>{html.escape(s['title'])}</h2>
    <p class="dur">{st.get('duration', '–')} s · voice {html.escape(s['voice'])} · {len(s['shots'])} shots</p>
    {dl}
    <h3>YouTube title</h3><p class="copy">{html.escape(m.get('title', ''))}</p>
    <h3>Description</h3><p class="copy pre">{html.escape(m.get('description', ''))}</p>
    <h3>Hashtags</h3><p class="copy">{html.escape(' '.join(m.get('hashtags', [])))}</p>
    <details><summary>Quality control ({sum(1 for v in qc.values() if isinstance(v, dict) and v.get('ok'))}/{sum(1 for v in qc.values() if isinstance(v, dict))})</summary><ul class="qc">{qc_rows}</ul></details>
    <details><summary>Narration script</summary><p class="script">{script}</p></details>
  </div>
</section>""")
        pub += [f"[{sid}]  file: {sid}/{sid}.mp4   thumbnail: {sid}/thumbnail.jpg", f"TITLE: {m.get('title', '')}", "DESCRIPTION:", m.get("description", ""), "HASHTAGS: " + " ".join(m.get("hashtags", [])), "-" * 52, ""]
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HEARTFLIX TALES – Production Dashboard</title>
<meta name="claude:search" content="Production dashboard for HEARTFLIX TALES, a channel of animated emotional storytelling YouTube Shorts. Shows how many videos were generated, which are processing, completed or failed, with a playable preview, quality-control checklist, narration script, title, description and hashtags for each video. Dark card layout like a studio render queue.">
<style>
:root{{--bg:#14111a;--card:#1f1a28;--ink:#f3eef8;--mut:#a99fb8;--acc:#ff5c7a;--ok:#4cd38a;--bad:#ff6b6b;--y:#ffd640}}
*{{box-sizing:border-box}}body{{margin:0;font-family:Inter,system-ui,sans-serif;background:var(--bg);color:var(--ink)}}
header{{padding:28px 24px 8px;max-width:1200px;margin:auto}}h1{{margin:0;font-size:28px}}h1 b{{color:var(--acc)}}
.sub{{color:var(--mut);margin:6px 0 18px}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;max-width:1200px;margin:0 auto 20px;padding:0 24px}}
.stat{{background:var(--card);border-radius:14px;padding:16px}}.stat b{{font-size:30px;display:block}}.stat span{{color:var(--mut);font-size:13px}}
main{{max-width:1200px;margin:auto;padding:0 24px 40px;display:grid;gap:18px}}
.card{{background:var(--card);border-radius:18px;padding:16px;display:grid;grid-template-columns:280px 1fr;gap:20px}}
video,.ph{{width:280px;aspect-ratio:9/16;border-radius:12px;background:#000}}.ph{{display:flex;align-items:center;justify-content:center;color:var(--mut)}}
h2{{margin:6px 0 2px}}h3{{margin:14px 0 4px;font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--mut)}}
.dur{{color:var(--mut);margin:0 0 10px}}.copy{{background:#00000040;padding:8px 10px;border-radius:8px;margin:0}}.pre{{white-space:pre-wrap}}
.btn{{display:inline-block;background:var(--acc);color:#fff;text-decoration:none;padding:8px 14px;border-radius:999px;font-weight:600;margin-right:6px}}.btn.alt{{background:#3a3150}}
.state{{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;text-transform:uppercase;background:#3a3150}}
.state.completed{{background:var(--ok);color:#0b2416}}.state.processing{{background:var(--y);color:#2a2200}}.state.failed,.state.failed_qc{{background:var(--bad)}}
details{{margin-top:12px}}summary{{cursor:pointer;color:var(--y)}}.qc{{list-style:none;padding:0;margin:8px 0;font-size:13px}}.qc li{{padding:3px 0}}.qc li span{{color:var(--mut);margin-left:8px}}
.qc .ok{{color:var(--ok)}}.qc .bad{{color:var(--bad)}}.script{{color:#d9d0e6;line-height:1.6;font-size:14px}}
@media(max-width:700px){{.card{{grid-template-columns:1fr}}video,.ph{{width:100%}}.stats{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body>
<header><h1>♥ <b>HEARTFLIX</b> TALES</h1><p class="sub">Production dashboard · emotional storytelling Shorts · 1080×1920 · 90–120 s</p></header>
<div class="stats"><div class="stat"><b>{total}</b><span>Total videos</span></div><div class="stat"><b>{n_proc}</b><span>Processing</span></div>
<div class="stat"><b>{n_done}</b><span>Completed</span></div><div class="stat"><b>{n_fail}</b><span>Failed</span></div></div>
<main>{''.join(cards)}</main></body></html>"""
    open(os.path.join(OUT, "web", "index.html") if urlmap else os.path.join(OUT, "dashboard.html"), "w").write(page)
    open(os.path.join(OUT, "YOUTUBE_PUBLISHING.txt"), "w").write("\n".join(pub))
    print("dashboard written", n_done, "done")


if __name__ == "__main__":
    main()
