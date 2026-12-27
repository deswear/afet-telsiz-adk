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

# Approximate centre of each of Istanbul's 39 districts, plus well-known neighbourhoods.
# Keys are ASCII-folded (see _fold), so "Kadıköy", "KADIKÖY" and "Kadikoy" all match "kadikoy".
DISTRICT_COORDS: dict[str, tuple[float, float]] = {
    "taksim": (41.0369, 28.9850),
    "istiklal": (41.0339, 28.9784),
    "galata": (41.0256, 28.9741),
    "macka": (41.0445, 28.9942),
    "adalar": (40.8745, 29.1290),
    "arnavutkoy": (41.1850, 28.7400),
    "atasehir": (40.9923, 29.1244),
    "avcilar": (40.9792, 28.7214),
    "bagcilar": (41.0390, 28.8567),
    "bahcelievler": (40.9975, 28.8506),
    "bakirkoy": (40.9819, 28.8772),
    "basaksehir": (41.0930, 28.8020),
    "bayrampasa": (41.0460, 28.9110),
    "besiktas": (41.0422, 29.0077),
    "beykoz": (41.1325, 29.0922),
    "beylikduzu": (41.0010, 28.6410),
    "beyoglu": (41.0369, 28.9850),
    "buyukcekmece": (41.0200, 28.5850),
    "catalca": (41.1430, 28.4610),
    "cekmekoy": (41.0330, 29.1780),
    "esenler": (41.0435, 28.8760),
    "esenyurt": (41.0340, 28.6800),
    "eyupsultan": (41.0478, 28.9336),
    "fatih": (41.0186, 28.9497),
    "gaziosmanpasa": (41.0580, 28.9120),
    "gungoren": (41.0220, 28.8760),
    "kadikoy": (40.9901, 29.0292),
    "kagithane": (41.0810, 28.9730),
    "kartal": (40.8889, 29.1856),
    "kucukcekmece": (41.0005, 28.7805),
    "maltepe": (40.9357, 29.1551),
    "pendik": (40.8794, 29.2581),
    "sancaktepe": (41.0020, 29.2310),
    "sariyer": (41.1669, 29.0574),
    "silivri": (41.0740, 28.2480),
    "sile": (41.1760, 29.6130),
    "sisli": (41.0602, 28.9877),
    "sultanbeyli": (40.9610, 29.2700),
    "sultangazi": (41.1060, 28.8680),
    "tuzla": (40.8160, 29.3030),
    "umraniye": (41.0164, 29.1248),
    "uskudar": (41.0265, 29.0152),
    "zeytinburnu": (40.9944, 28.9044),
}

# Neighbourhoods in DISTRICT_COORDS that lie inside a listed district, so "Beyoğlu, Taksim" is one place, not two.
_PARENT_DISTRICT = {"taksim": "beyoglu", "istiklal": "beyoglu", "galata": "beyoglu", "macka": "sisli"}

_FOLD_TABLE = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛI’", "cgiosuaiucgiosuaiui'")


def _fold(text: str) -> str:
    """Lowercase and strip Turkish diacritics so one ASCII pattern covers every spelling."""
    return text.translate(_FOLD_TABLE).lower()


# A district name may carry a Turkish case ending ("Kartal'da", "Tuzladaki"), but must not match
# inside an unrelated word ("silecek" is not Şile).
_DISTRICT_RE = re.compile(
    r"\b(" + "|".join(DISTRICT_COORDS) + r")"
    r"(?:'?(?:[dt][ae](?:n|ki(?:ler)?)?|y?[aeiu]|n?[iu]n|l[iu](?:y[iu]m|y[iu]z)?))?\b"
)

