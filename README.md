# timeline-to-gpx (iOS Google Maps Timeline)

Convert **Google Maps Timeline (iOS export)** JSON into **GPX**, with support for:

- ✅ Timeline movement paths (`timelinePath`) → GPX tracks
- ✅ Visit locations → GPX waypoints
- ✅ **Single merged trip mode** (ideal for TravelBoast & travel animation apps)
- ✅ Date range filtering (e.g. entire year)

> Most existing tools on GitHub focus on **Android Google Location History**.  
> This project exists specifically to handle the **iOS Google Maps Timeline export format**, which is structured differently and poorly supported.

---

## Why this project exists

If you:
- use **Google Maps on iOS**
- downloaded your Timeline data from Google Takeout
- tried to import it into **TravelBoast**, GPX viewers, or mapping tools

…you’ve probably noticed that:
- most converters don’t work
- Android-based tools expect `Location History.json`
- iOS Timeline uses `timelinePath`, `visit`, and offset-based timestamps

This tool solves that.

---

## What it supports

### Input
- Google Takeout → **Google Maps Timeline (iOS)**
- JSON files containing:
  - `timelinePath` (movement points)
  - `visit.topCandidate.placeLocation`

### Output
- Standard **GPX 1.1**
- Compatible with:
  - TravelBoast
  - GPXSee
  - Garmin BaseCamp
  - Google Earth Pro
  - Strava (private upload)

---

## Project structure

```
timeline-to-gpx/
  data/
    location-history.json
  src/
    timeline_to_gpx/
      cli.py
      convert.py
  .venv/
  pyproject.toml
  README.md
```

---

## Setup

```bash
git clone https://github.com/YOUR_USERNAME/timeline-to-gpx.git
cd timeline-to-gpx

python3 -m venv .venv
source .venv/bin/activate   # macOS / Linux
# .\.venv\Scripts\Activate.ps1  # Windows

pip install -e .
```

No third-party dependencies — **stdlib only**.

---

## Usage

### Convert normally (multiple tracks + waypoints)

```bash
python -m timeline_to_gpx.cli data/location-history.json output.gpx \
  --start 2025-01-01 --end 2025-12-31
```

---

### ✅ Single trip mode (recommended for TravelBoast)

This merges **all movement points into one continuous GPX track**.

```bash
python -m timeline_to_gpx.cli data/location-history.json trip_2025.gpx \
  --start 2025-01-01 --end 2025-12-31 --single-trip
```

TravelBoast treats this as **one journey**, not multiple segments.

---

## Notes on accuracy

- Timestamps are reconstructed using:
  ```
  point time = startTime + durationMinutesOffsetFromStartTime
  ```
- Tracks are **sorted chronologically**
- Some large jumps may appear due to:
  - flights
  - missing data
  - Google Timeline gaps

---

## Why iOS is different

Android exports usually contain:
- `latitudeE7`
- `longitudeE7`
- continuous point streams

iOS Google Maps Timeline exports use:
- `timelinePath[]`
- `geo:lat,lon` strings
- offset-based timestamps

Most existing tools **don’t handle this** — this one does.

---

## License

MIT — use it, fork it, improve it.

---

## Contributions

PRs welcome, especially for:
- gap smoothing
- downsampling
- flight detection
- monthly splits
- UI wrapper

If this helped you animate your travels — that’s the goal 🚀
