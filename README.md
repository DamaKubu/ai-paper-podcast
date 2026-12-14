# Tiny AI Experiments: papers, narrated

AI and AI-safety research papers read aloud by a synthetic voice, as a static GitHub Pages site and a podcast RSS feed.

- `tracks.json` is the single source of truth (paper, authors, licence, status, audio file, size, duration, what was shortened).
- `build.py` regenerates `index.html` and `feed.xml` from it.
- MP3s are not in git. They are attached to GitHub releases and linked from
  `https://github.com/DamaKubu/ai-paper-podcast/releases/download/<release>/<file>.mp3`, where `<release>` is the
  track's `release` field, or `channel.default_release` (`audio-v1`) when it is empty.

## Licence policy

We publish a narration only when one of these is true:

1. **Our own paper** (`licence: own`).
2. **The paper is licensed CC BY 4.0** (`licence: CC-BY-4.0`). CC BY lets anyone adapt and share the work if they
   credit the authors, link the licence and say what was changed. Every track shows the authors, a link to the paper,
   a link to the licence, and the changes: "Narrated with a synthetic voice; references/appendices skipped; some
   sections condensed", plus a note for that track.
3. **Any other licence** (for example the default arXiv non-exclusive licence, `licence: arXiv-nonexclusive`) only
   with the authors' **written permission**. Until then the track stays `pending_permission` and gets no player and
   no feed entry.

Authors who want a narration changed or removed can open an issue; we will take it down.

## Track status

| status | page | feed |
|---|---|---|
| `published` | audio player | included |
| `pending_permission` | listed, "Coming soon: waiting for the authors' permission", no audio | left out |
| `pending_user_review` | listed, "Coming soon" | left out |

To publish a track: set `status` to `published`, `pub_date` (YYYY-MM-DD) and `release` (for example `audio-v2`) in
`tracks.json`, upload its MP3 to that release, then run `python3 build.py`. Tracks already in `audio-v1` keep their
URLs.

## Build

```
python3 build.py                       # index.html + feed.xml (published tracks only)
python3 build.py --stage               # also copy MP3s into release_audio/ and refresh bytes/duration
python3 build.py --test-all-published  # index.test.html + feed.test.xml with every track published, for checking
python3 make_cover.py                  # cover.png, 3000x3000
```

`--stage` reads `sources.local.json` (gitignored), which maps each track id to its local MP3. `release_audio/` is
gitignored; its files are what to attach to the release.

## Licence

See [LICENSE](LICENSE): narrations of CC BY works (and of our own papers) are CC BY 4.0; the page code is MIT.
The papers themselves stay under their authors' licences.
