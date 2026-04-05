import csv, io, json, logging
from flask import Blueprint, jsonify, request, redirect as flask_redirect
from playhouse.shortcuts import model_to_dict
from peewee import IntegrityError, fn
from app.models.url import URL
from app.models.user import User
from app.models.event import Event
from app.database import db
from app.cache import cache_get, cache_set, cache_delete_pattern
from app.metrics import record_cache

logger = logging.getLogger(__name__)
urls_bp = Blueprint("urls", __name__)


# ─── Health + Metrics ───────────────────────────────────────────────────
@urls_bp.route("/health")
def health():
    checks = {"app": "ok"}
    status = 200
    try:
        db.execute_sql("SELECT 1")
        checks["database"] = "connected"
    except Exception as e:
        checks["database"] = "disconnected"
        status = 503
    try:
        from app.cache import get_redis
        r = get_redis()
        checks["cache"] = "connected" if r and r.ping() else "unavailable"
    except Exception:
        checks["cache"] = "unavailable"
    return jsonify({"status": "ok" if status == 200 else "degraded", **checks}), status


@urls_bp.route("/metrics")
def metrics():
    from app.metrics import get_metrics
    return jsonify(get_metrics()), 200


# ─── Shorten (create) ──────────────────────────────────────────────────
@urls_bp.route("/shorten", methods=["POST"])
def shorten():
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON body"}), 400
    try:
        user_id = data.get("user_id")
        url = URL.create_short(data, user_id=user_id)
        # Create an event
        Event.create(url=url, user=url.user, event_type="created",
                     details=json.dumps({"short_code": url.short_code, "original_url": url.original_url}))
        cache_delete_pattern("urls:*")
        logger.info("url.created", extra={"url_id": url.id, "short_code": url.short_code})
        return jsonify(_url_to_dict(url)), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except IntegrityError:
        return jsonify({"error": "Short code already exists"}), 409


# ─── Redirect ──────────────────────────────────────────────────────────
@urls_bp.route("/<short_code>")
def redirect_short(short_code):
    if not short_code or not short_code.isalnum():
        return jsonify({"error": "Invalid short code format"}), 400
    entry = URL.get_by_code(short_code)
    if not entry:
        return jsonify({"error": "Short URL not found or deactivated"}), 404
    logger.info("url.redirect", extra={"short_code": short_code})
    return flask_redirect(entry.original_url, code=302)


# ─── CRUD ───────────────────────────────────────────────────────────────
@urls_bp.route("/urls", methods=["GET"])
def list_urls():
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 20))
    except (ValueError, TypeError):
        return jsonify({"error": "'page' and 'per_page' must be integers"}), 400
    if page < 1:
        return jsonify({"error": "'page' must be >= 1"}), 400
    if per_page < 1 or per_page > 100:
        return jsonify({"error": "'per_page' must be between 1 and 100"}), 400

    cache_key = f"urls:list:{request.query_string.decode()}"
    cached = cache_get(cache_key)
    if cached:
        record_cache(hit=True)
        resp = jsonify(cached)
        resp.headers["X-Cache"] = "HIT"
        return resp, 200
    record_cache(hit=False)

    query = URL.select().where(URL.is_active == True)
    user_id = request.args.get("user_id")
    if user_id:
        try:
            query = query.where(URL.user == int(user_id))
        except (ValueError, TypeError):
            return jsonify({"error": "'user_id' must be an integer"}), 400
    total = query.count()
    urls = query.order_by(URL.created_at.desc()).paginate(page, per_page)
    result = {"urls": [_url_to_dict(u) for u in urls], "page": page, "per_page": per_page, "total": total}
    cache_set(cache_key, result, ttl=30)
    resp = jsonify(result)
    resp.headers["X-Cache"] = "MISS"
    return resp, 200


@urls_bp.route("/urls/<int:url_id>", methods=["GET"])
def get_url(url_id):
    cache_key = f"urls:detail:{url_id}"
    cached = cache_get(cache_key)
    if cached:
        record_cache(hit=True)
        resp = jsonify(cached)
        resp.headers["X-Cache"] = "HIT"
        return resp, 200
    record_cache(hit=False)
    entry = URL.get_active(url_id)
    if not entry:
        return jsonify({"error": "URL not found"}), 404
    result = _url_to_dict(entry)
    cache_set(cache_key, result, ttl=60)
    resp = jsonify(result)
    resp.headers["X-Cache"] = "MISS"
    return resp, 200


