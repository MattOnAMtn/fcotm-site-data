#!/usr/bin/env python3
"""Refresh video_card.json for the First Church website card.

Runs in GitHub Actions. Stdlib only. Reads the YouTube OAuth refresh
token from environment variables (repo secrets), asks the YouTube API
for the channel's newest published video and its scheduled uploads,
and rewrites the data fields of video_card.json. The human-written
"status" field is preserved untouched. If nothing changed, the file
is left alone so the workflow makes no commit.
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://www.googleapis.com/youtube/v3"
CARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "video_card.json")


def call(url, params, token=None):
    qs = urllib.parse.urlencode(params)
    req = urllib.request.Request(f"{url}?{qs}")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def access_token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data)
    with urllib.request.urlopen(req) as r:
        return json.load(r)["access_token"]


def main():
    token = access_token()
    ch = call(f"{API}/channels", {"part": "contentDetails", "mine": "true"}, token)
    items = ch.get("items", [])
    if not items:
        print("ERROR: no channel for this token", file=sys.stderr)
        return 1
    uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    pl = call(f"{API}/playlistItems",
              {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}, token)
    ids = [it["contentDetails"]["videoId"] for it in pl.get("items", [])]
    vids = call(f"{API}/videos", {"part": "snippet,status", "id": ",".join(ids)}, token).get("items", [])

    now = datetime.now(timezone.utc)
    published, scheduled = [], []
    for v in vids:
        st, sn = v.get("status", {}), v.get("snippet", {})
        if st.get("privacyStatus") == "public":
            published.append({
                "id": v["id"],
                "title": sn.get("title", ""),
                "publishedAt": sn.get("publishedAt", ""),
                "url": f"https://www.youtube.com/watch?v={v['id']}",
            })
        elif st.get("publishAt"):
            dt = datetime.fromisoformat(st["publishAt"].replace("Z", "+00:00"))
            if dt > now:
                scheduled.append(dt)
    published.sort(key=lambda x: x["publishedAt"], reverse=True)
    scheduled.sort()

    card = {}
    if os.path.exists(CARD):
        with open(CARD) as f:
            card = json.load(f)
    latest = published[0] if published else None
    upcoming = [d.isoformat().replace("+00:00", "Z") for d in scheduled]

    if card.get("latest") == latest and card.get("upcoming") == upcoming:
        print("no change")
        return 0
    card["latest"] = latest
    card["upcoming"] = upcoming
    card["generatedAt"] = now.isoformat().replace("+00:00", "Z")
    card.setdefault("status", "")
    with open(CARD, "w") as f:
        json.dump(card, f, indent=2)
        f.write("\n")
    print("updated:", json.dumps({"latest": latest, "upcoming": upcoming}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
