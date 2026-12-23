from __future__ import annotations

import math
import os
import re
import urllib.error
import urllib.request
import json
from dataclasses import asdict, dataclass
from typing import Any

# 12 real Istanbul AFAD/IBB assembly parks (European & Anatolian shores) used when BigQuery is not configured.
SAMPLE_SHELTERS: list[dict[str, Any]] = [
    {
        "shelter_id": "SH-IST-001",
        "name": "Taksim Gezi Parkı Toplanma Alanı",
        "district": "Beyoğlu",
        "side": "europe",
        "lat": 41.0383,
        "lng": 28.9870,
        "capacity": 3500,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-002",
        "name": "Kadıköy Yoğurtçu Parkı Toplanma Alanı",
        "district": "Kadıköy",
        "side": "anatolia",
        "lat": 40.9855,
        "lng": 29.0372,
        "capacity": 2800,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-003",
        "name": "Beşiktaş Abbasağa Parkı Toplanma Alanı",
        "district": "Beşiktaş",
        "side": "europe",
        "lat": 41.0468,
        "lng": 29.0079,
        "capacity": 1900,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-004",
        "name": "Maçka Demokrasi Parkı Toplanma Alanı",
        "district": "Şişli",
        "side": "europe",
        "lat": 41.0445,
        "lng": 28.9942,
        "capacity": 4200,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-005",
        "name": "Üsküdar Meydanı Açık Alan",
        "district": "Üsküdar",
        "side": "anatolia",
        "lat": 41.0260,
        "lng": 29.0155,
        "capacity": 2200,
        "accessible": False,
    },
    {
        "shelter_id": "SH-IST-006",
        "name": "Üsküdar Fethi Paşa Korusu Toplanma Alanı",
        "district": "Üsküdar",
        "side": "anatolia",
        "lat": 41.0312,
        "lng": 29.0248,
        "capacity": 2400,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-007",
        "name": "Gülhane Parkı Toplanma Alanı",
        "district": "Fatih",
        "side": "europe",
        "lat": 41.0128,
        "lng": 28.9815,
        "capacity": 5200,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-008",
        "name": "Yıldız Parkı Toplanma Alanı",
        "district": "Beşiktaş",
        "side": "europe",
        "lat": 41.0489,
        "lng": 29.0150,
        "capacity": 6500,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-009",
        "name": "Bebek Parkı Toplanma Alanı",
        "district": "Beşiktaş",
        "side": "europe",
        "lat": 41.0764,
        "lng": 29.0439,
        "capacity": 1600,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-010",
        "name": "Göztepe 60. Yıl Parkı Toplanma Alanı",
        "district": "Kadıköy",
        "side": "anatolia",
        "lat": 40.9682,
        "lng": 29.0598,
        "capacity": 4800,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-011",
        "name": "Fenerbahçe Parkı Toplanma Alanı",
        "district": "Kadıköy",
        "side": "anatolia",
        "lat": 40.9680,
        "lng": 29.0358,
        "capacity": 4100,
        "accessible": True,
    },
    {
        "shelter_id": "SH-IST-012",
        "name": "Nakkaştepe Millet Bahçesi Toplanma Alanı",
        "district": "Üsküdar",
        "side": "anatolia",
        "lat": 41.0332,
        "lng": 29.0422,
        "capacity": 3600,
        "accessible": True,
    },
]

DISTRICT_COORDS: dict[str, tuple[float, float]] = {
    "taksim": (41.0369, 28.9850),
    "beyoglu": (41.0369, 28.9850),
    "beyoğlu": (41.0369, 28.9850),
    "istiklal": (41.0339, 28.9784),
    "galata": (41.0256, 28.9741),
    "kadikoy": (40.9901, 29.0292),
    "kadıköy": (40.9901, 29.0292),
    "besiktas": (41.0422, 29.0077),
    "beşiktaş": (41.0422, 29.0077),
    "sisli": (41.0602, 28.9877),
    "şişli": (41.0602, 28.9877),
    "macka": (41.0445, 28.9942),
    "maçka": (41.0445, 28.9942),
    "uskudar": (41.0265, 29.0152),
    "üsküdar": (41.0265, 29.0152),
    "fatih": (41.0186, 28.9497),
    "bakirkoy": (40.9819, 28.8772),
    "bakırköy": (40.9819, 28.8772),
    "sariyer": (41.1669, 29.0574),
    "sarıyer": (41.1669, 29.0574),
    "kartal": (40.8889, 29.1856),
    "maltepe": (40.9357, 29.1551),
    "pendik": (40.8794, 29.2581),
    "atasehir": (40.9923, 29.1244),
    "ataşehir": (40.9923, 29.1244),
    "umraniye": (41.0164, 29.1248),
    "ümraniye": (41.0164, 29.1248),
    "beykoz": (41.1325, 29.0922),
    "avcilar": (40.9792, 28.7214),
    "avcılar": (40.9792, 28.7214),
    "zeytinburnu": (40.9944, 28.9044),
    "kucukcekmece": (41.0005, 28.7805),
    "küçükçekmece": (41.0005, 28.7805),
    "eyupsultan": (41.0478, 28.9336),
    "eyüpsultan": (41.0478, 28.9336),
    "bahcelievler": (40.9975, 28.8506),
    "bahçelievler": (40.9975, 28.8506),
}

