import os
"""Stage finished videos for upload.

Compresses each video, writes manifest.json (title/description/tags) and force-pushes a
single fresh commit to the public `heartflix-uploads` branch, which the Composio uploader
(/mnt/files/heartflix_uploader.py) reads. Usage: python3 engine/stage.py id1 id2 ...
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("HF_UPLOAD_REPO", "/home/user/movs-keepalive")
URL = "https://github.com/shacharonhr-cmyk/movs-keepalive"
FOOT = ("\n\nOriginal fictional story. Animated with code; narration is AI-generated."
        "\n\n#shorts #emotional #storytime #wholesome #heartwarming")


def sh(*a, **k):
    return subprocess.run(a, check=True, **k)


def main(ids):
    meta = json.load(open(os.path.join(ROOT, "stories", "metadata.json")))
    if not os.path.isdir(os.path.join(REPO, ".git")):
        sh("git", "clone", "--depth", "1", URL, REPO)
    g = ["git", "-C", REPO]
    have = set()
    if subprocess.run(g + ["fetch", "-q", "--depth", "1", "origin", "heartflix-uploads"]).returncode == 0:
        sh(*g, "update-ref", "refs/hf-prev", "FETCH_HEAD")
        have = set(subprocess.run(g + ["ls-tree", "--name-only", "refs/hf-prev"], capture_output=True, text=True).stdout.split())
    sh(*g, "checkout", "-q", "--orphan", "stage-tmp")
    sh(*g, "rm", "-rqf", "--cached", ".")
    for f in os.listdir(REPO):
        if f != ".git":
            subprocess.run(["rm", "-rf", os.path.join(REPO, f)])
    man = []
    for sid in ids:
        src = os.path.join(ROOT, "output", sid, sid + ".mp4")
        dst = os.path.join(REPO, sid + ".mp4")
        if sid + ".mp4" in have:  # already compressed on the uploads branch: reuse (fast restage)
            with open(dst, "wb") as f:
                sh(*g, "show", "refs/hf-prev:" + sid + ".mp4", stdout=f)
        elif not os.path.exists(src):
            print("skip (no video):", sid)
            continue
        elif not json.load(open(os.path.join(ROOT, "output", sid, "qc.json"))).get("all_passed"):
            print("skip (QC failed):", sid)
            continue
        else:
          sh("ffmpeg", "-loglevel", "error", "-y", "-i", src, "-c:v", "libx264", "-crf", "27", "-preset", "fast",
           "-c:a", "copy", "-movflags", "+faststart", dst)
        m = meta[sid]
        desc = m["description"].split("\n\n(Original")[0].split("\n\nOriginal")[0]
        tags = [h.lstrip("#") for h in m.get("hashtags", [])][:10]
        man.append({"file": sid + ".mp4", "title": m["title"][:100], "description": desc + m.get("footer", FOOT), "tags": tags})
    json.dump(man, open(os.path.join(REPO, "manifest.json"), "w"), indent=1, ensure_ascii=False)
    sh(*g, "add", "-A")
    sh(*g, "-c", "user.name=heartflix", "-c", "user.email=noreply@heartflix.local", "commit", "-qm", "stage uploads")
    sh(*g, "push", "-f", "origin", "stage-tmp:heartflix-uploads")
    sh(*g, "checkout", "-q", "--detach")
    sh(*g, "branch", "-D", "stage-tmp")
    print("staged", [m["file"] for m in man])


if __name__ == "__main__":
    ids = sys.argv[1:]
    keep = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "upload", "keep.txt")
    if os.path.exists(keep):  # ids still waiting for upload are always staged first, in order
        prev = [l.strip() for l in open(keep) if l.strip()]
        ids = prev + [i for i in ids if i not in prev]
    open(keep, "w").write("\n".join(ids) + "\n")
    main(ids)
