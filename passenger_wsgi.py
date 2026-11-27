import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import unquote

import requests


APP_ROOT = Path(__file__).resolve().parent
PUBLIC_ROOT = (APP_ROOT / "public").resolve()
APP_MOUNT = "/uatbot"
PRODUCTS_URL = "https://api.uzautotrailer.uz/products"


def _respond(start_response, status, body, content_type="text/plain; charset=utf-8", extra_headers=None, head_only=False):
    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(body))),
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ]
    if extra_headers:
        headers.extend(extra_headers)
    start_response(status, headers)
    return [b"" if head_only else body]


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    if method not in ("GET", "HEAD"):
        return _respond(start_response, "405 Method Not Allowed", b"Method not allowed", extra_headers=[("Allow", "GET, HEAD")])

    path = unquote(environ.get("PATH_INFO") or "/")
    script_name = (environ.get("SCRIPT_NAME") or "").strip("/")
    mount = f"/{script_name}" if script_name else APP_MOUNT
    if path == mount or path.rstrip("/") == mount:
        path = "/"
    elif path.startswith(mount + "/"):
        path = path[len(mount):] or "/"
    if path == "/api/products":
        try:
            upstream = requests.get(PRODUCTS_URL, timeout=12)
            upstream.raise_for_status()
            payload = upstream.json()
            if not isinstance(payload, list):
                raise ValueError("Unexpected product response")
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            return _respond(
                start_response,
                "200 OK",
                body,
                "application/json; charset=utf-8",
                [("Cache-Control", "public, max-age=60")],
                method == "HEAD",
            )
        except Exception:
            body = json.dumps({"error": "Catalog is temporarily unavailable"}).encode("utf-8")
            return _respond(
                start_response,
                "502 Bad Gateway",
                body,
                "application/json; charset=utf-8",
                [("Cache-Control", "no-store")],
                method == "HEAD",
            )

    relative_path = path.lstrip("/") or "index.html"
    target = (PUBLIC_ROOT / relative_path).resolve()
    if os.path.commonpath((str(PUBLIC_ROOT), str(target))) != str(PUBLIC_ROOT):
        return _respond(start_response, "404 Not Found", b"Not found", extra_headers=[("Cache-Control", "no-store")], head_only=method == "HEAD")
    if target.is_dir():
        target = target / "index.html"
    if not target.is_file():
        return _respond(start_response, "404 Not Found", b"Not found", extra_headers=[("Cache-Control", "no-store")], head_only=method == "HEAD")

    try:
        body = target.read_bytes()
    except OSError:
        return _respond(start_response, "500 Internal Server Error", b"Unable to read file", head_only=method == "HEAD")

    content_type, _ = mimetypes.guess_type(str(target))
    content_type = content_type or "application/octet-stream"
    if content_type.startswith("text/") or content_type in ("application/javascript", "application/json", "image/svg+xml"):
        content_type += "; charset=utf-8"
    cache = "no-store" if target.name == "index.html" else "public, max-age=3600"
    return _respond(start_response, "200 OK", body, content_type, [("Cache-Control", cache)], method == "HEAD")