P1_KEYWORDS = re.compile(
    r"\b(enkaz|g[öo][çc]ük|yaral[ıi]|kanama|nefes|mahsur|yang[ıi]n|ambulans|hayati|"
    r"kaza|kalp|trapped|collapsed|bleeding|unconscious|injured|fire|life[- ]?threat|critical)\b",
    re.IGNORECASE,
)
P2_KEYWORDS = re.compile(
    r"\b(engelli|ya[şs]l[ıi]|tekerlekli|hamile|bebek|[çc]ocuk|kronik|hasta|"
    r"elderly|disabled|wheelchair|pregnant|infant|child|vulnerable|mobility)\b",
    re.IGNORECASE,
)
COORD_PAIR_RE = re.compile(r"\b(-?\d{1,2}\.\d{3,8})\s*[,;\s]\s*(-?\d{1,3}\.\d{3,8})\b")
PEOPLE_COUNT_RE = re.compile(
    r"\b(\d{1,3})\s*(?:ki[şs]i(?:lik)?|vatanda[şs]|yaral[ıi]|aile|engelli|ya[şs]l[ıi]|hamile|bebek|[çc]ocuk|hasta|people|persons|adults|children)\b",
    re.IGNORECASE,
)

DEFAULT_STATION_COORDS = (41.0369, 28.9850)


@dataclass(frozen=True)
class TriageResult:
    priority: str
    people_count: int
    requires_accessible_shelter: bool
    district: str
    lat: float
    lng: float
    coords_estimated: bool
    raw_report: str
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(r * c, 3)


def _extract_location(report_text: str, lat: float | None = None, lng: float | None = None) -> tuple[float, float, str, bool]:
    if lat is not None and lng is not None:
        return round(float(lat), 6), round(float(lng), 6), _detect_district(report_text), False

    match = COORD_PAIR_RE.search(report_text)
    if match:
        parsed_lat = float(match.group(1))
        parsed_lng = float(match.group(2))
        if -90.0 <= parsed_lat <= 90.0 and -180.0 <= parsed_lng <= 180.0:
            return round(parsed_lat, 6), round(parsed_lng, 6), _detect_district(report_text), False

    district = _detect_district(report_text)
    if district and district in DISTRICT_COORDS:
        d_lat, d_lng = DISTRICT_COORDS[district]
        return d_lat, d_lng, district, True

    return DEFAULT_STATION_COORDS[0], DEFAULT_STATION_COORDS[1], "taksim", True


def _detect_district(text: str) -> str:
    lowered = text.lower()
    for name in DISTRICT_COORDS:
        if name in lowered:
            return name
    return ""


def triage_emergency_report(report_text: str, lat: float | None = None, lng: float | None = None) -> dict[str, Any]:
    """Classify an evacuation/emergency report into P1, P2, or P3 priority."""
    cleaned = str(report_text or "").strip()
    if not cleaned:
        raise ValueError("report_text must not be empty")

    count_match = PEOPLE_COUNT_RE.search(cleaned)
    people_count = max(1, int(count_match.group(1))) if count_match else 1

    is_p1 = bool(P1_KEYWORDS.search(cleaned))
    is_p2 = bool(P2_KEYWORDS.search(cleaned))

    if is_p1:
        priority = "P1_LIFE_THREAT"
        summary = "Immediate life-safety hazard detected; trigger nearest dispatch and SOS alert."
    elif is_p2:
        priority = "P2_VULNERABLE_EVAC"
        summary = "Vulnerable passenger group detected; prefer accessible shelter and nearest vehicle."
    else:
        priority = "P3_GENERAL_EVAC"
        summary = "Standard evacuation request; route to nearest shelter with sufficient capacity."

    resolved_lat, resolved_lng, district, estimated = _extract_location(cleaned, lat=lat, lng=lng)
    result = TriageResult(
        priority=priority,
        people_count=people_count,
        requires_accessible_shelter=is_p2,
        district=district or "unknown",
        lat=resolved_lat,
        lng=resolved_lng,
        coords_estimated=estimated,
        raw_report=cleaned[:500],
        summary=summary,
    )
    return result.to_dict()


