from __future__ import annotations

import hmac
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import ai_triage
from agent import (
    SAMPLE_SHELTERS,
    build_drill_request,
    dispatch_evacuation,
    find_shelters,
    get_bigquery_client,
    get_shelter_catalog_count,
    triage_emergency_report,
)
from eval_benchmark import run_benchmark
from eval_hard import run_hard_benchmark

DRILL_DESK_URL = "https://taksi-telsiz-382722681382.europe-west1.run.app"
STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_BODY_BYTES = 128 * 1024
LIVE_RATE_WINDOW_SEC = 600
LIVE_RATE_MAX_REQUESTS = 5

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".hocon": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}

CORS_SUFFIXES = {".json", ".hocon", ".js", ".mjs", ".css"}

_live_rate_lock = threading.Lock()
_live_rate_buckets: dict[str, list[float]] = {}

HEALTH_CATALOG_TTL_SEC = 300.0
HEALTH_BQ_WAIT_SEC = 1.5
_HEALTH_CATALOG_LOCK = threading.Lock()
_HEALTH_CATALOG_CACHE: dict[str, Any] = {
    "count": None,
    "fetched_at": 0.0,
    "refreshing": False,
}


def _get_health_catalog_count(bq_configured: bool) -> tuple[int, bool]:
    """Return cached BigQuery shelter catalog count without blocking /health on cold start."""
    if not bq_configured:
        return len(SAMPLE_SHELTERS), False
    now = time.monotonic()
    need_spawn = False
    cached_count: int | None = None
    with _HEALTH_CATALOG_LOCK:
        cached_count = _HEALTH_CATALOG_CACHE["count"]
        age = now - float(_HEALTH_CATALOG_CACHE["fetched_at"])
        if cached_count is not None and age < HEALTH_CATALOG_TTL_SEC:
            return int(cached_count), False
        if not _HEALTH_CATALOG_CACHE["refreshing"]:
            _HEALTH_CATALOG_CACHE["refreshing"] = True
            need_spawn = True

    done_evt = threading.Event()
    if need_spawn:
        def _refresh() -> None:
            try:
                cnt = int(get_shelter_catalog_count(get_bigquery_client()))
                with _HEALTH_CATALOG_LOCK:
                    _HEALTH_CATALOG_CACHE["count"] = cnt
                    _HEALTH_CATALOG_CACHE["fetched_at"] = time.monotonic()
            except Exception:
                pass
            finally:
                with _HEALTH_CATALOG_LOCK:
                    _HEALTH_CATALOG_CACHE["refreshing"] = False
                done_evt.set()

        t = threading.Thread(target=_refresh, name="afet-health-bq-refresh", daemon=True)
        t.start()
        done_evt.wait(timeout=HEALTH_BQ_WAIT_SEC)
    else:
        deadline = time.monotonic() + HEALTH_BQ_WAIT_SEC
        while time.monotonic() < deadline:
            with _HEALTH_CATALOG_LOCK:
                if not _HEALTH_CATALOG_CACHE["refreshing"]:
                    break
            time.sleep(0.05)

    with _HEALTH_CATALOG_LOCK:
        final_count = _HEALTH_CATALOG_CACHE["count"]
        pending = bool(_HEALTH_CATALOG_CACHE["refreshing"])
    if final_count is not None:
        return int(final_count), pending
    return len(SAMPLE_SHELTERS), pending


def _check_live_rate_limit(client_ip: str) -> tuple[bool, int]:
    now = time.monotonic()
    with _live_rate_lock:
        recent = [t for t in _live_rate_buckets.get(client_ip, []) if now - t < LIVE_RATE_WINDOW_SEC]
        if len(recent) >= LIVE_RATE_MAX_REQUESTS:
            retry_after = max(1, int(LIVE_RATE_WINDOW_SEC - (now - recent[0])))
            _live_rate_buckets[client_ip] = recent
            return False, retry_after
        recent.append(now)
        _live_rate_buckets[client_ip] = recent
        return True, 0


def _mask_bigquery_project(sql: str) -> str:
    project_id = os.environ.get("BQ_PROJECT_ID", "").strip()
    if project_id and f"{project_id}." in sql:
        return sql.replace(f"{project_id}.", "<GCP_PROJECT>.")
    return sql


