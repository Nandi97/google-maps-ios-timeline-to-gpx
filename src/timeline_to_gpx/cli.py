# src/timeline_to_gpx/cli.py

import argparse
import json
from pathlib import Path

from .convert import (
    convert_timeline_json_to_gpx,
    convert_timeline_json_to_single_track_gpx,
)


def main() -> int:
    ap = argparse.ArgumentParser(
        prog="timeline-to-gpx",
        description="Convert Google Timeline (iOS JSON export) to GPX.",
    )

    ap.add_argument(
        "input_json",
        help="Path to input JSON file (array of objects), e.g. data/location-history.json",
    )
    ap.add_argument(
        "output_gpx",
        help="Path to output GPX file, e.g. output_2025.gpx",
    )
    ap.add_argument(
        "--start",
        default="2025-01-01",
        help="Start date YYYY-MM-DD (default: 2025-01-01)",
    )
    ap.add_argument(
        "--end",
        default="2025-12-31",
        help="End date YYYY-MM-DD (default: 2025-12-31)",
    )
    ap.add_argument(
        "--single-trip",
        action="store_true",
        help="Merge all timelinePath points into ONE GPX track (best for apps like TravelBoast).",
    )

    args = ap.parse_args()

    in_path = Path(args.input_json)
    out_path = Path(args.output_gpx)

    if not in_path.exists():
        raise SystemExit(f"Input file not found: {in_path}")

    # Load JSON
    try:
        data = json.loads(in_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"Invalid JSON in {in_path}: {e}")

    if not isinstance(data, list):
        raise SystemExit("Input JSON must be an array of objects.")

    # Convert
    if args.single_trip:
        gpx, pt_count = convert_timeline_json_to_single_track_gpx(
            data,
            start_date=args.start,
            end_date=args.end,
            track_name=f"Trip {args.start} to {args.end}",
        )
        out_path.write_text(gpx, encoding="utf-8")
        print(f"✅ Wrote 1 single track with {pt_count} points to: {out_path}")
    else:
        gpx, wpt_count, trk_count = convert_timeline_json_to_gpx(
            data,
            start_date=args.start,
            end_date=args.end,
        )
        out_path.write_text(gpx, encoding="utf-8")
        print(f"✅ Wrote {wpt_count} waypoints + {trk_count} tracks to: {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