_BQ_CLIENT_CACHE: dict[str, Any] = {"project_id": None, "client": None}
_BQ_COUNT_CACHE: dict[str, int] = {}


def get_shelter_catalog_count(bq_client: Any = None, dataset_fqn: str | None = None) -> int:
    """Return total shelter row count in BigQuery (cached per dataset FQN) or offline catalog size."""
    project_id = os.environ.get("BQ_PROJECT_ID", "").strip()
    if bq_client is None or not project_id:
        return len(SAMPLE_SHELTERS)
    fqn = dataset_fqn or f"{project_id}.evac_dispatch.evac_shelters"
    if fqn in _BQ_COUNT_CACHE:
        return _BQ_COUNT_CACHE[fqn]
    try:
        rows = list(bq_client.query(f"SELECT COUNT(*) AS cnt FROM `{fqn}`").result())
        cnt = int(dict(rows[0])["cnt"]) if rows else len(SAMPLE_SHELTERS)
        if cnt > 0:
            _BQ_COUNT_CACHE[fqn] = cnt
            return cnt
    except Exception:
        pass
    return len(SAMPLE_SHELTERS)


def get_bigquery_client() -> Any:
    """Return a lazily cached BigQuery client when BQ_PROJECT_ID is configured, else None."""
    project_id = os.environ.get("BQ_PROJECT_ID", "").strip()
    if not project_id:
        return None
    if _BQ_CLIENT_CACHE["project_id"] == project_id and _BQ_CLIENT_CACHE["client"] is not None:
        return _BQ_CLIENT_CACHE["client"]
    try:
        from google.cloud import bigquery  # type: ignore

        client = bigquery.Client(project=project_id, location="EU")
        _BQ_CLIENT_CACHE["project_id"] = project_id
        _BQ_CLIENT_CACHE["client"] = client
        return client
    except Exception:
        return None


def build_bigquery_shelter_query(dataset_fqn: str = "evac_dispatch.evac_shelters") -> str:
    """Build a parameterized BigQuery GIS query using ST_DISTANCE, ST_GEOGPOINT, and Bosphorus-side ordering."""
    return (
        "SELECT\n"
        "  shelter_id,\n"
        "  name,\n"
        "  district,\n"
        "  side,\n"
        "  (side = @incident_side) AS same_side,\n"
        "  ST_Y(location) AS lat,\n"
        "  ST_X(location) AS lng,\n"
        "  capacity,\n"
        "  accessible,\n"
        "  ROUND(ST_DISTANCE(ST_GEOGPOINT(ST_X(location), ST_Y(location)), ST_GEOGPOINT(@lng, @lat)) / 1000.0, 3) AS distance_km\n"
        f"FROM `{dataset_fqn}`\n"
        "WHERE capacity >= @min_capacity\n"
        "  AND (@require_accessible = FALSE OR accessible = TRUE)\n"
        "ORDER BY CASE WHEN side = @incident_side THEN 0 ELSE 1 END, distance_km ASC, capacity DESC\n"
        "LIMIT @limit"
    )