def _needs_cors(rel_path: str, suffix: str) -> bool:
    return (
        suffix in CORS_SUFFIXES
        or rel_path.startswith(".well-known/")
        or rel_path.startswith("bridge/")
    )


def _resolve_static(url_path: str) -> Path | None:
    rel = unquote(url_path).lstrip("/")
    if not rel or rel == "index.html":
        rel = "index.html"
    candidate = (STATIC_DIR / rel).resolve()
    try:
        candidate.relative_to(STATIC_DIR.resolve())
    except ValueError:
        return None
    if candidate.is_file():
        return candidate
    return None


def _run_traced_pipeline(report_text: str, lat: float | None = None, lng: float | None = None, dry_run: bool = True, wait_for_ai: bool = True) -> dict[str, Any]:
    t0 = time.perf_counter()
    triage = triage_emergency_report(report_text, lat=lat, lng=lng)
    triage = ai_triage.second_reading(triage, report_text) if wait_for_ai else ai_triage.mark_pending(triage)
    triage_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    t1 = time.perf_counter()
    bq_client = get_bigquery_client()
    shelter_lookup = find_shelters(triage, bq_client=bq_client)
    shelters = shelter_lookup["shelters"]
    shelter_ms = round((time.perf_counter() - t1) * 1000.0, 3)

    selected = shelters[0]
    t2 = time.perf_counter()
    dispatch_result = dispatch_evacuation(report=triage, shelter=selected, dry_run=dry_run)
    dispatch_ms = round((time.perf_counter() - t2) * 1000.0, 3)

    return {
        "triage": triage,
        "shelter_source": shelter_lookup["source"],
        "shelter_catalog_count": shelter_lookup.get("catalog_count", 0),
        "selected_shelter": selected,
        "alternative_shelters": shelters[1:],
        "bigquery_sql": _mask_bigquery_project(shelter_lookup["query"]),
        "accessibility_unverified": shelter_lookup["accessibility_unverified"],
        "dispatch": dispatch_result,
        "drill_request": build_drill_request(triage, selected),
        "trace": {
            "triage_ms": triage_ms,
            "shelter_ms": shelter_ms,
            "dispatch_ms": dispatch_ms,
            "total_ms": round(triage_ms + shelter_ms + dispatch_ms, 3),
        },
    }


class AfetTelsizHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_bytes(self, status: int, content_type: str, body: bytes, cors_open: bool = False, allow_cross_origin_frame: bool = False) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if not allow_cross_origin_frame:
            self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "no-referrer")
        if cors_open:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
            "worker-src 'self' blob:; connect-src 'self' https: http://127.0.0.1:* http://localhost:*; "
            "frame-src 'self' https://taksi-telsiz-382722681382.europe-west1.run.app; img-src 'self' data:;",
        )
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, Any], cors_open: bool = False) -> None:
        self._send_bytes(
            status,
            "application/json; charset=utf-8",
            json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            cors_open=cors_open,
        )

    def do_OPTIONS(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        rel = unquote(path).lstrip("/")
        suffix = Path(rel).suffix.lower()
        if _needs_cors(rel, suffix) or path == "/api/eval":
            return self._send_bytes(204, "text/plain; charset=utf-8", b"", cors_open=True)
        return self._send_json(404, {"error": "Not found"})

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/health":
            bq_configured = bool(os.environ.get("BQ_PROJECT_ID", "").strip())
            live_token_set = bool(os.environ.get("AFET_LIVE_DISPATCH_TOKEN", "").strip())
            catalog_count, catalog_pending = _get_health_catalog_count(bq_configured)
            health_payload: dict[str, Any] = {
                "ok": True,
                "service": "afet-telsiz-adk",
                "bigqueryConfigured": bq_configured,
                "distanceEngine": "bigquery-st-distance" if bq_configured else "offline-haversine-fallback",
                "shelterCatalogCount": catalog_count,
                "datasetAttribution": "AFAD assembly points shown on e-Devlet, via the community copy himmetaga/turkiye-afet-haritasi (not an official AFAD release; capacity is our estimate, floor(areaSqM/2.5); accessibility unknown) + 12 accessibility-verified parks",
                "liveDispatchEnabled": live_token_set,
                "aiTriage": ai_triage.is_enabled(),
                "drillDeskUrl": os.environ.get("DRILL_DESK_URL", DRILL_DESK_URL).rstrip("/"),
            }
            if catalog_pending:
                health_payload["catalogCountPending"] = True
            return self._send_json(200, health_payload)
        if path == "/api/eval":
            return self._send_json(200, {**run_benchmark(), "hard": run_hard_benchmark()}, cors_open=True)
        if path == "/api/evacuate":
            qs = parse_qs(urlparse(self.path).query)
            report_text = str((qs.get("report_text") or [""])[0]).strip()
            if not report_text:
                return self._send_json(400, {"error": "report_text is required"}, cors_open=True)
            if len(report_text) > 600:
                return self._send_json(400, {"error": "report_text must be <= 600 characters"}, cors_open=True)
            lat_raw = (qs.get("lat") or [None])[0]
            lng_raw = (qs.get("lng") or [None])[0]
            try:
                lat = float(lat_raw) if lat_raw not in (None, "") else None
                lng = float(lng_raw) if lng_raw not in (None, "") else None
            except ValueError:
                return self._send_json(400, {"error": "lat and lng must be numeric"}, cors_open=True)
            # The page asks twice: first for the quick answer, then with second_reading=1 for the model.
            wait_for_ai = (qs.get("second_reading") or [""])[0] == "1"
            result = _run_traced_pipeline(report_text=report_text, lat=lat, lng=lng, dry_run=True, wait_for_ai=wait_for_ai)
            return self._send_json(200, result, cors_open=True)

        # Serve /.well-known/agent-manifest.json from root manifest if not separately created
        if path == "/.well-known/agent-manifest.json":
            manifest_file = STATIC_DIR / "agent-manifest.json"
            if manifest_file.is_file():
                return self._send_bytes(200, "application/json; charset=utf-8", manifest_file.read_bytes(), cors_open=True)

        target = _resolve_static(path)
        if target is not None:
            rel = str(target.relative_to(STATIC_DIR.resolve())).replace("\\", "/")
            suffix = target.suffix.lower()
            ctype = MIME_TYPES.get(suffix, "application/octet-stream")
            return self._send_bytes(
                200,
                ctype,
                target.read_bytes(),
                cors_open=_needs_cors(rel, suffix),
                allow_cross_origin_frame=rel.startswith("bridge/"),
            )
        return self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path != "/api/evacuate":
            return self._send_json(404, {"error": "Not found"})

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._send_json(400, {"error": "Invalid Content-Length"})
        if length < 0 or length > MAX_BODY_BYTES:
            return self._send_json(413, {"error": "Payload too large"})

        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            return self._send_json(400, {"error": "Invalid JSON"})

        report_text = str(body.get("report_text") or "").strip()
        if not report_text:
            return self._send_json(400, {"error": "report_text is required"})

        lat = body.get("lat")
        lng = body.get("lng")
        dry_run = bool(body.get("dry_run", True))

        if not dry_run:
            expected_token = os.environ.get("AFET_LIVE_DISPATCH_TOKEN", "").strip()
            provided_token = str(self.headers.get("X-Dispatch-Token") or "").strip()
            if not expected_token or not hmac.compare_digest(provided_token, expected_token):
                return self._send_json(
                    403,
                    {
                        "error": "Live dispatch is locked in public demo mode (dry_run=true only without authorized operator token)."
                    },
                )
            forwarded = str(self.headers.get("X-Forwarded-For") or "").split(",", 1)[0].strip()
            client_ip = forwarded or (self.client_address[0] if self.client_address else "local")
            allowed, retry_after = _check_live_rate_limit(client_ip)
            if not allowed:
                return self._send_json(
                    429,
                    {"error": f"Too many live dispatch requests. Retry in {retry_after}s.", "retryAfterSec": retry_after},
                )

        try:
            result = _run_traced_pipeline(
                report_text,
                lat=float(lat) if lat is not None else None,
                lng=float(lng) if lng is not None else None,
                dry_run=dry_run,
            )
            return self._send_json(200, result)
        except Exception as exc:
            return self._send_json(400, {"error": str(exc)})


def create_http_server(host: str = "127.0.0.1", port: int = 8780) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), AfetTelsizHandler)


if __name__ == "__main__":
    listen_port = int(os.environ.get("PORT", "8780"))
    listen_host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    srv = create_http_server(listen_host, listen_port)
    print(f"AfetTelsiz ADK console listening on http://{listen_host}:{listen_port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
