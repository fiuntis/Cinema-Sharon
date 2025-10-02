import os, sys, time, logging, hashlib
from datetime import datetime, timezone
from flask import Flask, request, jsonify, render_template, url_for, abort
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from flask_compress import Compress
from flask_caching import Cache

app = Flask(__name__, static_folder="static", template_folder="templates")

# ========= Logging =========
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

# ========= Compression =========
Compress(app)

# ========= Cache (in-memory) =========
cache = Cache(app, config={'CACHE_TYPE': 'simple', 'CACHE_DEFAULT_TIMEOUT': 120})

# ========= Robust HTTP Session =========
def make_http_session(total=3, backoff=0.6):
    r = Retry(
        total=total, read=total, connect=total, status=total,
        backoff_factor=backoff,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET","HEAD"])
    )
    s = requests.Session()
    s.mount("http://", HTTPAdapter(max_retries=r))
    s.mount("https://", HTTPAdapter(max_retries=r))
    s.headers.update({
        "User-Agent": "CinemaSharon/1.0 (+https://replit.com)",
        "Accept": "application/json",
    })
    return s

HTTP = make_http_session()

# ========= Security Headers & CSP =========
CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com data:; "
    "img-src 'self' https://image.tmdb.org data: blob:; "
    "connect-src 'self' https://api.themoviedb.org; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)

@app.after_request
def harden(resp):
    # סטטיים — קאש לטווח בינוני; CSS/JS יקבלו bust בפרמטר ?q
    if request.path.startswith("/static/"):
        resp.headers["Cache-Control"] = "public, max-age=604800, immutable"
    resp.headers["Content-Security-Policy"] = CSP
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    # HSTS — מאופשר ברפליט בד"כ; אם אי פעם תריץ ללא HTTPS, הסר/התאם
    resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    resp.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    return resp

# ========= Cache-busting by mtime =========
@app.context_processor
def versioned_static():
    def versioned_url_for(endpoint, **values):
        if endpoint == "static" and (fn := values.get("filename")):
            try:
                path = os.path.join(app.static_folder, fn)
                values["q"] = int(os.stat(path).st_mtime)
            except FileNotFoundError:
                pass
        return url_for(endpoint, **values)
    return dict(versioned_url_for=versioned_url_for)

# ========= TMDB helpers =========
TMDB_API = "https://api.themoviedb.org/3"
TMDB_KEY = os.environ.get("TMDB_API_KEY", "").strip()

def tmdb_headers_params(params=None):
    headers, q = {}, dict(params or {})
    if TMDB_KEY.startswith("eyJ"):  # v4 Bearer
        headers["Authorization"] = f"Bearer {TMDB_KEY}"
    elif TMDB_KEY:
        q["api_key"] = TMDB_KEY
    return headers, q

def tmdb_get(path, params=None, timeout=(3.05, 8)):
    headers, q = tmdb_headers_params(params)
    r = HTTP.get(f"{TMDB_API}/{path.lstrip('/')}", params=q, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()

# ========= Health / Ready =========
@app.get("/healthz")
def healthz():
    ok_tmdb = False
    try:
        if TMDB_KEY:
            tmdb_get("configuration", timeout=(2, 4))
            ok_tmdb = True
    except Exception:
        ok_tmdb = False
    status = 200 if ok_tmdb else 503
    return jsonify(ok=ok_tmdb, ts=datetime.now(timezone.utc).isoformat()), status

@app.get("/readyz")
def readyz():
    checks = {
        "tmdb_key": bool(TMDB_KEY),
        "templates": os.path.isdir(app.template_folder),
        "static": os.path.isdir(app.static_folder),
    }
    return {"ready": all(checks.values()), "checks": checks}, (200 if all(checks.values()) else 503)

# ========= Routes =========
@app.get("/")
@cache.cached(timeout=120)
def home():
    params = {"language": "he-IL", "region": "IL", "page": 1}
    movies = []
    if TMDB_KEY:
        try:
            data = tmdb_get("movie/now_playing", params)
            movies = (data.get("results") or [])[:24]
        except Exception as e:
            app.logger.warning("TMDB now_playing failed: %s", e)
    return render_template("home.html", movies=movies)

@app.get("/movie/<int:movie_id>")
@cache.cached(timeout=180)
def movie_detail(movie_id: int):
    if not TMDB_KEY:
        abort(404)
    try:
        movie = tmdb_get(f"movie/{movie_id}", {"language": "he-IL"})
        credits = tmdb_get(f"movie/{movie_id}/credits", {})
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            abort(404)
        app.logger.error("TMDB error for %s: %s", movie_id, e)
        abort(500)
    except Exception as e:
        app.logger.error("Detail failed for %s: %s", movie_id, e)
        abort(500)
    return render_template("movie.html", movie=movie, credits=credits)

# ========= Errors =========
@app.errorhandler(404)
def h404(_):
    return render_template("error.html", error_code=404, error_message="הדף לא נמצא."), 404

@app.errorhandler(500)
def h500(e):
    app.logger.error("Server error: %s", e)
    return render_template("error.html", error_code=500, error_message="שגיאה בשרת."), 500

# ========= Main =========
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    app.run(host="0.0.0.0", port=port, debug=False)