# All patterns below run on _fold()ed text. Turkish nouns keep their stem and take suffixes
# ("enkaz" -> "enkazin", "yarali" -> "yaralilar"), so stems are matched with \w*.
P1_KEYWORDS = re.compile(
    r"\b(?:enkaz\w*|gocu[kg]\w*|yarali\w*|yaralan\w*|kanama\w*|kaniyor|nefes\w*|mahsur\w*|yangin\w*|"
    r"ambulans\w*|hayati|kaza(?:da|dan|si|sinda|sindan|lar|larda|ya|yi|zede\w*)?|kalp|kalb\w*|yikil\w*|"
    r"(?:bina|ev|apartman|duvar|cati|tavan|kopru)\w*\s+(?:\w+\s+)?coktu\w*|cokme|coken|cokmus|"
    r"trapped|collaps\w*|bleeding|unconscious|injur\w*|wounded|fires?|burning|rubble|debris|buried|crushed|"
    r"heart attack|life[- ]?threat\w*|critical)\b"
)
# "çöktü" (collapsed) and "çoktu" (there were many) fold to the same ASCII, so check the original spelling.
_COLLAPSE_TR_RE = re.compile(r"\bçök\w*", re.IGNORECASE)
# Only a threat word that is itself negated is dropped. Missing help ("no ambulance", "no fire truck")
# is not a negated threat, and any other threat in the report still makes it P1.
_NEGATED_THREAT_RE = re.compile(
    r"\b(?:no|not|without)\s+(?:any\s+|a\s+|one\s+(?:is\s+|was\s+)?)?"
    r"(?:fires?(?!\s*(?:truck|engine|brigade|fighter|department|crew|service|team|escape|exit|extinguisher))|"
    r"injur(?:y|ies|ed)|wounded|bleeding|trapped)\b"
    r"|\b(?:yarali|yangin|kanama|enkaz|gocuk)\s+yok\b(?!\s+mu)"
)
P2_KEYWORDS = re.compile(
    r"\b(?:engelli\w*|yasli\w*|tekerlekli|hamile\w*|bebek\w*|cocu[kg]\w*|kronik|hasta(?!ne)\w*|"
    r"elderly|disabled|wheelchairs?|pregnant|infants?|child(?:ren)?|vulnerable|mobility)\b"
)
COORD_PAIR_RE = re.compile(r"\b(-?\d{1,2}\.\d{3,8})\s*[,;\s]\s*(-?\d{1,3}\.\d{3,8})\b")
_TR_NUMBER_WORDS = {
    "bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
    "on": 10, "yirmi": 20, "otuz": 30, "kirk": 40, "elli": 50, "altmis": 60, "yetmis": 70, "seksen": 80,
    "doksan": 90, "yuz": 100,
}
_EN_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
}
_NUMBER_WORDS = {**_TR_NUMBER_WORDS, **_EN_NUMBER_WORDS}


def _number_phrase(words: dict[str, int], joiner: str) -> str:
    word = "(?:" + "|".join(words) + ")"
    return rf"{word}(?:{joiner}{word}){{0,5}}"


# One describing word may stand between the number and the noun ("3 old people", "3 agir yarali").
_TR_PEOPLE = (
    r"(?:(?:agir|hafif|kucuk)\s+)?"
    r"(?:kisi|vatandas|yarali|aile|engelli|yasli|hamile|bebek|cocu[kg]|hasta(?!ne)|kadin|erkek|yetiskin|ogrenci)\w*"
)
_EN_PEOPLE = (
    r"(?:(?:more|other|old|young|small|little|family)\s+)?"
    r"(?:people|persons?|adults?|child(?:ren)?|kids?|bab(?:y|ies)|infants?|m[ae]n|wom[ae]n|"
    r"elderly|seniors?|disabled|pregnant|wheelchair\s+users?|injured|wounded|trapped|"
    r"victims?|patients?|members?|residents?|students?)"
)
_TR_NUMBER = _number_phrase(_TR_NUMBER_WORDS, r"[ -]+")
_EN_NUMBER = _number_phrase(_EN_NUMBER_WORDS, r"(?: +(?:and|or) +|[ -]+)")
# Number words only pair with nouns of their own language: "on" is ten in Turkish, a preposition in English.
PEOPLE_COUNT_RE = re.compile(
    rf"\b(?:(?P<digits>\d{{1,3}})\s*(?:{_TR_PEOPLE}|{_EN_PEOPLE})"
    rf"|(?P<tr>{_TR_NUMBER})\s+{_TR_PEOPLE}|(?P<en>{_EN_NUMBER})\s+{_EN_PEOPLE})\b"
)
# "3 people trapped, no, 5": a bare number counts only right after a correction word and before a pause.
# "no" needs its comma, because "No 5" is a street number.
_CORRECTION_RE = re.compile(
    r"(?:\s+[a-z']+){0,4}[\s,.;:-]*\b"
    r"(?:no\s*,|(?:no\s*,?\s*)?(?:sorry|wait|correction|actually|i mean|make that|hayir|pardon)\b[\s,:]*)\s*"
    rf"(?:(?P<digits>\d{{1,3}})|(?P<tr>{_TR_NUMBER})|(?P<en>{_EN_NUMBER}))(?=\s*(?:[,;!?]|\.(?!\d)|$))"
)
# Groups that can be added up when a report joins them with "and"/"ve". Words such as "people" or
# "injured" are left out, because they can include the other group.
_GROUPS = (
    ("adult", re.compile(r"\b(?:adults?|yetiskin\w*)$")),
    ("man", re.compile(r"\b(?:m[ae]n|erkek\w*)$")),
    ("woman", re.compile(r"\b(?:wom[ae]n|kadin\w*)$")),
    ("child", re.compile(r"\b(?:child(?:ren)?|kids?|cocu[kg]\w*)$")),
    ("baby", re.compile(r"\b(?:bab(?:y|ies)|infants?|bebek\w*)$")),
    ("elderly", re.compile(r"\b(?:elderly|seniors?|yasli\w*)$")),
)
_GROUP_LINK_RE = re.compile(r"\s*(?:,|,?\s*(?P<and>and|ve))\s*")

