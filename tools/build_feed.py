"""Add an episode to episodes.json and regenerate feed.xml (podcast RSS for Spotify).

Usage: python3 tools/build_feed.py REPO_DIR YYYY-MM-DD "Episode description"
Expects REPO_DIR/episodes/morning-brief-YYYY-MM-DD.mp3 to exist.
Keeps the newest KEEP episodes; older MP3s are deleted.
"""
import json, os, subprocess, sys
from datetime import datetime, timezone
from email.utils import format_datetime
from xml.sax.saxutils import escape

BASE = "https://tahybalazs.github.io/morning-brief"
KEEP = 14
repo, date, desc = sys.argv[1], sys.argv[2], sys.argv[3]
cfg = json.load(open(os.path.join(repo, "config.json")))
eps_path = os.path.join(repo, "episodes.json")
eps = json.load(open(eps_path)) if os.path.exists(eps_path) else []

fname = f"morning-brief-{date}.mp3"
fpath = os.path.join(repo, "episodes", fname)
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", fpath]).decode().strip())
d = datetime.strptime(date, "%Y-%m-%d")
title = f"{cfg['title']} – {d.strftime('%A')}, {d.day} {d.strftime('%B %Y')}"
pub = datetime.now(timezone.utc)
eps = [e for e in eps if e["date"] != date]
eps.append({"date": date, "file": fname, "title": title, "description": desc,
            "bytes": os.path.getsize(fpath), "duration": int(dur), "pub": format_datetime(pub)})
eps.sort(key=lambda e: e["date"], reverse=True)
for old in eps[KEEP:]:
    p = os.path.join(repo, "episodes", old["file"])
    if os.path.exists(p): os.remove(p)
eps = eps[:KEEP]
json.dump(eps, open(eps_path, "w"), indent=1, ensure_ascii=False)

def hms(s): return f"{s//3600:02d}:{s%3600//60:02d}:{s%60:02d}"
items = "".join(f"""
  <item>
   <title>{escape(e['title'])}</title>
   <description>{escape(e['description'])}</description>
   <enclosure url="{BASE}/episodes/{e['file']}" length="{e['bytes']}" type="audio/mpeg"/>
   <guid isPermaLink="false">morning-brief-{e['date']}</guid>
   <pubDate>{e['pub']}</pubDate>
   <itunes:duration>{hms(e['duration'])}</itunes:duration>
   <itunes:explicit>false</itunes:explicit>
   <itunes:episodeType>full</itunes:episodeType>
  </item>""" for e in eps)

feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
 <channel>
  <title>{escape(cfg['title'])}</title>
  <link>{BASE}/</link>
  <atom:link href="{BASE}/feed.xml" rel="self" type="application/rss+xml"/>
  <language>en</language>
  <description>{escape(cfg['description'])}</description>
  <itunes:summary>{escape(cfg['description'])}</itunes:summary>
  <itunes:author>{escape(cfg['author'])}</itunes:author>
  <itunes:owner><itunes:name>{escape(cfg['author'])}</itunes:name><itunes:email>{escape(cfg['email'])}</itunes:email></itunes:owner>
  <itunes:image href="{BASE}/cover-v2.jpg"/>
  <image><url>{BASE}/cover-v2.jpg</url><title>{escape(cfg['title'])}</title><link>{BASE}/</link></image>
  <itunes:category text="News"><itunes:category text="Business News"/></itunes:category>
  <itunes:explicit>false</itunes:explicit>
  <itunes:type>episodic</itunes:type>{items}
 </channel>
</rss>
"""
open(os.path.join(repo, "feed.xml"), "w", encoding="utf-8").write(feed)
print("feed updated:", len(eps), "episodes; latest", title)