def query_nearest_shelters(
    lat: float,
    lng: float,
    min_capacity: int = 1,
    require_accessible: bool = False,
    limit: int = 3,
    bq_client: Any = None,
    dataset_fqn: str | None = None,
) -> dict[str, Any]:
    """Find nearest assembly shelters via BigQuery (when configured) or offline Haversine fallback."""
    project_id = os.environ.get("BQ_PROJECT_ID", "").strip()
    fqn = dataset_fqn or (f"{project_id}.evac_dispatch.evac_shelters" if project_id else "evac_dispatch.evac_shelters")
    sql = build_bigquery_shelter_query(fqn)
    incident_side = _bosphorus_side(float(lat), float(lng))

    if bq_client is not None and project_id:
        try:
            from google.cloud import bigquery  # type: ignore

            job_config = bigquery.QueryJobConfig(
                query_parameters=[
                    bigquery.ScalarQueryParameter("lat", "FLOAT64", float(lat)),
                    bigquery.ScalarQueryParameter("lng", "FLOAT64", float(lng)),
                    bigquery.ScalarQueryParameter("incident_side", "STRING", incident_side),
                    bigquery.ScalarQueryParameter("min_capacity", "INT64", int(min_capacity)),
                    bigquery.ScalarQueryParameter("require_accessible", "BOOL", bool(require_accessible)),
                    bigquery.ScalarQueryParameter("limit", "INT64", int(limit)),
                ]
            )
            rows = [dict(row) for row in bq_client.query(sql, job_config=job_config).result()]
            return {
                "source": "bigquery",
                "catalog_count": get_shelter_catalog_count(bq_client=bq_client, dataset_fqn=fqn),
                "query": sql,
                "shelters": rows,
            }
        except Exception as exc:
            return {
                "source": "offline-fallback",
                "catalog_count": len(SAMPLE_SHELTERS),
                "fallback_reason": str(exc),
                "query": sql,
                "shelters": _rank_offline_shelters(lat, lng, min_capacity, require_accessible, limit),
            }

    return {
        "source": "offline-fallback",
        "catalog_count": len(SAMPLE_SHELTERS),
        "query": sql,
        "shelters": _rank_offline_shelters(lat, lng, min_capacity, require_accessible, limit),
    }


_ANATOLIA_DISTRICTS = {
    "adalar",
    "atasehir",
    "ataşehir",
    "beykoz",
    "cekmekoy",
    "çekmeköy",
    "kadikoy",
    "kadıköy",
    "kartal",
    "maltepe",
    "pendik",
    "sancaktepe",
    "sultanbeyli",
    "sile",
    "şile",
    "tuzla",
    "umraniye",
    "ümraniye",
    "uskudar",
    "üsküdar",
}

_BOSPHORUS_CENTERLINE = [
    (40.900, 28.950),
    (40.990, 29.005),
    (41.020, 29.009),
    (41.045, 29.026),
    (41.070, 29.050),
    (41.120, 29.073),
    (41.170, 29.095),
    (41.225, 29.120),
]


def _bosphorus_side(lat: float, lng: float, district: str = "") -> str:
    """Classify an Istanbul coordinate/district as 'anatolia' or 'europe' relative to the Bosphorus."""
    dn = district.strip().lower()
    if dn in _ANATOLIA_DISTRICTS:
        return "anatolia"
    pts = _BOSPHORUS_CENTERLINE
    if lat <= pts[0][0]:
        border_lng = pts[0][1]
    elif lat >= pts[-1][0]:
        border_lng = pts[-1][1]
    else:
        border_lng = pts[-1][1]
        for (lat0, lng0), (lat1, lng1) in zip(pts, pts[1:]):
            if lat0 <= lat <= lat1:
                t = (lat - lat0) / (lat1 - lat0)
                border_lng = lng0 + t * (lng1 - lng0)
                break
    return "anatolia" if lng >= border_lng else "europe"


def _rank_offline_shelters(
    lat: float,
    lng: float,
    min_capacity: int,
    require_accessible: bool,
    limit: int,
) -> list[dict[str, Any]]:
    incident_side = _bosphorus_side(float(lat), float(lng))
    candidates: list[dict[str, Any]] = []
    for item in SAMPLE_SHELTERS:
        if item["capacity"] < int(min_capacity):
            continue
        if require_accessible and not item["accessible"]:
            continue
        enriched = dict(item)
        enriched["distance_km"] = haversine_km(float(lat), float(lng), item["lat"], item["lng"])
        enriched["same_side"] = item.get("side") == incident_side
        candidates.append(enriched)

    candidates.sort(key=lambda s: (0 if s["same_side"] else 1, s["distance_km"], -s["capacity"]))
    return candidates[: max(1, int(limit))]