DEFAULT_STATION_COORDS = (41.0369, 28.9850)


@dataclass(frozen=True)
class TriageResult:
    priority: str
    people_count: int
    people_counts_mentioned: list[int]
    requires_accessible_shelter: bool
    district: str
    lat: float
    lng: float
    coords_estimated: bool
    location_recognized: bool
    places_mentioned: list[str]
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


def _extract_location(
    report_text: str, lat: float | None = None, lng: float | None = None
) -> tuple[float, float, str, bool, bool]:
    """Return (lat, lng, district, coords_estimated, location_recognized)."""
    places = _detect_places(report_text)
    # Two different districts in one report: do not guess which one the caller is in.
    district = places[0] if len(places) == 1 else ""
    if lat is not None and lng is not None:
        return round(float(lat), 6), round(float(lng), 6), district, False, True

    match = COORD_PAIR_RE.search(report_text)
    if match:
        parsed_lat = float(match.group(1))
        parsed_lng = float(match.group(2))
        if -90.0 <= parsed_lat <= 90.0 and -180.0 <= parsed_lng <= 180.0:
            return round(parsed_lat, 6), round(parsed_lng, 6), district, False, True

    if district:
        d_lat, d_lng = DISTRICT_COORDS[district]
        return d_lat, d_lng, district, True, True

    # No usable location: keep a city-centre placeholder so the pipeline can answer, but flag it.
    return DEFAULT_STATION_COORDS[0], DEFAULT_STATION_COORDS[1], "", True, False


def _detect_places(text: str) -> list[str]:
    """Return the places named in the report, one per district, in the order they appear."""
    by_district: dict[str, str] = {}
    for match in _DISTRICT_RE.finditer(_fold(text)):
        place = match.group(1)
        by_district.setdefault(_PARENT_DISTRICT.get(place, place), place)
    return list(by_district.values())


def _number_from_words(phrase: str) -> int:
    """Read "yirmi bes" as 25 and "iki yuz" as 200. A range ("iki uc", "two or three") gives its upper end."""
    numbers: list[int] = []
    previous = 0
    for value in (_NUMBER_WORDS[w] for w in re.findall(r"[a-z]+", phrase) if w in _NUMBER_WORDS):
        if value == 100 and 0 < previous < 10:
            numbers[-1] *= 100
        elif value < 10 <= previous or 10 <= value < 100 == previous:
            numbers[-1] += value
        else:
            numbers.append(value)
        previous = value
    return max(numbers)


def _matched_number(match: re.Match[str]) -> int:
    if match["digits"]:
        return max(1, int(match["digits"]))
    return _number_from_words(match["tr"] or match["en"])


