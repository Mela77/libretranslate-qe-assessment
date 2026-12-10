"""Thin urllib-based HTTP helper. Returns every HTTP status as a Response instead of raising."""
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from tests import config


@dataclass
class Response:
    status: int
    content_type: str
    text: str
    elapsed: float
    headers: dict = field(default_factory=dict)

    @property
    def json(self):
        """Parsed JSON body, or None when the body is not valid JSON."""
        try:
            return json.loads(self.text)
        except ValueError:
            return None


def request(method, path, body=None, content_type="application/json"):
    """Send a request. `body` may be bytes (sent as-is) or a JSON-serialisable object."""
    data = None
    headers = {}
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        headers["Content-Type"] = content_type
    req = urllib.request.Request(config.BASE_URL + path, data=data, headers=headers, method=method)
    start = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=config.TIMEOUT) as resp:
            status, hdrs, raw = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as err:
        with err:
            status, hdrs, raw = err.code, err.headers, err.read()
    return Response(
        status=status,
        content_type=hdrs.get("Content-Type", ""),
        text=raw.decode("utf-8", errors="replace"),
        elapsed=time.monotonic() - start,
        headers=dict(hdrs.items()),
    )


def translate(payload=None, raw=None, content_type="application/json"):
    """POST /translate. Pass `payload` (JSON-serialised, api_key added if configured) or `raw` bytes.

    Raw-payload tests (malformed JSON, empty body, form-encoded, text/plain) never send an API key,
    so they assume API-key enforcement is disabled on the instance under test.
    """
    if raw is not None:
        return request("POST", "/translate", raw, content_type)
    if config.API_KEY and isinstance(payload, dict) and "api_key" not in payload:
        payload = {**payload, "api_key": config.API_KEY}
    return request("POST", "/translate", payload, content_type)


def valid_payload(**overrides):
    """A valid translation payload with optional field overrides."""
    payload = {"q": "Hello world", "source": config.SOURCE_LANG, "target": config.TARGET_LANG, "format": "text"}
    payload.update(overrides)
    return payload


def drop(payload, *keys):
    return {k: v for k, v in payload.items() if k not in keys}


def require_service():
    """Pre-flight: fail with a clear message if the instance is unreachable or lacks the test languages."""
    try:
        resp = request("GET", "/languages")
    except OSError as err:
        raise RuntimeError(f"LibreTranslate not reachable at {config.BASE_URL}: {err}") from err
    if resp.status != 200 or not isinstance(resp.json, list):
        raise RuntimeError(f"GET /languages at {config.BASE_URL} returned HTTP {resp.status}; expected 200 JSON list")
    codes = {lang.get("code") for lang in resp.json}
    missing = {config.SOURCE_LANG, config.TARGET_LANG} - codes
    if missing:
        raise RuntimeError(f"Instance does not offer required languages {sorted(missing)}; offers {sorted(codes)}")
