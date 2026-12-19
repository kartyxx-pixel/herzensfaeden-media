import datetime
from unittest.mock import patch
import publish as p

p.validate(False)
p.env.update(GITHUB_REPOSITORY=p.repo, GITHUB_REF="refs/heads/main",
             GITHUB_EVENT_NAME="schedule", IG_ACCESS_TOKEN="mock", GITHUB_SHA="mock")
tags = set()
sent = []

def marker(name, create=False):
    if create:
        assert name not in tags
        tags.add(name)
    return name in tags

def ig(path, data=None):
    if path == "17841438750247333?fields=id,username":
        return {"username": "kartyx.de", "id": "17841438750247333"}
    if path.endswith("/media"):
        assert data["caption"] == p.posts[len(sent)]["caption"]
        return {"id": "456"}
    if path.endswith("/media_publish"):
        sent.append(data)
        return {"id": "789"}
    return {"status_code": "FINISHED"}

for day in range(23, 32):
    now = datetime.datetime(2026, 12, day, 10, 12, tzinfo=p.zone)
    with patch.object(p.dt, "datetime", wraps=datetime.datetime) as clock, patch.object(p, "marker", marker), patch.object(p.time, "sleep"), patch.object(p.time, "time", return_value=now.timestamp()):
        clock.now.return_value = now
        with patch.object(p, "ig", return_value={"username":"wrong"}):
            try:
                p.main()
            except RuntimeError as err:
                assert "Wrong Instagram" in str(err)
            else:
                raise AssertionError("Wrong account accepted")
        with patch.object(p, "ig", ig):
            p.main()
            p.main()
assert len(sent) == 28 and len(tags) == 56
print("Simulation OK")

