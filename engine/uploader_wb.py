# Runs INSIDE the Composio remote workbench (helpers upload_local_file / run_composio_tool are preloaded).
# Usage in one workbench call:
#   import subprocess; exec(subprocess.run(["curl","-sfL",
#     "https://raw.githubusercontent.com/shacharonhr-cmyk/movs-keepalive/heartflix-engine/engine/uploader_wb.py"],
#     capture_output=True,text=True).stdout); print(upload_next(1))
import subprocess, os, json, datetime

BASE = "https://raw.githubusercontent.com/shacharonhr-cmyk/movs-keepalive/heartflix-uploads/"
STATE = "/mnt/files/.composio/output/heartflix_uploaded.json"  # cloud-backed, survives sandbox changes
OLD_STATE = "/mnt/files/heartflix_uploaded.json"


def _state():
    st = {"done": {}}
    for p in (OLD_STATE, STATE):
        try:
            st["done"].update(json.load(open(p))["done"])
        except Exception:
            pass
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    return st


def _channel_titles():
    res, e = None, "x"
    for args in ({"channelId": "UCGvixib2F1DjDg-iPQr62xA", "maxResults": 50}, {"mine": True, "maxResults": 50}):
        res, e = run_composio_tool("YOUTUBE_LIST_CHANNEL_VIDEOS", args)
        if not e:
            break
    if e:
        return None
    d = res.get("data", res)
    return {it.get("snippet", {}).get("title", "").strip() for it in d.get("items", [])}


def upload_next(n=1):
    st = _state()
    r = subprocess.run(["curl", "-sfL", BASE + "manifest.json"], capture_output=True, timeout=60)
    if r.returncode:
        return {"result": "no manifest"}
    man = json.loads(r.stdout)
    titles = _channel_titles()
    if titles is None:  # can't verify what is already on the channel -> skip this slot rather than risk a duplicate
        return {"result": "skipped: channel listing unavailable (duplicate guard)"}
    todo = [m for m in man if m["file"] not in st["done"] and m["title"][:100].strip() not in titles][:n]
    if not todo:
        return {"result": "queue empty"}
    out = []
    for m in todo:
        p = "/home/user/" + m["file"]
        try:
            subprocess.run(["curl", "-sfL", "-o", p, BASE + m["file"]], timeout=120, check=True)
        except Exception as ex:
            out.append({"file": m["file"], "err": "download " + str(ex)[:100]})
            continue
        rr, e = upload_local_file(p)
        if e:
            out.append({"file": m["file"], "err": "stage " + str(e)[:150]})
            continue
        res, e = run_composio_tool("YOUTUBE_MULTIPART_UPLOAD_VIDEO", {
            "title": m["title"][:100], "description": m["description"], "tags": m["tags"], "categoryId": "1",
            "privacyStatus": "public",
            "videoFile": {"name": m["file"], "mimetype": "video/mp4", "s3key": rr["s3key"]}})
        try:
            os.remove(p)
        except Exception:
            pass
        if e:
            out.append({"file": m["file"], "err": str(e)[:300]})
            break
        d = res.get("data", res)
        v = d.get("video", d)
        st["done"][m["file"]] = {"id": v.get("id"), "at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
        json.dump(st, open(STATE, "w"))
        out.append({"file": m["file"], "id": v.get("id")})
    pending = [m["file"][:-4] for m in man if m["file"] not in st["done"]]
    return {"uploaded": out, "left_in_queue": len(pending), "pending": pending}