def _post_json(url: str, payload: dict[str, Any], timeout_s: float = 5.0) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def dispatch_evacuation(
    report: dict[str, Any],
    shelter: dict[str, Any],
    dispatch_base_url: str | None = None,
    dry_run: bool = True,
    driver_id: str = "drv-1",
) -> dict[str, Any]:
    """Prepare or execute TaksiTelsiz /api/jobs (nearest) and /api/sos (for P1) calls."""
    priority = report["priority"]
    job_payload = {
        "customerText": f"[{priority}] {report['raw_report']} | Hedef: {shelter['name']} ({report['lat']}, {report['lng']})",
        "customerPhone": "",
        "source": "afet-telsiz-adk",
        "selectionMode": "nearest",
    }

    sos_payload = None
    if priority == "P1_LIFE_THREAT":
        sos_payload = {
            "driverId": driver_id,
            "lat": report["lat"],
            "lng": report["lng"],
            "note": f"P1 AFET SOS: {report['raw_report'][:180]} -> {shelter['name']}",
            "silent": False,
        }

    base_url = (dispatch_base_url or os.environ.get("TAKSI_TELSIZ_URL", "")).rstrip("/")
    result: dict[str, Any] = {
        "dry_run": bool(dry_run or not base_url),
        "target_url": base_url or "dry-run://local",
        "job_payload": job_payload,
        "sos_payload": sos_payload,
        "job_response": None,
        "sos_response": None,
    }

    if not dry_run and base_url:
        try:
            job_resp = _post_json(f"{base_url}/api/jobs", job_payload)
            result["job_response"] = job_resp
            offered_id = (job_resp.get("job") or {}).get("offeredDriverId")
            if sos_payload is not None:
                if offered_id:
                    sos_payload["driverId"] = offered_id
                result["sos_response"] = _post_json(f"{base_url}/api/sos", sos_payload)
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            result["error"] = str(exc)

    return result


def run_evacuation_pipeline(
    report_text: str,
    lat: float | None = None,
    lng: float | None = None,
    dry_run: bool = True,
    dispatch_base_url: str | None = None,
    bq_client: Any = None,
) -> dict[str, Any]:
    """Run the full 3-stage evacuation pipeline: triage -> shelter lookup -> dispatch."""
    triage = triage_emergency_report(report_text, lat=lat, lng=lng)
    shelter_lookup = query_nearest_shelters(
        lat=triage["lat"],
        lng=triage["lng"],
        min_capacity=triage["people_count"],
        require_accessible=triage["requires_accessible_shelter"],
        limit=3,
        bq_client=bq_client,
    )
    shelters = shelter_lookup["shelters"]
    if not shelters:
        # Relax accessibility filter if no accessible shelter matches capacity
        shelter_lookup = query_nearest_shelters(
            lat=triage["lat"],
            lng=triage["lng"],
            min_capacity=1,
            require_accessible=False,
            limit=3,
            bq_client=bq_client,
        )
        shelters = shelter_lookup["shelters"]

    selected_shelter = shelters[0]
    dispatch_result = dispatch_evacuation(
        report=triage,
        shelter=selected_shelter,
        dispatch_base_url=dispatch_base_url,
        dry_run=dry_run,
    )

    return {
        "triage": triage,
        "shelter_source": shelter_lookup["source"],
        "selected_shelter": selected_shelter,
        "alternative_shelters": shelters[1:],
        "bigquery_sql": shelter_lookup["query"],
        "dispatch": dispatch_result,
    }


def build_adk_agent(model: str = "gemini-2.5-flash") -> Any:
    """Create the Google ADK SequentialAgent pipeline when google-adk is installed."""
    from google.adk.agents import LlmAgent, SequentialAgent  # type: ignore

    triage_agent = LlmAgent(
        name="evac_triage_agent",
        model=model,
        instruction=(
            "Classify incoming emergency or evacuation reports into P1_LIFE_THREAT, "
            "P2_VULNERABLE_EVAC, or P3_GENERAL_EVAC using triage_emergency_report."
        ),
        tools=[triage_emergency_report],
    )

    shelter_agent = LlmAgent(
        name="evac_shelter_agent",
        model=model,
        instruction=(
            "Query the nearest safe assembly shelter with sufficient capacity using "
            "query_nearest_shelters (BigQuery GEOGRAPHY ST_DISTANCE)."
        ),
        tools=[query_nearest_shelters],
    )

    dispatch_agent = LlmAgent(
        name="evac_dispatch_agent",
        model=model,
        instruction=(
            "Create a nearest-vehicle dispatch job and trigger an SOS alert for P1 reports "
            "via dispatch_evacuation."
        ),
        tools=[dispatch_evacuation],
    )

    return SequentialAgent(
        name="afet_telsiz_evac_pipeline",
        sub_agents=[triage_agent, shelter_agent, dispatch_agent],
    )


# Expose `root_agent` only when google-adk is available in the runtime.
try:
    root_agent = build_adk_agent(os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"))
except ImportError:
    root_agent = None


if __name__ == "__main__":
    sample = "Kadikoy Iskele onunde deprem sonrasi 3 kisilik yarali aile var, acil tahliye lazim"
    print(json.dumps(run_evacuation_pipeline(sample, dry_run=True), ensure_ascii=False, indent=2))
