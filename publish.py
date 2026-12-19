import datetime as dt
import hashlib
import json
import os
import pathlib
import time
import urllib.parse
import urllib.request
import urllib.error

env = os.environ
repo = "kartyxx-pixel/herzensfaeden-media"
graph = "https://graph.facebook.com/v25.0/"
github = f"https://api.github.com/repos/{repo}/git/"
posts = json.loads(pathlib.Path("posts.json").read_text(encoding="utf-8"))
zone = dt.timezone(dt.timedelta(hours=1))


def request(url, token="", data=None):
    headers = {"User-Agent": "Herzensfaeden-scheduler"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if data is not None:
        if url.startswith(github):
            data = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
        else:
            data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data, headers)
    with urllib.request.urlopen(req, timeout=60) as response:
        return response.read()


def ig(path, data=None):
    return json.loads(request(graph + path, env["IG_ACCESS_TOKEN"], data))


def marker(name, create=False):
    key = "tags/ig-" + name
    if create:
        request(github + "refs", env["GH_TOKEN"],
                {"ref": "refs/" + key, "sha": env["GITHUB_SHA"]})
        return True
    try:
        request(github + "ref/" + key, env["GH_TOKEN"])
        return True
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise


def url(p):
    return f"https://raw.githubusercontent.com/{repo}/{env['GITHUB_SHA']}/{p['file']}"


def validate(remote):
    expected = []
    for day in range(23, 32):
        for minute in ([25, 27, 35, 37] if day in (25, 28, 29, 30, 31) else [25, 27]):
            expected.append(dt.datetime(2026, 12, day, 10, minute, tzinfo=zone))
    if [p["time"] for p in posts] != [d.isoformat() for d in expected]:
        raise ValueError("Unexpected calendar")
    for p, d in zip(posts, expected):
        suffix = ".jpg" if d.minute in (25, 35) else ".mp4"
        if p["file"] != d.strftime("media/%Y%m%d-%H%M") + suffix or not 1 <= len(p["caption"]) <= 2200:
            raise ValueError(p["file"])
        content = request(url(p)) if remote else pathlib.Path(p["file"]).read_bytes()
        if hashlib.sha256(content).hexdigest() != p["sha256"]:
            raise ValueError("Checksum error " + p["file"])
    print("Validated 14 photos and 14 Reels", flush=True)


def publish(p, uid, key):
    video = p["file"].endswith(".mp4")
    args = {"caption": p["caption"]}
    if video:
        args.update(media_type="REELS", video_url=url(p), share_to_feed="true")
    else:
        args.update(image_url=url(p))
    cid = ig(uid + "/media", args)["id"]
    for attempt in range(6):
        status = ig(cid + "?fields=status_code")["status_code"]
        if status == "FINISHED":
            break
        if status != "IN_PROGRESS":
            raise RuntimeError(status)
        time.sleep(60)
    else:
        raise TimeoutError("Container not ready")
    # Atomic, durable claim before the irreversible API request.
    marker("claim-" + key, True)
    mid = ig(uid + "/media_publish", {"creation_id": cid})["id"]
    print("Published", key, mid, flush=True)
    marker("done-" + key, True)


def main():
    if env["GITHUB_REPOSITORY"] != repo or env["GITHUB_REF"] != "refs/heads/main":
        raise RuntimeError("Unexpected repository or branch")
    live = env["GITHUB_EVENT_NAME"] == "schedule"
    now = dt.datetime.now(zone)
    today = [p for p in posts if p["time"].startswith(now.date().isoformat())]
    if live and not today:
        return
    validate(not live)
    if not env.get("IG_ACCESS_TOKEN"):
        if live:
            raise RuntimeError("Missing IG_ACCESS_TOKEN")
        print("::warning::Media verified only. Missing IG_ACCESS_TOKEN")
        return
    me = ig("17841438750247333?fields=id,username")
    if me["username"].lower() != "kartyx.de":
        raise RuntimeError("Wrong Instagram account")
    uid = str(me["id"])
    if uid != "17841438750247333":
        raise RuntimeError("Invalid user ID")
    print("Verified @kartyx.de")
    if not live:
        return
    errors = []
    for p in today:
        key = pathlib.Path(p["file"]).stem
        try:
            if marker("done-" + key):
                continue
            if marker("claim-" + key):
                raise RuntimeError("Verify previous send manually")
            delay = dt.datetime.fromisoformat(p["time"]).timestamp() - time.time()
            if delay > 1800 or delay < -7200:
                raise RuntimeError("Outside publication window")
            time.sleep(max(0, delay))
            publish(p, uid, key)
        except Exception as error:
            print("::error::", key, type(error).__name__, getattr(error, "code", ""))
            errors.append(key)
    if errors:
        raise RuntimeError("Check posts: " + ", ".join(errors))


if __name__ == "__main__":
    main()

