# fcotm-site-data

Data behind the video card on firstchurchofthemasochist.com.

`video_card.json` holds the card's text data:

- `status`: a human-written line (Matt & Jen are in Mexico on a dive trip!).
  Edit this one line on GitHub to change it. Automation never overwrites it.
- `latest`: the newest published video (title, URL, publish time).
- `upcoming`: publish times of scheduled videos, no titles.

A GitHub Action (`refresh.yml`) runs `refresh.py` every 30 minutes: it asks
the YouTube API for the channel state and updates `latest` and `upcoming`,
committing only when something actually changed. The website card fetches
this file and renders it; the video player itself is a YouTube embed.
