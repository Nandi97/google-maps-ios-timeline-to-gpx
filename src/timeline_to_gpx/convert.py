import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Optional

GEO_RE = re.compile(r"geo:([-+]?\d+(?:\.\d+)?),([-+]?\d+(?:\.\d+)?)")


@dataclass(frozen=True)
class Waypoint:
    lat: float
    lon: float
    time_utc_z: str
    name: str
    desc: str


@dataclass(frozen=True)
class TrackPoint:
    lat: float
    lon: float
    time_utc_z: str


@dataclass(frozen=True)
class Track:
    name: str
    points: list[TrackPoint]


def escape_xml(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def parse_iso(dt_str: str) -> datetime:
    """
    Supports:
      - 2026-01-04T04:00:00.000Z
      - 2014-11-10T11:13:27.049+03:00
    """
    s = dt_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    return datetime.fromisoformat(s)


def to_utc_z(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt_utc = dt.astimezone(timezone.utc)
    return dt_utc.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def extract_lat_lon(geo_str: str) -> Optional[tuple[float, float]]:
    m = GEO_RE.fullmatch(geo_str.strip())
    if not m:
        return None
    return float(m.group(1)), float(m.group(2))


def date_range_utc(start_date: str, end_date: str) -> tuple[datetime, datetime]:
    """
    Inclusive full days in UTC.
    """
    start_utc = datetime.fromisoformat(start_date + "T00:00:00+00:00")
    end_utc = datetime.fromisoformat(end_date + "T23:59:59+00:00")
    return start_utc, end_utc


def in_range(dt_utc: datetime, start_utc: datetime, end_utc: datetime) -> bool:
    return start_utc <= dt_utc <= end_utc


def convert_timeline_json_to_gpx(
    data: Iterable[dict[str, Any]],
    start_date: str = "2025-01-01",
    end_date: str = "2025-12-31",
) -> tuple[str, int, int]:
    """
    Converts:
      - visit.topCandidate.placeLocation -> GPX waypoints
      - timelinePath[].point (+ minutes offset) -> GPX tracks
    Filter:
      - include an item if its startTime (UTC) falls within [start_date..end_date]
    """
    start_utc, end_utc = date_range_utc(start_date, end_date)

    waypoints: list[Waypoint] = []
    tracks: list[Track] = []

    for idx, item in enumerate(data):
        start_str = item.get("startTime")
        if not start_str:
            continue

        try:
            start_dt = parse_iso(start_str)
        except ValueError:
            continue

        start_dt_utc = start_dt.astimezone(timezone.utc) if start_dt.tzinfo else start_dt.replace(tzinfo=timezone.utc)

        # Filter by item startTime
        if not in_range(start_dt_utc, start_utc, end_utc):
            continue

        # -------- visits -> waypoints --------
        visit = item.get("visit")
        if isinstance(visit, dict):
            top = visit.get("topCandidate") or {}
            if isinstance(top, dict):
                place_loc = top.get("placeLocation")
                if isinstance(place_loc, str):
                    latlon = extract_lat_lon(place_loc)
                    if latlon:
                        lat, lon = latlon
                        place_id = str(top.get("placeID", "UnknownPlace"))
                        semantic = str(top.get("semanticType", "Unknown"))
                        top_prob = str(top.get("probability", ""))
                        visit_prob = str(visit.get("probability", ""))

                        desc_parts = [
                            f"semanticType={semantic}",
                            f"topCandidateProbability={top_prob}",
                            f"visitProbability={visit_prob}",
                        ]

                        end_str = item.get("endTime")
                        if isinstance(end_str, str):
                            try:
                                end_dt = parse_iso(end_str)
                                desc_parts.append(f"endTime={to_utc_z(end_dt)}")
                            except ValueError:
                                pass

                        waypoints.append(
                            Waypoint(
                                lat=lat,
                                lon=lon,
                                time_utc_z=to_utc_z(start_dt),
                                name=place_id,
                                desc="; ".join(desc_parts),
                            )
                        )

        # -------- timelinePath -> track --------
        timeline_path = item.get("timelinePath")
        if isinstance(timeline_path, list) and timeline_path:
            pts: list[TrackPoint] = []

            for p in timeline_path:
                if not isinstance(p, dict):
                    continue
                point = p.get("point")
                if not isinstance(point, str):
                    continue

                latlon = extract_lat_lon(point)
                if not latlon:
                    continue

                off = p.get("durationMinutesOffsetFromStartTime")
                try:
                    off_min = int(off)
                except (TypeError, ValueError):
                    off_min = 0

                pt_time = start_dt + timedelta(minutes=off_min)
                lat, lon = latlon
                pts.append(TrackPoint(lat=lat, lon=lon, time_utc_z=to_utc_z(pt_time)))

            if pts:
                # A friendly name (you can change this to whatever you want)
                name = f"TimelinePath {start_dt_utc.date().isoformat()} #{idx+1}"
                tracks.append(Track(name=name, points=pts))

    gpx = build_gpx(waypoints, tracks)
    return gpx, len(waypoints), len(tracks)


def build_gpx(waypoints: list[Waypoint], tracks: list[Track]) -> str:
    lines: list[str] = []
    lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lines.append('<gpx version="1.1" creator="timeline-to-gpx" xmlns="http://www.topografix.com/GPX/1/1">')

    for w in waypoints:
        lines.append(f'  <wpt lat="{w.lat:.6f}" lon="{w.lon:.6f}">')
        lines.append(f'    <time>{w.time_utc_z}</time>')
        lines.append(f'    <name>{escape_xml(w.name)}</name>')
        lines.append(f'    <desc>{escape_xml(w.desc)}</desc>')
        lines.append('  </wpt>')

    for t in tracks:
        lines.append('  <trk>')
        lines.append(f'    <name>{escape_xml(t.name)}</name>')
        lines.append('    <trkseg>')
        for pt in t.points:
            lines.append(f'      <trkpt lat="{pt.lat:.6f}" lon="{pt.lon:.6f}">')
            lines.append(f'        <time>{pt.time_utc_z}</time>')
            lines.append('      </trkpt>')
        lines.append('    </trkseg>')
        lines.append('  </trk>')

    lines.append('</gpx>')
    return "\n".join(lines)

def convert_timeline_json_to_single_track_gpx(
    data: Iterable[dict[str, Any]],
    start_date: str = "2025-01-01",
    end_date: str = "2025-12-31",
    track_name: str = "My Trip (2025)",
) -> tuple[str, int]:
    """
    Makes ONE GPX track from all timelinePath points in range.
    (No waypoints; just a single continuous track.)
    """
    start_utc, end_utc = date_range_utc(start_date, end_date)

    all_pts: list[TrackPoint] = []

    for item in data:
        start_str = item.get("startTime")
        if not isinstance(start_str, str):
            continue

        try:
            start_dt = parse_iso(start_str)
        except ValueError:
            continue

        start_dt_utc = start_dt.astimezone(timezone.utc) if start_dt.tzinfo else start_dt.replace(tzinfo=timezone.utc)

        # Filter by item startTime (simple rule)
        if not in_range(start_dt_utc, start_utc, end_utc):
            continue

        timeline_path = item.get("timelinePath")
        if not isinstance(timeline_path, list) or not timeline_path:
            continue

        for p in timeline_path:
            if not isinstance(p, dict):
                continue

            point = p.get("point")
            if not isinstance(point, str):
                continue

            latlon = extract_lat_lon(point)
            if not latlon:
                continue

            off = p.get("durationMinutesOffsetFromStartTime")
            try:
                off_min = int(off)
            except (TypeError, ValueError):
                off_min = 0

            pt_time = start_dt + timedelta(minutes=off_min)
            lat, lon = latlon
            all_pts.append(TrackPoint(lat=lat, lon=lon, time_utc_z=to_utc_z(pt_time)))

    # Sort points by time (critical for a single “trip”)
    def _key(tp: TrackPoint) -> str:
        return tp.time_utc_z

    all_pts.sort(key=_key)

    gpx = build_gpx(waypoints=[], tracks=[Track(name=track_name, points=all_pts)])
    return gpx, len(all_pts)