@urls_bp.route("/urls/<int:url_id>", methods=["PUT"])
def update_url(url_id):
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON body"}), 400
    entry = URL.get_active(url_id)
    if not entry:
        return jsonify({"error": "URL not found"}), 404
    try:
        entry.update_url(data)
        Event.create(url=entry, user=entry.user, event_type="updated",
                     details=json.dumps({"fields": list(data.keys())}))
        cache_delete_pattern("urls:*")
        refreshed = URL.get_by_id(url_id)
        return jsonify(_url_to_dict(refreshed)), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@urls_bp.route("/urls/<int:url_id>", methods=["DELETE"])
def delete_url(url_id):
    entry = URL.get_active(url_id)
    if not entry:
        return jsonify({"error": "URL not found"}), 404
    entry.deactivate()
    Event.create(url=entry, user=entry.user, event_type="deleted",
                 details=json.dumps({"short_code": entry.short_code}))
    cache_delete_pattern("urls:*")
    logger.info("url.deleted", extra={"url_id": url_id})
    return jsonify({"message": "URL deactivated", "id": url_id}), 200


# ─── Stats ──────────────────────────────────────────────────────────────
@urls_bp.route("/urls/stats", methods=["GET"])
def url_stats():
    cache_key = "urls:stats"
    cached = cache_get(cache_key)
    if cached:
        resp = jsonify(cached)
        resp.headers["X-Cache"] = "HIT"
        return resp, 200
    active = URL.select().where(URL.is_active == True)
    stats = {
        "total_urls": active.count(),
        "total_inactive": URL.select().where(URL.is_active == False).count(),
        "total_events": Event.select().count(),
    }
    cache_set(cache_key, stats, ttl=15)
    resp = jsonify(stats)
    resp.headers["X-Cache"] = "MISS"
    return resp, 200


# ─── Users CRUD ─────────────────────────────────────────────────────────
@urls_bp.route("/users", methods=["POST"])
def create_user():
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid JSON body"}), 400
    try:
        user = User.create_user(data)
        return jsonify(model_to_dict(user, backrefs=False)), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@urls_bp.route("/users", methods=["GET"])
def list_users():
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 20))
    except (ValueError, TypeError):
        return jsonify({"error": "'page' and 'per_page' must be integers"}), 400
    if page < 1 or per_page < 1 or per_page > 100:
        return jsonify({"error": "Invalid pagination parameters"}), 400
    total = User.select().count()
    users = User.select().order_by(User.created_at.desc()).paginate(page, per_page)
    return jsonify({"users": [model_to_dict(u, backrefs=False) for u in users], "page": page, "per_page": per_page, "total": total}), 200


@urls_bp.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    user = User.get_or_none_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    result = model_to_dict(user, backrefs=False)
    result["url_count"] = URL.select().where(URL.user == user_id, URL.is_active == True).count()
    return jsonify(result), 200


# ─── Events ─────────────────────────────────────────────────────────────
@urls_bp.route("/events", methods=["GET"])
def list_events():
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 20))
    except (ValueError, TypeError):
        return jsonify({"error": "'page' and 'per_page' must be integers"}), 400
    if page < 1 or per_page < 1 or per_page > 100:
        return jsonify({"error": "Invalid pagination parameters"}), 400

    query = Event.select()
    event_type = request.args.get("event_type")
    if event_type:
        query = query.where(Event.event_type == event_type)
    url_id = request.args.get("url_id")
    if url_id:
        try:
            query = query.where(Event.url == int(url_id))
        except (ValueError, TypeError):
            return jsonify({"error": "'url_id' must be an integer"}), 400
    user_id = request.args.get("user_id")
    if user_id:
        try:
            query = query.where(Event.user == int(user_id))
        except (ValueError, TypeError):
            return jsonify({"error": "'user_id' must be an integer"}), 400

    total = query.count()
    events = query.order_by(Event.timestamp.desc()).paginate(page, per_page)
    return jsonify({
        "events": [model_to_dict(e, backrefs=False) for e in events],
        "page": page, "per_page": per_page, "total": total,
    }), 200


# ─── Helpers ────────────────────────────────────────────────────────────
def _url_to_dict(url):
    d = model_to_dict(url, backrefs=False)
    if d.get("user") and isinstance(d["user"], dict):
        d["user_id"] = d["user"]["id"]
        del d["user"]
    elif d.get("user"):
        d["user_id"] = d["user"]
        del d["user"]
    return d
