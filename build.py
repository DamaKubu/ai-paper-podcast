import argparse
import html
import json
import shutil
import subprocess
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
TRACKS_FILE = ROOT / "tracks.json"
SOURCES_FILE = ROOT / "sources.local.json"
STAGE_DIR = ROOT / "release_audio"
PAGE_FILE = ROOT / "index.html"
FEED_FILE = ROOT / "feed.xml"
STANDARD_NOTE = "Narrated with a synthetic voice; references/appendices skipped; some sections condensed."
LICENCES = {
    "own": ("Our own paper; narration CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "CC-BY-4.0": ("Paper licensed CC BY 4.0; narration CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "arXiv-nonexclusive": ("arXiv non-exclusive licence; narrated with the authors' permission", "https://arxiv.org/licenses/nonexclusive-distrib/1.0/license.html"),
}
PENDING_LICENCE_LABELS = {
    "arXiv-nonexclusive": "arXiv non-exclusive licence",
}
DEFAULT_RELEASE = "audio-v1"
STATUS_LABELS = {
    "published": "",
    "pending_permission": "Coming soon: waiting for the authors' permission",
    "pending_user_review": "Coming soon",
}


def main():
    parser = argparse.ArgumentParser(description="Build index.html and feed.xml from tracks.json")
    parser.add_argument("--stage", action="store_true", help="copy MP3s from sources.local.json into release_audio/ and refresh bytes and duration")
    parser.add_argument("--test-all-published", action="store_true", help="treat every track as published (writes feed.test.xml and index.test.html)")
    args = parser.parse_args()
    data = json.loads(TRACKS_FILE.read_text(encoding="utf-8"))
    if args.stage:
        stage(data)
        TRACKS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    page_file = PAGE_FILE
    feed_file = FEED_FILE
    if args.test_all_published:
        for track in data["tracks"]:
            track["status"] = "published"
        page_file = ROOT / "index.test.html"
        feed_file = ROOT / "feed.test.xml"
    page_file.write_text(build_page(data), encoding="utf-8")
    feed_file.write_text(build_feed(data), encoding="utf-8")
    published = [t for t in data["tracks"] if t["status"] == "published"]
    print(f"wrote {page_file.name} and {feed_file.name}: {len(data['tracks'])} tracks, {len(published)} published")


def stage(data):
    sources = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    STAGE_DIR.mkdir(exist_ok=True)
    for track in data["tracks"]:
        source = Path(sources[track["id"]])
        target = STAGE_DIR / track["file"]
        shutil.copyfile(source, target)
        track["bytes"] = target.stat().st_size
        track["duration"] = probe_duration(target)


def probe_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    seconds = round(float(result.stdout.strip()))
    return f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def paper_url(track):
    return track["link"]


def pdf_url(track):
    if track["arxiv"]:
        return "https://arxiv.org/pdf/" + track["arxiv"]
    return ""


def audio_url(data, track):
    release = track.get("release") or data["channel"].get("default_release") or DEFAULT_RELEASE
    return data["channel"]["audio_release_base_url"] + release + "/" + track["file"]


def licence_label_for(track):
    label = LICENCES[track["licence"]][0]
    if track["status"] != "published" and track["licence"] in PENDING_LICENCE_LABELS:
        return PENDING_LICENCE_LABELS[track["licence"]]
    return label


def credit_line(track):
    return f"{track['authors']}. {track['title']}. {venue_year(track)}."


def venue_year(track):
    if str(track["year"]) in track["venue"]:
        return track["venue"]
    return f"{track['venue']}, {track['year']}"


def attribution(track):
    return f"{STANDARD_NOTE} {track['note']}".strip()


def short_duration(duration):
    parts = duration.split(":")
    if len(parts) != 3:
        return ""
    hours = int(parts[0])
    minutes = int(parts[1])
    if hours > 0:
        return f"{hours} h {minutes} min"
    return f"{minutes} min"


def build_page(data):
    channel = data["channel"]
    nav = []
    sections = []
    for group in data["groups"]:
        tracks = [t for t in data["tracks"] if t["group"] == group["id"]]
        nav.append(f'<a href="#{group["id"]}">{html.escape(group["title"])}</a>')
        rows = []
        number = 1
        for track in tracks:
            rows.append(track_html(data, track, number))
            number += 1
        sections.append(
            f'<section id="{group["id"]}"><h2>{html.escape(group["title"])}</h2>'
            f'<p class="sub">{html.escape(group["sub"])}</p>\n' + "\n".join(rows) + "\n</section>"
        )
    return PAGE_TEMPLATE.format(
        title=html.escape(channel["title"]),
        description=html.escape(channel["description"]),
        site_url=html.escape(channel["site_url"]),
        nav="".join(nav),
        sections="\n".join(sections),
    )


def track_html(data, track, number):
    published = track["status"] == "published"
    licence_url = LICENCES[track["licence"]][1]
    licence_label = licence_label_for(track)
    links = [f'<a href="{html.escape(paper_url(track))}" target="_blank" rel="noopener">Paper</a>']
    if pdf_url(track):
        links.append(f'<a href="{html.escape(pdf_url(track))}" target="_blank" rel="noopener">PDF</a>')
    links.append(f'<a href="{html.escape(licence_url)}" target="_blank" rel="noopener">{html.escape(licence_label)}</a>')
    meta_parts = [track["authors"], venue_year(track)]
    if track["arxiv"]:
        meta_parts.append("arXiv:" + track["arxiv"])
    if track["duration"]:
        meta_parts.append(short_duration(track["duration"]))
    meta = " &middot; ".join(html.escape(part) for part in meta_parts)
    css = "track" if published else "track pending"
    parts = [
        f'<div class="{css}"><div class="num">{number}</div><div>',
        f'<div class="t">{html.escape(track["title"])}</div>',
        f'<div class="meta">{meta}</div>',
        f'<div class="links">{"".join(links)}</div>',
        f'<div class="note">{html.escape(attribution(track))}</div>',
    ]
    if published:
        parts.append(f'<audio controls preload="none" src="{html.escape(audio_url(data, track))}"></audio>')
    else:
        parts.append(f'<div class="status">{html.escape(STATUS_LABELS[track["status"]])}</div>')
    parts.append("</div></div>")
    return "".join(parts)


def rfc2822(day):
    moment = datetime.strptime(day, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
    return format_datetime(moment)


def build_feed(data):
    channel = data["channel"]
    site = channel["site_url"]
    items = []
    newest = channel["default_pub_date"]
    for track in data["tracks"]:
        if track["status"] != "published":
            continue
        day = track["pub_date"] or channel["default_pub_date"]
        if day > newest:
            newest = day
        items.append(feed_item(data, track, day))
    explicit = "true" if channel["explicit"] else "false"
    head = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">',
        "<channel>",
        f"<title>{escape(channel['title'])}</title>",
        f"<link>{escape(site)}</link>",
        f'<atom:link href="{escape(site)}feed.xml" rel="self" type="application/rss+xml"/>',
        f"<description>{escape(channel['description'])}</description>",
        f"<language>{channel['language']}</language>",
        f"<lastBuildDate>{rfc2822(newest)}</lastBuildDate>",
        f"<image><url>{escape(site + channel['cover'])}</url><title>{escape(channel['title'])}</title><link>{escape(site)}</link></image>",
        f"<itunes:author>{escape(channel['author'])}</itunes:author>",
        f"<itunes:summary>{escape(channel['description'])}</itunes:summary>",
        f'<itunes:image href="{escape(site + channel["cover"])}"/>',
        f'<itunes:category text="{escape(channel["category"])}"><itunes:category text="{escape(channel["subcategory"])}"/></itunes:category>',
        f"<itunes:explicit>{explicit}</itunes:explicit>",
        "<itunes:type>episodic</itunes:type>",
    ]
    return "\n".join(head + items + ["</channel>", "</rss>", ""])


def feed_item(data, track, day):
    licence_label, licence_url = LICENCES[track["licence"]]
    description = (
        f"{credit_line(track)} Paper: {paper_url(track)} . "
        f"{attribution(track)} Licence: {licence_label} ({licence_url})."
    )
    return "\n".join([
        "<item>",
        f"<title>{escape(track['title'])}</title>",
        f"<description>{escape(description)}</description>",
        f"<itunes:summary>{escape(description)}</itunes:summary>",
        f"<itunes:author>{escape(track['authors'])}</itunes:author>",
        f"<link>{escape(paper_url(track))}</link>",
        f'<guid isPermaLink="false">ai-paper-podcast-{track["id"]}</guid>',
        f"<pubDate>{rfc2822(day)}</pubDate>",
        f'<enclosure url="{escape(audio_url(data, track))}" length="{track["bytes"]}" type="audio/mpeg"/>',
        f"<itunes:duration>{track['duration']}</itunes:duration>",
        "<itunes:episodeType>full</itunes:episodeType>",
        f"<itunes:explicit>{'true' if data['channel']['explicit'] else 'false'}</itunes:explicit>",
        "</item>",
    ])


PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="alternate" type="application/rss+xml" title="{title}" href="feed.xml">
<link rel="icon" href="cover.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#10191e);--ink:light-dark(#121212,#eef2f4);--mute:light-dark(#5a6168,#9fb0ba);--red:#e3120b;--slate:light-dark(#2e6f8e,#7fb6d1);--panel:light-dark(#e3ecf0,#18252c);--rule:light-dark(#d5dde1,#2a3a43)}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
header,main{{max-width:1000px;margin:0 auto;padding:0 18px}}
header{{padding-top:28px;padding-bottom:8px;border-top:6px solid var(--red)}}
h1{{font:600 clamp(32px,6vw,48px)/1.05 "Source Serif 4",Georgia,serif;margin:10px 0 10px}}
header p{{margin:0 0 12px;max-width:68ch;color:var(--mute)}}
nav{{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 4px}}
nav a{{padding:10px 14px;border-radius:999px;background:var(--panel);color:var(--ink);text-decoration:none;font-weight:500;font-size:15px}}
nav a:focus-visible,a:focus-visible{{outline:3px solid var(--slate);outline-offset:2px}}
section{{padding:26px 0 8px;border-bottom:1px solid var(--rule)}}
h2{{font:600 clamp(26px,4vw,34px)/1.1 "Source Serif 4",Georgia,serif;margin:0 0 4px}}
.sub{{color:var(--mute);margin:0 0 16px}}
.track{{display:grid;grid-template-columns:44px minmax(0,1fr);gap:4px 14px;padding:14px 0;border-top:1px solid var(--rule)}}
.num{{font:600 22px/1.2 "Source Serif 4",serif;color:var(--red)}}
.t{{font-weight:600;font-size:17px;line-height:1.3}}
.meta{{color:var(--mute);font-size:14px}}
.links{{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:15px;margin-top:4px}}
.links a{{color:var(--slate);font-weight:500}}
.note{{font-size:14px;color:var(--mute);margin-top:4px}}
.status{{display:inline-block;margin-top:8px;padding:4px 10px;border-radius:999px;background:var(--panel);font-size:13px;font-weight:500}}
audio{{width:100%;margin-top:8px;height:40px}}
.track.pending .t,.track.pending .meta{{opacity:.7}}
footer{{max-width:1000px;margin:0 auto;padding:22px 18px 40px;color:var(--mute);font-size:14px}}
footer a{{color:var(--slate)}}
</style>
</head>
<body>
<header>
<h1>{title}</h1>
<p>{description}</p>
<nav>{nav}<a href="feed.xml">RSS feed</a></nav>
</header>
<main>
{sections}
</main>
<footer>We publish a narration only if the paper is our own, is licensed CC BY 4.0, or its authors have given written permission. Narrations of CC BY works are themselves <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; credit goes to the original authors, and each track lists the changes made. Page code is MIT. Authors who want a narration changed or removed can open an issue on <a href="https://github.com/DamaKubu/ai-paper-podcast/issues">GitHub</a>.</footer>
<script>
{{
const all=[...document.querySelectorAll("audio")];
all.forEach((a,i)=>{{a.addEventListener("play",()=>all.forEach(b=>{{if(b!==a)b.pause()}}));a.addEventListener("ended",()=>{{const n=all[i+1];if(n&&n.closest("section")===a.closest("section")){{n.play().catch(()=>{{}})}}}})}});
}}
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
