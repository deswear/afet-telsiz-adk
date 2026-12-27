"""Build data/shelters_istanbul.json, the offline copy of Istanbul's assembly areas.

Usage: python build_shelter_catalog.py path/to/assembly-points.geojson

The input is public/data/assembly-points.geojson from github.com/himmetaga/turkiye-afet-haritasi.
It holds AFAD records collected from the e-Devlet assembly area lookup. AFAD publishes no licence for
them, so the output is git-ignored and is not part of this MIT repository. See data/README.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from agent import OFFLINE_CATALOG_PATH, _bosphorus_side, _fold

SQUARE_METRES_PER_PERSON = 2.5


def _title(name: str) -> str:
    """Title case with the Turkish dotted and dotless i."""
    return " ".join(w[:1] + w[1:].replace("I", "ı").replace("İ", "i").lower() for w in name.split())


def build_catalog(geojson: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for feature in geojson["features"]:
        info = feature["properties"]
        capacity = int((info.get("areaSqM") or 0) / SQUARE_METRES_PER_PERSON)
        if info.get("city") != "İstanbul" or capacity < 1:
            continue
        lng, lat = feature["geometry"]["coordinates"]
        rows.append(
            {
                "shelter_id": info["id"].upper(),
                "name": info["name"].strip(),
                "district": _title(info["district"]),
                "side": _bosphorus_side(lat, lng, _fold(info["district"])),
                "lat": lat,
                "lng": lng,
                "capacity": capacity,
                "accessible": False,  # not in the source, shown as "unknown"
            }
        )
    return rows


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    rows = build_catalog(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    OFFLINE_CATALOG_PATH.parent.mkdir(exist_ok=True)
    OFFLINE_CATALOG_PATH.write_text(json.dumps({"shelters": rows}, ensure_ascii=False), encoding="utf-8")
    print(f"{len(rows)} assembly areas written to {OFFLINE_CATALOG_PATH}")


if __name__ == "__main__":
    main()