def _sum_of_groups(folded: str, matches: list[re.Match[str]]) -> tuple[int, set[int]]:
    """Add up groups like "2 men, 1 woman and 3 children". Return the largest sum and the matches in it."""
    best, members = 0, set()
    chain: list[int] = []
    names: set[str] = set()
    joined = False
    for i, match in enumerate(matches):
        name = next((n for n, pattern in _GROUPS if pattern.search(match[0])), "")
        link = _GROUP_LINK_RE.fullmatch(folded, matches[i - 1].end(), match.start()) if chain else None
        if not name or not link or name in names:
            chain, names, joined = [], set(), False
        if name:
            chain.append(i)
            names.add(name)
            joined = joined or bool(link and link["and"] and len(chain) > 1)
        # Adults already include men and women.
        overlap = "adult" in names and names & {"man", "woman"}
        total = sum(_matched_number(matches[k]) for k in chain)
        if joined and not overlap and total > best:
            best, members = total, set(chain)
    return best, members


def _detect_people(text: str) -> tuple[int, list[int]]:
    """Return the number of people to plan for and the different numbers named in the report, in order."""
    folded = _fold(text)
    matches = list(PEOPLE_COUNT_RE.finditer(folded))
    group_total, members = _sum_of_groups(folded, matches)
    counts: list[int] = []
    for i, match in enumerate(matches):
        number = _matched_number(match)
        # "bir" and "one" are mostly articles ("bir kadin", "no one injured"), and 1 is the default anyway.
        if match["digits"] or number > 1 or i in members:
            counts.append(number)
        correction = _CORRECTION_RE.match(folded, match.end())
        if correction:
            counts.append(_matched_number(correction))
    # The highest number is the safe one, because it sets the shelter capacity.
    return max([1, group_total, *counts]), list(dict.fromkeys(counts))


def _is_life_threat(report_text: str) -> bool:
    remaining = _NEGATED_THREAT_RE.sub(" ", _fold(report_text))
    return bool(P1_KEYWORDS.search(remaining) or _COLLAPSE_TR_RE.search(report_text))


def triage_emergency_report(report_text: str, lat: float | None = None, lng: float | None = None) -> dict[str, Any]:
    """Classify an evacuation/emergency report into P1, P2, or P3 priority."""
    cleaned = str(report_text or "").strip()
    if not cleaned:
        raise ValueError("report_text must not be empty")

    folded = _fold(cleaned)
    people_count, people_counts = _detect_people(cleaned)

    is_p1 = _is_life_threat(cleaned)
    is_p2 = bool(P2_KEYWORDS.search(folded))

    if is_p1:
        priority = "P1_LIFE_THREAT"
        summary = "Immediate life-safety hazard detected; trigger nearest dispatch and SOS alert."
    elif is_p2:
        priority = "P2_VULNERABLE_EVAC"
        summary = "Vulnerable passenger group detected; prefer accessible shelter and nearest vehicle."
    else:
        priority = "P3_GENERAL_EVAC"
        summary = "Standard evacuation request; route to nearest shelter with sufficient capacity."

    resolved_lat, resolved_lng, district, estimated, recognized = _extract_location(cleaned, lat=lat, lng=lng)
    places = _detect_places(cleaned)
    if not recognized and len(places) > 1:
        summary += (
            f" More than one place mentioned ({', '.join(places)}): the coordinates and shelters are a Taksim "
            "placeholder. Ask which one the caller is in before routing anyone."
        )
    elif not recognized:
        summary += (
            " Location not recognised: the coordinates and shelters are a Taksim placeholder. "
            "Ask for the district or coordinates before routing anyone."
        )
    if people_count > max(people_counts, default=1):
        summary += (
            f" Several groups of people mentioned: added up to {people_count}. Confirm the total with the caller."
        )
    elif len(people_counts) > 1:
        summary += (
            f" More than one number of people mentioned ({', '.join(map(str, people_counts))}): the highest, "
            f"{people_count}, is used. Confirm the total with the caller."
        )
    result = TriageResult(
        priority=priority,
        people_count=people_count,
        people_counts_mentioned=people_counts,
        requires_accessible_shelter=is_p2,
        district=district or "unknown",
        lat=resolved_lat,
        lng=resolved_lng,
        coords_estimated=estimated,
        location_recognized=recognized,
        places_mentioned=places,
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
    if not report.get("location_recognized", True):
        # The coordinates are a placeholder, so there is no address to send a vehicle to.
        return {
            "dry_run": bool(dry_run),
            "target_url": None,
            "held": "location_not_recognised",
            "job_payload": None,
            "sos_payload": None,
            "job_response": None,
            "sos_response": None,
        }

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
